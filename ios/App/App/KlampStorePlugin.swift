import Foundation
import Capacitor
import StoreKit

/// KLAMP: ett enda engångsköp (non-consumable) som låser upp hela sagan, via StoreKit 2.
/// JavaScript-sidan finns i index.html: sök på "hela sagan: köpkortet".
///
/// Metoder (alla returnerar ett Promise):
///   getProduct({id})  -> {id, title, description, price, currency, storefront}
///                        price är Apples lokaliserade pris, t.ex. "39,00 kr", och storefront butikens landkod, t.ex. "SWE"
///   entitlement({id}) -> {owned}                            läser verifierad köprätt från StoreKit
///   purchase({id})    -> {state: purchased | cancelled | pending | unknown, owned, step, storefront, storefrontBefore}
///   restore({id})     -> {owned, step}                      AppStore.sync(), bara när spelaren ber om det
///   diagnostics()     -> byggnummer, produkt-ID, butikens landkod, miljö och köprättens läge (inga konto- eller kvittouppgifter)
/// Händelser:
///   "entitlement" {owned}     när köprätten ändras utanför ett köp (Be om lov, återbetalning, annan enhet)
///   "storefront" {storefront} när App Store-kontots land ändras, till exempel efter en inloggning. Då ska priset hämtas igen.
/// Felkoder: NETWORK, CANCELLED, NOT_ALLOWED, UNAVAILABLE, NOT_FOUND, UNVERIFIED, FAILED.
/// Varje fel har även step (var köpet stannade), kind (vilken sorts fel), domain och errorCode,
/// och underlying (domän:kod för det underliggande felet), så att ett kastat StoreKitError.userCancelled
/// går att skilja från resultatet .userCancelled.
@objc(KlampStorePlugin)
public class KlampStorePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "KlampStorePlugin"
    public let jsName = "KlampStore"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "getProduct", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "entitlement", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "purchase", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "restore", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "diagnostics", returnType: CAPPluginReturnPromise)
    ]

    static let fullGameID = "com.nomarcus.klamp.fullgame"
    private var updates: Task<Void, Never>?
    private var storefronts: Task<Void, Never>?

    override public func load() {
        // Lyssna hela tiden: väntande köp som godkänns, återbetalningar, köp på en annan enhet
        // och köp som inte hann avslutas förra gången appen kördes.
        updates = Task.detached(priority: .background) { [weak self] in
            for await result in Transaction.updates {
                if case .verified(let transaction) = result {
                    await transaction.finish()
                }
                let owned = await KlampStorePlugin.isOwned(KlampStorePlugin.fullGameID)
                await MainActor.run {
                    self?.notifyListeners("entitlement", data: ["owned": owned], retainUntilConsumed: true)
                }
            }
        }
        // Butikens land kan ändras medan appen körs (inloggning i köprutan, annat Apple-ID).
        // Då är det gamla priset fel, så sidan hämtar produkten igen.
        storefronts = Task.detached(priority: .background) { [weak self] in
            for await storefront in Storefront.updates {
                let code = storefront.countryCode
                await MainActor.run {
                    self?.notifyListeners("storefront", data: ["storefront": code], retainUntilConsumed: true)
                }
            }
        }
    }

    deinit {
        updates?.cancel()
        storefronts?.cancel()
    }

    private func productID(_ call: CAPPluginCall) -> String {
        return call.getString("id") ?? KlampStorePlugin.fullGameID
    }

    /// Butikens landkod enligt StoreKit, t.ex. "SWE" eller "USA". Tom om den inte går att läsa.
    static func storefrontCode() async -> String {
        return await Storefront.current?.countryCode ?? ""
    }

    /// Köprätten: bara verifierade transaktioner som inte är återkallade räknas.
    static func isOwned(_ productID: String) async -> Bool {
        for await result in Transaction.currentEntitlements {
            if case .verified(let transaction) = result,
               transaction.productID == productID,
               transaction.revocationDate == nil {
                return true
            }
        }
        return false
    }

    @objc func entitlement(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            let owned = await KlampStorePlugin.isOwned(id)
            call.resolve(["owned": owned])
        }
    }

    @objc func getProduct(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            let storefront = await KlampStorePlugin.storefrontCode()
            do {
                let products = try await Product.products(for: [id])
                guard let product = products.first else {
                    call.reject("The product \(id) was not found in the App Store", "NOT_FOUND", nil,
                                ["step": "products", "kind": "notFound", "storefront": storefront])
                    return
                }
                call.resolve([
                    "id": product.id,
                    "title": product.displayName,
                    "description": product.description,
                    "price": product.displayPrice,
                    "currency": product.priceFormatStyle.currencyCode,
                    "storefront": storefront
                ])
            } catch {
                KlampStorePlugin.reject(call, error, step: "products", storefront: storefront)
            }
        }
    }

    @objc func purchase(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            var step = "products"
            let before = await KlampStorePlugin.storefrontCode()
            do {
                let products = try await Product.products(for: [id])
                guard let product = products.first else {
                    call.reject("The product \(id) was not found in the App Store", "NOT_FOUND", nil,
                                ["step": step, "kind": "notFound", "storefront": before, "storefrontBefore": before])
                    return
                }
                step = "purchase"
                let result = try await product.purchase()
                let after = await KlampStorePlugin.storefrontCode()
                switch result {
                case .success(let verification):
                    switch verification {
                    case .verified(let transaction):
                        await transaction.finish()
                        let owned = transaction.productID == id && transaction.revocationDate == nil
                        call.resolve(["state": "purchased", "owned": owned, "step": "verified",
                                      "storefront": after, "storefrontBefore": before])
                    case .unverified(_, let error):
                        // Ett overifierat köp låser aldrig upp något.
                        var info = KlampStorePlugin.details(error, step: "unverified", storefront: after, before: before)
                        info["kind"] = "VerificationError"
                        call.reject("The purchase could not be verified: \(error.localizedDescription)", "UNVERIFIED", nil, info)
                    }
                case .userCancelled:
                    // Resultatet .userCancelled (inte ett kastat fel). Köprätten kontrolleras ändå.
                    let owned = await KlampStorePlugin.isOwned(id)
                    call.resolve(["state": "cancelled", "owned": owned, "step": "result.userCancelled",
                                  "storefront": after, "storefrontBefore": before])
                case .pending:
                    call.resolve(["state": "pending", "owned": false, "step": "result.pending",
                                  "storefront": after, "storefrontBefore": before])
                @unknown default:
                    let owned = await KlampStorePlugin.isOwned(id)
                    call.resolve(["state": "unknown", "owned": owned, "step": "result.unknown",
                                  "storefront": after, "storefrontBefore": before])
                }
            } catch {
                let after = await KlampStorePlugin.storefrontCode()
                KlampStorePlugin.reject(call, error, step: step, storefront: after, before: before)
            }
        }
    }

    @objc func restore(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            let before = await KlampStorePlugin.storefrontCode()
            do {
                try await AppStore.sync()
                let owned = await KlampStorePlugin.isOwned(id)
                let after = await KlampStorePlugin.storefrontCode()
                call.resolve(["owned": owned, "step": "restore.synced", "storefront": after, "storefrontBefore": before])
            } catch {
                let after = await KlampStorePlugin.storefrontCode()
                KlampStorePlugin.reject(call, error, step: "restore", storefront: after, before: before)
            }
        }
    }

    /// Diagnos för TestFlight: bara bygge, produkt, butikens land, miljö och räknare.
    /// Inget Apple-ID, inga transaktions-ID:n och inga kvitton.
    @objc func diagnostics(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            let info = Bundle.main.infoDictionary ?? [:]
            var verified = 0
            var unverified = 0
            for await result in Transaction.currentEntitlements {
                switch result {
                case .verified(let transaction):
                    if transaction.productID == id { verified += 1 }
                case .unverified(let transaction, _):
                    if transaction.productID == id { unverified += 1 }
                }
            }
            var unfinished = 0
            for await _ in Transaction.unfinished {
                unfinished += 1
            }
            // Bara filnamnet: "sandboxReceipt" i TestFlight. Kvittot läses inte.
            let receipt = Bundle.main.appStoreReceiptURL?.lastPathComponent ?? ""
            let storefront = await KlampStorePlugin.storefrontCode()
            let owned = await KlampStorePlugin.isOwned(id)
            call.resolve([
                "enabled": (info["KlampIAPDiagnostics"] as? Bool) ?? false,
                "build": info["CFBundleVersion"] as? String ?? "",
                "version": info["CFBundleShortVersionString"] as? String ?? "",
                "productId": id,
                "storefront": storefront,
                "canMakePayments": AppStore.canMakePayments,
                "environment": receipt == "sandboxReceipt" ? "sandbox" : (receipt.isEmpty ? "?" : "production"),
                "owned": owned,
                "entVerified": verified,
                "entUnverified": unverified,
                "unfinished": unfinished
            ])
        }
    }

    private static func reject(_ call: CAPPluginCall, _ error: Error, step: String, storefront: String, before: String? = nil) {
        call.reject(error.localizedDescription, code(for: error), error,
                    details(error, step: step, storefront: storefront, before: before ?? storefront))
    }

    /// Felets art utan personuppgifter: typ, domän och kod, och det underliggande felets domän och kod.
    private static func details(_ error: Error, step: String, storefront: String, before: String) -> [String: Any] {
        let ns = error as NSError
        var out: [String: Any] = [
            "step": step,
            "kind": kind(of: error),
            "domain": ns.domain,
            "errorCode": ns.code,
            "storefront": storefront,
            "storefrontBefore": before
        ]
        if let under = ns.userInfo[NSUnderlyingErrorKey] as? NSError {
            out["underlying"] = "\(under.domain):\(under.code)"
        }
        return out
    }

    private static func kind(of error: Error) -> String {
        if let storeError = error as? StoreKitError {
            switch storeError {
            case .userCancelled: return "StoreKitError.userCancelled"
            case .networkError: return "StoreKitError.networkError"
            case .systemError: return "StoreKitError.systemError"
            case .notAvailableInStorefront: return "StoreKitError.notAvailableInStorefront"
            case .unknown: return "StoreKitError.unknown"
            default: return "StoreKitError.other"
            }
        }
        if let purchaseError = error as? Product.PurchaseError {
            switch purchaseError {
            case .purchaseNotAllowed: return "PurchaseError.purchaseNotAllowed"
            case .productUnavailable: return "PurchaseError.productUnavailable"
            default: return "PurchaseError.other"
            }
        }
        return "NSError"
    }

    private static func code(for error: Error) -> String {
        if let storeError = error as? StoreKitError {
            switch storeError {
            case .userCancelled:
                return "CANCELLED"
            case .networkError:
                return "NETWORK"
            case .notAvailableInStorefront:
                return "UNAVAILABLE"
            default:
                return "FAILED"
            }
        }
        if let purchaseError = error as? Product.PurchaseError {
            switch purchaseError {
            case .purchaseNotAllowed:
                return "NOT_ALLOWED"
            case .productUnavailable:
                return "UNAVAILABLE"
            default:
                return "FAILED"
            }
        }
        if (error as NSError).domain == NSURLErrorDomain {
            return "NETWORK"
        }
        return "FAILED"
    }
}
