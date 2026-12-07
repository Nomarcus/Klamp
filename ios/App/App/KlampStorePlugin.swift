import Foundation
import Capacitor
import StoreKit

/// KLAMP: ett enda engångsköp (non-consumable) som låser upp hela sagan, via StoreKit 2.
/// JavaScript-sidan finns i index.html: sök på "hela sagan: köpkortet".
///
/// Metoder (alla returnerar ett Promise):
///   getProduct({id})  -> {id, title, description, price}   price är Apples lokaliserade pris, t.ex. "39,00 kr"
///   entitlement({id}) -> {owned}                            läser verifierad köprätt från StoreKit
///   purchase({id})    -> {state: purchased | cancelled | pending | unknown, owned}
///   restore({id})     -> {owned}                            AppStore.sync(), bara när spelaren ber om det
/// Händelse: "entitlement" {owned} när köprätten ändras utanför ett köp (Be om lov, återbetalning, annan enhet).
/// Felkoder: NETWORK, CANCELLED, NOT_ALLOWED, UNAVAILABLE, NOT_FOUND, UNVERIFIED, FAILED.
@objc(KlampStorePlugin)
public class KlampStorePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "KlampStorePlugin"
    public let jsName = "KlampStore"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "getProduct", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "entitlement", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "purchase", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "restore", returnType: CAPPluginReturnPromise)
    ]

    static let fullGameID = "com.nomarcus.klamp.fullgame"
    private var updates: Task<Void, Never>?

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
    }

    deinit {
        updates?.cancel()
    }

    private func productID(_ call: CAPPluginCall) -> String {
        return call.getString("id") ?? KlampStorePlugin.fullGameID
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
            do {
                let products = try await Product.products(for: [id])
                guard let product = products.first else {
                    call.reject("The product \(id) was not found in the App Store", "NOT_FOUND")
                    return
                }
                call.resolve([
                    "id": product.id,
                    "title": product.displayName,
                    "description": product.description,
                    "price": product.displayPrice
                ])
            } catch {
                KlampStorePlugin.reject(call, error)
            }
        }
    }

    @objc func purchase(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            do {
                let products = try await Product.products(for: [id])
                guard let product = products.first else {
                    call.reject("The product \(id) was not found in the App Store", "NOT_FOUND")
                    return
                }
                let result = try await product.purchase()
                switch result {
                case .success(let verification):
                    switch verification {
                    case .verified(let transaction):
                        await transaction.finish()
                        let owned = transaction.productID == id && transaction.revocationDate == nil
                        call.resolve(["state": "purchased", "owned": owned])
                    case .unverified(_, let error):
                        call.reject("The purchase could not be verified: \(error.localizedDescription)", "UNVERIFIED")
                    }
                case .userCancelled:
                    let owned = await KlampStorePlugin.isOwned(id)
                    call.resolve(["state": "cancelled", "owned": owned])
                case .pending:
                    call.resolve(["state": "pending", "owned": false])
                @unknown default:
                    let owned = await KlampStorePlugin.isOwned(id)
                    call.resolve(["state": "unknown", "owned": owned])
                }
            } catch {
                KlampStorePlugin.reject(call, error)
            }
        }
    }

    @objc func restore(_ call: CAPPluginCall) {
        let id = productID(call)
        Task {
            do {
                try await AppStore.sync()
                let owned = await KlampStorePlugin.isOwned(id)
                call.resolve(["owned": owned])
            } catch {
                KlampStorePlugin.reject(call, error)
            }
        }
    }

    private static func reject(_ call: CAPPluginCall, _ error: Error) {
        call.reject(error.localizedDescription, code(for: error), error)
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
