// Testbutik med samma API som det inbyggda pluginet KlampStore (ios/App/App/KlampStorePlugin.swift).
// Läggs in före sidan laddas (add_init_script). Läget styrs med localStorage 'klamp.iapmock':
//   server: köpt på Apple-ID:t · local: köprätten syns på enheten · next: ok | cancel | pending | fail
//   offline: inget nät · price: visat pris · restoreCancel: spelaren avbryter inloggningen
(function () {
  const K = 'klamp.iapmock', L = [];
  const st = () => { try { return JSON.parse(localStorage.getItem(K)) || {}; } catch (e) { return {}; } };
  const put = s => localStorage.setItem(K, JSON.stringify(s));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const err = (code, msg) => { const e = new Error(msg || code); e.code = code; return e; };
  const log = (m, a) => { const s = st(); (s.log = s.log || []).push(m + (a ? ':' + a : '')); put(s); };
  window.__klampStoreMock = {
    async getProduct(o) { log('getProduct'); await wait(120); const s = st();
      if (s.offline) throw err('NETWORK', 'offline');
      return { id: o.id, title: 'KLAMP – Full saga', description: 'The whole saga', price: s.price || '39,00 kr' }; },
    async entitlement(o) { log('entitlement'); await wait(20); return { owned: !!st().local }; },
    async purchase(o) { log('purchase', o.id); await wait(200); const s = st(), m = s.next || 'ok';
      if (s.offline) throw err('NETWORK', 'offline');
      if (m === 'cancel') return { state: 'cancelled', owned: false };
      if (m === 'pending') { s.pending = true; put(s); return { state: 'pending', owned: false }; }
      if (m === 'fail') throw err('FAILED', 'failed');
      s.server = s.local = true; put(s); return { state: 'purchased', owned: true }; },
    async restore(o) { log('restore'); await wait(150); const s = st();
      if (s.offline) throw err('NETWORK', 'offline');
      if (s.restoreCancel) throw err('CANCELLED', 'cancelled');
      s.local = !!s.server; put(s); return { owned: s.local }; },
    addListener(ev, cb) { if (ev === 'entitlement') L.push(cb); return Promise.resolve({ remove() {} }); },
    // Testerna: ett väntande köp godkänns (Be om lov) eller ett köp återbetalas
    approve() { const s = st(); s.server = s.local = true; s.pending = false; put(s); for (const cb of L) cb({ owned: true }); },
    revoke() { const s = st(); s.server = s.local = false; put(s); for (const cb of L) cb({ owned: false }); },
  };
})();
