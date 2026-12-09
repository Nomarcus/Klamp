"""Testar köpkortets felhantering och köpdiagnosen mot appens byggda sida (ios/App/App/public/index.html),
med testbutiken (tests/iap_mock.js) som Capacitor-pluginet KlampStore.
Kollar att avbrutet resultat, kastat avbrott, overifierat köp, väntande köp och byte av App Store-land
ger olika meddelanden, att inget låses upp utan verifierad köprätt, att priset hämtas igen när landet byts,
att Återställ köp fungerar och att ett köp öppnar Över fjorden även efter omstart.
Allt körs två gånger: som releasebygget (diagnosen av, ingen diagnosruta) och som diagnosbygget
(Info.plist KlampIAPDiagnostics = YES, som TestFlight 1.0 (17)). Köpbeteendet ska vara detsamma.
Kör först:  npm run build:ios && npx cap sync ios
Exempel:    python3 tests/iap_diag.py [sökväg till index.html]"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright
from common import ROOT, OUT, PHONE, BOTS, launch_kw, watch_errors

FILE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'ios' / 'App' / 'App' / 'public' / 'index.html'
URL = FILE.resolve().as_uri()
MOCK = str(pathlib.Path(__file__).with_name('iap_mock.js'))
NATIVE = """window.Capacitor={isNativePlatform:()=>true,isPluginAvailable:n=>n==='KlampStore',Plugins:{KlampStore:window.__klampStoreMock}};
window.__store=window.__klampStoreMock;delete window.__klampStoreMock;"""
FREE = ['skog', 'bro', 'n_hall1', 'gard', 'n_raft1', 'grotta']
FJORD = 6  # första betalda noden: Över fjorden (n_ship1)
RES = []

def check(name, ok, info=''):
    RES.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))

def rec_for(ids):
    return {i: ({'stars': 2, 'score': 900} if not i.startswith('n_') else {'won': True, 'best': 10}) for i in ids}

async def open_app(b, mockst, lang='sv', fresh=True):
    pg = await b.new_page(**PHONE)
    errs = watch_errors(pg)
    await pg.add_init_script(path=MOCK)
    await pg.add_init_script(script=NATIVE)
    await pg.goto(URL)
    if fresh:
        await pg.evaluate("""([rec,ms,lang])=>{localStorage.clear();
            localStorage.setItem('klamp3.set',JSON.stringify({lang,v5:true,v6:true,tutDone:true,sagaSeen:true,mapSeen:99}));
            localStorage.setItem('klamp3.rec',JSON.stringify(rec));localStorage.setItem('klamp.iapmock',JSON.stringify(ms));}""", [rec_for(FREE), mockst, lang])
        await pg.reload()
    await pg.wait_for_timeout(500)
    await pg.evaluate(BOTS)
    return pg, errs

async def card(pg):
    return await pg.evaluate("""()=>{const q=s=>document.querySelector(s),K=window.__klamp;
      return {vis:!q('#buyCard').hidden,go:q('#buyGo').textContent,st:q('#buySt').textContent,dg:q('#buyDg').hidden?null:q('#buyDg').textContent,
        owned:K.IAP.owned,open:K.nodeOpen(6)}}""")

async def buy(pg, wait=900):
    await pg.evaluate(f"()=>window.__klamp.showBuy({FJORD})"); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>document.querySelector('#buyGo').click()"); await pg.wait_for_timeout(wait)
    return await card(pg)

async def started(pg):
    return await pg.evaluate("()=>{const G=window.__klamp.G();return G.on?(G.mini?G.mini.type:G.lv.id):null}")

def dgok(c, diag, needle=''):
    """Diagnosrutan syns bara i diagnosbygget, och visar då needle. I releasebygget finns den inte alls."""
    return (bool(c['dg']) and needle in c['dg']) if diag else c['dg'] is None

async def suite(b, diag, allerr):
    tag = 'diagnos på' if diag else 'release (diagnos av)'
    print(f'--- {tag}')
    # avbrutet resultat, kastat avbrott, overifierat, väntande, misslyckat: olika meddelanden och inget låses upp
    for nxt, want, step in [('cancel', 'Köpet avbröts', 'result.userCancelled'),
                            ('cancelThrow', 'App Store avbröt köpet', 'StoreKitError.userCancelled'),
                            ('unverified', 'kunde inte verifiera', 'VerificationError'),
                            ('pending', 'väntar på godkännande', 'result.pending'),
                            ('fail', 'gick inte igenom', 'ASDErrorDomain:500')]:
        pg, errs = await open_app(b, {'diag': diag, 'next': nxt})
        c = await buy(pg)
        check(f'{tag} · {nxt}: rätt meddelande, inget upplåst' + (f', diagnosen visar {step}' if diag else ', ingen diagnos'),
              want in c['st'] and not c['owned'] and not c['open'] and dgok(c, diag, step), c)
        if nxt == 'cancelThrow' and diag:
            await pg.screenshot(path=str(OUT / 'iap_diag_cancelthrow.png'))
        allerr += errs; await pg.close()

    # inloggning i köprutan byter App Store-land: priset hämtas igen och nästa försök går igenom
    pg, errs = await open_app(b, {'diag': diag, 'storefront': 'USA', 'next': 'sfchange'})
    await pg.evaluate(f"()=>window.__klamp.showBuy({FJORD})"); await pg.wait_for_timeout(500)
    c0 = await card(pg)
    await pg.evaluate("()=>document.querySelector('#buyGo').click()"); await pg.wait_for_timeout(900)
    c1 = await card(pg)
    if diag:
        await pg.screenshot(path=str(OUT / 'iap_diag_sfchange.png'))
    check(f'{tag} · USA-butik: priset kommer från butiken ($2.99)', '$2.99' in c0['go'] and dgok(c0, diag, 'Butik: USA'), c0)
    check(f'{tag} · landet byts under köpet: eget meddelande, nytt pris (39,00 kr), inget upplåst',
          'landet ändrades' in c1['st'] and '39,00 kr' in c1['go'] and not c1['owned'] and dgok(c1, diag, 'USA → SWE'), c1)
    await pg.evaluate("()=>document.querySelector('#buyGo').click()"); await pg.wait_for_timeout(900)
    c2 = await card(pg)
    check(f'{tag} · andra försöket: verifierat köp låser upp', c2['owned'] and c2['open'] and 'Tack' in c2['st'] and dgok(c2, diag, 'verified'), c2)
    await pg.evaluate("()=>document.querySelector('#buyGo').click()"); await pg.wait_for_timeout(500)
    nc = await pg.evaluate("()=>({buy:document.querySelector('#buyCard').hidden,node:!document.querySelector('#nodeCard').hidden,name:document.querySelector('#ncName').textContent})")
    await pg.evaluate("()=>document.querySelector('#ncPlay').click()"); await pg.wait_for_timeout(600)
    check(f'{tag} · Fortsätt sagan visar Över fjorden och den startar', nc['buy'] and nc['node'] and await started(pg) == 'ship', nc)
    # omstart av appen: köprätten läses från StoreKit igen och fjorden är fortfarande öppen och spelbar
    await pg.reload(); await pg.wait_for_timeout(700); await pg.evaluate(BOTS)
    s = await pg.evaluate("()=>({owned:window.__klamp.IAP.owned,open:window.__klamp.nodeOpen(6),locked:window.__klamp.nodeLocked(6),done5:window.__klamp.nodeDone(5)})")
    await pg.evaluate(f"()=>window.__klamp.startNode({FJORD})"); await pg.wait_for_timeout(600)
    check(f'{tag} · efter omstart: köprätten och framstegen finns kvar och Över fjorden startar',
          s['owned'] and s['open'] and not s['locked'] and s['done5'] and await started(pg) == 'ship', s)
    allerr += errs; await pg.close()

    # Avbryt, men StoreKit har redan en verifierad köprätt: lås upp
    pg, errs = await open_app(b, {'diag': diag, 'next': 'cancelOwned'})
    c = await buy(pg)
    check(f'{tag} · avbrutet men redan köpt (verifierad köprätt): låses upp', c['owned'] and c['open'], c)
    allerr += errs; await pg.close()

    # inställningarna: diagnosen bara i diagnosbygget, Återställ köp finns alltid
    pg, errs = await open_app(b, {'diag': diag, 'next': 'cancelThrow'})
    await buy(pg)
    await pg.evaluate("()=>{document.querySelector('#buyCard').hidden=true;window.__klamp.go('sSet')}"); await pg.wait_for_timeout(500)
    d = await pg.evaluate("()=>{const e=document.querySelector('#sIapDg');return {dg:e.hidden?null:e.textContent,row:!document.querySelector('#rowIap').hidden,rest:!!document.querySelector('#bRestore')}}")
    check(f'{tag} · inställningarna: Återställ köp finns' + (', samma diagnos' if diag else ', ingen diagnos'),
          d['row'] and d['rest'] and (d['dg'] and 'bygge 15' in d['dg'] and 'com.nomarcus.klamp.fullgame' in d['dg'] and 'StoreKitError.userCancelled' in d['dg'] if diag else d['dg'] is None), d)
    if diag:
        await pg.screenshot(path=str(OUT / 'iap_diag_settings.png'))
    allerr += errs; await pg.close()

    # återställ köp på en ny enhet: köprätten finns hos Apple men inte lokalt
    pg, errs = await open_app(b, {'diag': diag, 'server': True})
    await pg.evaluate(f"()=>window.__klamp.showBuy({FJORD})"); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>document.querySelector('#buyRest').click()"); await pg.wait_for_timeout(700)
    c = await card(pg)
    check(f'{tag} · Återställ köp låser upp', c['owned'] and c['open'] and dgok(c, diag, 'restore.synced'), c)
    allerr += errs; await pg.close()

async def main():
    print('fil:', FILE)
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        allerr = []
        await suite(b, False, allerr)
        await suite(b, True, allerr)
        await b.close()
        ok = sum(1 for _, x in RES if x)
        print(f'\n{ok}/{len(RES)} OK' + ('' if ok == len(RES) else '  FAIL: ' + ', '.join(n for n, x in RES if not x)))
        print('\n'.join(allerr[:10]) or 'no errors')

asyncio.run(main())
