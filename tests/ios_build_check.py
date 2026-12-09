"""Testar appens byggda webbdel (ios/App/App/public/index.html, eller www/index.html) som om den körs i iPhone-appen:
låtsas-Capacitor med testbutiken som Capacitor.Plugins.KlampStore.
Kollar att "Öppna alla banor" och "Testguld" saknas, att en gammal allOpen=true inte låser upp något,
att Midgard är gratis och går framåt som vanligt, att framsteg, guld och köp finns kvar, att Mardröm kräver köpet, och att köpkortet och Återställ köp fungerar.
Kör först:  npm run build:ios && npx cap copy ios
Exempel:    python3 tests/ios_build_check.py [sökväg till index.html]"""
import asyncio, json, pathlib, sys
from playwright.async_api import async_playwright
from common import ROOT, OUT, PHONE, BOTS, launch_kw, watch_errors

FILE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'ios' / 'App' / 'App' / 'public' / 'index.html'
URL = FILE.resolve().as_uri()
MOCK = str(pathlib.Path(__file__).with_name('iap_mock.js'))
NATIVE = """window.Capacitor={isNativePlatform:()=>true,isPluginAvailable:n=>n==='KlampStore',Plugins:{KlampStore:window.__klampStoreMock}};
window.__store=window.__klampStoreMock;delete window.__klampStoreMock;"""
FREE = ['skog', 'bro', 'n_hall1', 'gard', 'n_raft1', 'grotta']  # Midgard: gratisdelen
NF = len(FREE)
RES = []

def check(name, ok, info=''):
    RES.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))

def rec_for(ids):
    return {i: ({'stars': 2, 'score': 900} if not i.startswith('n_') else {'won': True, 'best': 10}) for i in ids}

async def open_app(b, rec=None, mockst=None, gold=None, allopen=True):
    pg = await b.new_page(**PHONE)
    errs = watch_errors(pg)
    await pg.add_init_script(path=MOCK)
    await pg.add_init_script(script=NATIVE)
    await pg.goto(URL)
    await pg.evaluate("""([rec,ms,ao,gold])=>{localStorage.clear();
        localStorage.setItem('klamp3.set',JSON.stringify({lang:'sv',v5:true,v6:true,tutDone:true,sagaSeen:true,allOpen:ao,mapSeen:99}));
        localStorage.setItem('klamp3.rec',JSON.stringify(rec||{}));
        if(gold!=null)localStorage.setItem('klamp6.save',JSON.stringify({gold}));
        if(ms)localStorage.setItem('klamp.iapmock',JSON.stringify(ms));}""", [rec, mockst, allopen, gold])
    await pg.reload()
    await pg.wait_for_timeout(500)
    await pg.evaluate(BOTS)
    return pg, errs

async def started(pg):
    return await pg.evaluate("()=>{const G=window.__klamp.G();return G.on?(G.mini?G.mini.type:G.lv.id):null}")

async def stop(pg):
    await pg.evaluate("()=>{const K=window.__klamp;if(K.G().on){leaveGame();engStop(true);}K.go('sLevels')}")
    await pg.wait_for_timeout(300)

async def opened(pg):
    return await pg.evaluate("()=>[...Array(window.__klamp.SAGA.length).keys()].filter(n=>window.__klamp.nodeOpen(n))")

async def card(pg):
    return await pg.evaluate("()=>({vis:!document.querySelector('#buyCard').hidden,go:document.querySelector('#buyGo').textContent,st:document.querySelector('#buySt').textContent})")

def setmock(pg, **kw):
    return pg.evaluate("kw=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock')||'{}');Object.assign(s,kw);localStorage.setItem('klamp.iapmock',JSON.stringify(s))}", kw)

async def main():
    print('fil:', FILE)
    html = FILE.read_text(encoding='utf-8')
    check('paketet: ingen Testguld-knapp eller klickfunktion', 'bGold' not in html and 's_tgold"' not in html)
    check('paketet: ingen Öppna alla banor och ingen SET.allOpen', 'data-t="allOpen"' not in html and 'SET.allOpen' not in html)
    plist = (ROOT / 'ios' / 'App' / 'App' / 'Info.plist').read_text(encoding='utf-8')
    check('Info.plist: köpdiagnosen är av (ingen KlampIAPDiagnostics)', 'KlampIAPDiagnostics' not in plist)
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        allerr = []

        # gammal sparfil med allOpen=true, ny spelare
        pg, errs = await open_app(b)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {on:K.IAP.on,store:K.IAP.P===window.Capacitor.Plugins.KlampStore,ao:K.SET.allOpen}}")
        check('appläge: butiken hittas via Capacitor.Plugins.KlampStore', s['on'] and s['store'], s)
        await pg.evaluate("()=>window.__klamp.go('sSet')"); await pg.wait_for_timeout(400)
        d = await pg.evaluate("""()=>({gold:!!document.querySelector('#bGold'),open:!!document.querySelector('[data-t=allOpen]'),
            labels:[...document.querySelectorAll('#sSet .row .lb')].map(e=>e.textContent),iap:!document.querySelector('#rowIap').hidden})""")
        check('inställningar: Testguld och Öppna alla banor saknas', not d['gold'] and not d['open'] and not any('Testguld' in l or 'Öppna alla' in l for l in d['labels']), d['labels'])
        check('inställningar: Hela sagan / Återställ köp finns', d['iap'])
        await pg.evaluate("()=>document.querySelector('#sSet .wrap').scrollIntoView({block:'end'})")
        await pg.evaluate("()=>window.scrollTo(0,document.body.scrollHeight)"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=str(OUT / 'ios_settings.png'), full_page=True)
        await pg.click('[data-t=vib]'); await pg.click('[data-t=vib]')
        o = await opened(pg)
        check('allOpen=true i sparfilen: bara första banan öppen', o == [0], o)
        R = "window.__klamp.REC()"
        prog = []
        for k, nid in enumerate(FREE[:-1]):
            await pg.evaluate(f"()=>{{{R}['{nid}']={json.dumps(rec_for([nid])[nid])};}}")
            prog.append(await opened(pg))
        check('vanlig progression nod för nod', prog == [list(range(k + 2)) for k in range(NF - 1)], prog)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.tab='mini';K.go('sLevels')}"); await pg.wait_for_timeout(500)
        mm = await pg.evaluate("()=>[...document.querySelectorAll('.mcard:not(.lk) [data-mp]')].map(b=>b.dataset.mp+b.dataset.v)")
        check('minispelsmenyn: bara Jarlens fest och Flottfärden', sorted(mm) == ['hall1', 'halle', 'raft1', 'rafte'], mm)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.tab='saga';K.go('sLevels')}")
        for n, want in [(0, 'skog'), (1, 'bro'), (2, 'hall'), (3, 'gard'), (4, 'raft'), (5, 'grotta')]:
            await pg.evaluate(f"()=>window.__klamp.startNode({n})"); await pg.wait_for_timeout(400)
            check(f'Midgard gratis: nod {n} startar', await started(pg) == want); await stop(pg)
        await pg.evaluate("()=>window.__klamp.startNode(6)"); await pg.wait_for_timeout(300)
        check('kapitel 2 utan köp: köpkortet i stället', await started(pg) is None and (await card(pg))['vis'])
        allerr += errs; await pg.close()

        # gammal sparfil med hela sagan, köpt, allOpen=true: allt finns kvar
        allids = ['skog', 'bro', 'n_hall1', 'gard', 'n_raft1', 'grotta', 'n_ship1', 'strand', 'trollskog']
        pg, errs = await open_app(b, rec=rec_for(allids), gold=777, mockst={'server': True, 'local': True})
        s = await pg.evaluate("()=>{const K=window.__klamp;return {owned:K.IAP.owned,gold:K.SAVE.gold,stars:K.REC().strand.stars,open:[...Array(K.SAGA.length).keys()].filter(n=>K.nodeOpen(n))}}")
        check('köpt + allOpen=true: köpet, guldet och stjärnorna finns kvar', s['owned'] and s['gold'] == 777 and s['stars'] == 2, s)
        check('köpt + allOpen=true: öppet så långt man kommit, inte längre', s['open'] == list(range(len(allids) + 1)), s['open'])
        allerr += errs; await pg.close()

        # inte köpt, framsteg långt in: progress kvar men låst
        pg, errs = await open_app(b, rec=rec_for(allids), gold=777)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {owned:K.IAP.owned,gold:K.SAVE.gold,done7:K.nodeDone(8),open:[...Array(K.SAGA.length).keys()].filter(n=>K.nodeOpen(n))}}")
        check('inte köpt: framsteg kvar, kapitel 2 låst', not s['owned'] and s['done7'] and s['gold'] == 777 and s['open'] == list(range(NF)), s)
        allerr += errs; await pg.close()

        # Mardröm (☠): följer II, så den kräver köpet i appen och öppnas av en vunnen II
        ALLWON = """()=>{const K=window.__klamp,R=K.REC();for(const N of K.SAGA)R[N.id]=N.k==='M'?{won:true,best:10}:{stars:2,score:900};
          const s2=K.SAGA.find(N=>N.type==='ship'&&N.v===2);delete R[s2.id];R['mf_hall2']={won:true};K.SET.tab='mini';K.go('sLevels')}"""
        NMB = "()=>[...document.querySelectorAll('[data-v=\"n\"]')].map(b=>b.dataset.mp+b.dataset.v+(b.disabled?'-lås':''))"
        pg, errs = await open_app(b, rec=rec_for(FREE))
        await pg.evaluate(ALLWON); await pg.wait_for_timeout(500)
        nb = await pg.evaluate(NMB)
        await pg.evaluate("()=>window.__klamp.startMini('hall',{v:'n'})"); await pg.wait_for_timeout(400)
        check('Mardröm utan köp: ingen knapp, och den startar inte', nb == [] and await started(pg) is None, nb)
        allerr += errs; await pg.close()
        pg, errs = await open_app(b, rec=rec_for(FREE), mockst={'server': True, 'local': True})
        await pg.evaluate(ALLWON); await pg.wait_for_timeout(500)
        nb = await pg.evaluate(NMB)
        check('Mardröm efter köp: öppen där II är vunnen, låst där den inte är det', len(nb) == 9 and 'halln' in nb and 'shipn-lås' in nb, nb)
        await pg.evaluate("()=>document.querySelector('[data-mp=\"hall\"][data-v=\"n\"]').click()"); await pg.wait_for_timeout(400)
        nm = await pg.evaluate("()=>{const G=window.__klamp.G();return !!(G.on&&G.mini&&G.mini.cfg.nm&&G.mini.type==='hall')}")
        check('Mardröm efter köp: knappen startar Mjödhallen ☠', nm)
        allerr += errs; await pg.close()

        # köpkortet och Återställ köp som förut
        pg, errs = await open_app(b, rec=rec_for(FREE), mockst={'next': 'cancel'})
        await pg.evaluate("()=>window.__klamp.go('sLevels')"); await pg.wait_for_timeout(900)
        await pg.evaluate("()=>document.querySelector('.mnode.cur').click()"); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('köpkortet: öppnas från kartan med Apples pris', c['vis'] and c['go'] == 'Lås upp – 39,00 kr', c['go'])
        await pg.screenshot(path=str(OUT / 'ios_buycard.png'))
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        check('köpkortet: avbrutet köp', 'avbröts' in (await card(pg))['st'])
        await setmock(pg, next='pending'); await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        check('köpkortet: väntande köp', 'väntar på godkännande' in (await card(pg))['st'])
        await pg.evaluate("()=>window.__store.approve()"); await pg.wait_for_timeout(300)
        check('köpkortet: godkänt köp låser upp', await pg.evaluate("()=>window.__klamp.IAP.owned&&window.__klamp.nodeOpen(6)"))
        await pg.click('#buyGo'); await pg.wait_for_timeout(400); await pg.click('#ncPlay'); await pg.wait_for_timeout(500)
        check('köpkortet: kapitel 2 startar efter köp', await started(pg) == 'ship'); await stop(pg)
        allerr += errs; await pg.close()
        pg, errs = await open_app(b, rec=rec_for(FREE), mockst={'server': True, 'local': False})
        await pg.evaluate("()=>window.__klamp.go('sSet')"); await pg.wait_for_timeout(300)
        await pg.click('#bRestore'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("()=>({owned:window.__klamp.IAP.owned,v:document.querySelector('#vIap').textContent})")
        check('Återställ köp i inställningarna', r['owned'] and 'Upplåst' in r['v'], r)
        allerr += errs; await pg.close()
        pg, errs = await open_app(b, rec=rec_for(FREE), mockst={'server': False, 'local': False})
        await pg.evaluate("()=>window.__klamp.showBuy(6)"); await pg.wait_for_timeout(400)
        await pg.click('#buyRest'); await pg.wait_for_timeout(500)
        check('Återställ köp utan tidigare köp: meddelande', 'Inget tidigare köp' in (await card(pg))['st'])
        allerr += errs; await pg.close()

        await b.close()
    bad = [n for n, ok in RES if not ok]
    print(f'\n{len(RES) - len(bad)}/{len(RES)} OK' + ('' if not bad else '  FAIL: ' + ', '.join(bad)))
    print('\n'.join(allerr[:20]) or 'no errors')

asyncio.run(main())
