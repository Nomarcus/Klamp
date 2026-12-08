// Testbutik med samma API som det inbyggda pluginet KlampStore (ios/App/App/KlampStorePlugin.swift).
// Läggs in före sidan laddas (add_init_script). Läget styrs med localStorage 'klamp.iapmock':
//   server: köpt på Apple-ID:t · local: köprätten syns på enheten · offline: inget nät
//   next: ok | cancel | pending | fail | cancelThrow (kastat StoreKitError.userCancelled)
//         | unverified (köpet kunde inte verifieras) | cancelOwned (Avbryt, men köprätten finns redan)
//         | sfchange (inloggning i köprutan byter butik från USA till SWE, och köpet avbryts)
//   price: visat pris (annars efter butik: USA $2.99, SWE 39,00 kr) · storefront: butikens land (SWE)
//   restoreCancel: spelaren avbryter inloggningen · diag: diagnosbygge (Info.plist KlampIAPDiagnostics)
(function () {
  const K = 'klamp.iapmock', L = { entitlement: [], storefront: [] };
  const st = () => { try { return JSON.parse(localStorage.getItem(K)) || {}; } catch (e) { return {}; } };
  const put = s => localStorage.setItem(K, JSON.stringify(s));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  // som Capacitor: felets data hamnar direkt på felet
  const err = (code, msg, data) => { const e = new Error(msg || code); e.code = code; Object.assign(e, data || {}); return e; };
  const log = (m, a) => { const s = st(); (s.log = s.log || []).push(m + (a ? ':' + a : '')); put(s); };
  const sf = () => st().storefront || 'SWE';
  const priceOf = s => s.price || (sf() === 'USA' ? '$2.99' : '39,00 kr');
  window.__klampStoreMock = {
    async getProduct(o) { log('getProduct'); await wait(120); const s = st();
      if (s.offline) throw err('NETWORK', 'offline', { step: 'products', kind: 'StoreKitError.networkError', domain: 'NSURLErrorDomain', errorCode: -1009, storefront: sf() });
      return { id: o.id, title: 'KLAMP – Full saga', description: 'The whole saga', price: priceOf(s), currency: sf() === 'USA' ? 'USD' : 'SEK', storefront: sf() }; },
    async entitlement(o) { log('entitlement'); await wait(20); return { owned: !!st().local }; },
    async purchase(o) { log('purchase', o.id); await wait(200); const s = st(), m = s.next || 'ok', b = sf();
      const base = { storefront: b, storefrontBefore: b };
      if (s.offline) throw err('NETWORK', 'offline', Object.assign({ step: 'purchase', kind: 'StoreKitError.networkError', domain: 'NSURLErrorDomain', errorCode: -1009 }, base));
      if (m === 'cancel') return Object.assign({ state: 'cancelled', owned: false, step: 'result.userCancelled' }, base);
      if (m === 'cancelOwned') { s.local = true; put(s); return Object.assign({ state: 'cancelled', owned: true, step: 'result.userCancelled' }, base); }
      if (m === 'pending') { s.pending = true; put(s); return Object.assign({ state: 'pending', owned: false, step: 'result.pending' }, base); }
      if (m === 'fail') throw err('FAILED', 'failed', Object.assign({ step: 'purchase', kind: 'StoreKitError.unknown', domain: 'StoreKit.StoreKitError', errorCode: 0, underlying: 'ASDErrorDomain:500' }, base));
      if (m === 'cancelThrow') throw err('CANCELLED', 'cancelled', Object.assign({ step: 'purchase', kind: 'StoreKitError.userCancelled', domain: 'StoreKit.StoreKitError', errorCode: 2 }, base));
      if (m === 'unverified') throw err('UNVERIFIED', 'unverified', Object.assign({ step: 'unverified', kind: 'VerificationError', domain: 'StoreKit.VerificationResult', errorCode: 1 }, base));
      if (m === 'sfchange') { s.storefront = 'SWE'; s.next = 'ok'; put(s); setTimeout(() => { for (const cb of L.storefront) cb({ storefront: 'SWE' }); }, 10);
        return { state: 'cancelled', owned: false, step: 'result.userCancelled', storefront: 'SWE', storefrontBefore: b }; }
      s.server = s.local = true; put(s); return Object.assign({ state: 'purchased', owned: true, step: 'verified' }, base); },
    async restore(o) { log('restore'); await wait(150); const s = st();
      if (s.offline) throw err('NETWORK', 'offline', { step: 'restore', kind: 'StoreKitError.networkError', storefront: sf() });
      if (s.restoreCancel) throw err('CANCELLED', 'cancelled', { step: 'restore', kind: 'StoreKitError.userCancelled', storefront: sf() });
      s.local = !!s.server; put(s); return { owned: s.local, step: 'restore.synced', storefront: sf(), storefrontBefore: sf() }; },
    async diagnostics(o) { await wait(20); const s = st();
      return { enabled: !!s.diag, build: '15', version: '1.0', productId: (o && o.id) || 'com.nomarcus.klamp.fullgame', storefront: sf(), canMakePayments: true,
        environment: 'sandbox', owned: !!s.local, entVerified: s.local ? 1 : 0, entUnverified: 0, unfinished: 0 }; },
    addListener(ev, cb) { if (L[ev]) L[ev].push(cb); return Promise.resolve({ remove() {} }); },
    // Testerna: ett väntande köp godkänns (Be om lov) eller ett köp återbetalas
    approve() { const s = st(); s.server = s.local = true; s.pending = false; put(s); for (const cb of L.entitlement) cb({ owned: true }); },
    revoke() { const s = st(); s.server = s.local = false; put(s); for (const cb of L.entitlement) cb({ owned: false }); },
  };
})();
