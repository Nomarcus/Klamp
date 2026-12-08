"""Testar gratisdelen och köpspärren med testbutiken (tests/iap_mock.js), utan att spela banorna.
Kollar webben (allt öppet), kartan, minispelsmenyn, "Öppna alla banor", en gammal sparfil, avbrutet,
misslyckat, väntande och godkänt köp, inget nät, återbetalning, omstart och återställning.
Exempel:  python3 tests/iap_flow.py"""
import asyncio, json, pathlib
from playwright.async_api import async_playwright
from common import URL, OUT, PHONE, BOTS, launch_kw, watch_errors

MOCK = str(pathlib.Path(__file__).with_name('iap_mock.js'))
FREE = ['skog', 'bro', 'n_hall1', 'gard', 'n_raft1', 'grotta']  # Midgard: gratisdelen
NF = len(FREE)
RES = []

def check(name, ok, info=''):
    RES.append((name, bool(ok)))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))

async def open_page(b, mock=True, rec=None, mockst=None, lang='sv', allopen=False, gold=None):
    pg = await b.new_page(**PHONE)
    errs = watch_errors(pg)
    if mock:
        await pg.add_init_script(path=MOCK)
    await pg.goto(URL)
    await pg.evaluate("""([rec,ms,lang,ao,gold])=>{localStorage.clear();
        localStorage.setItem('klamp3.set',JSON.stringify({lang,v5:true,v6:true,tutDone:true,sagaSeen:true,allOpen:ao,mapSeen:99}));
        localStorage.setItem('klamp3.rec',JSON.stringify(rec||{}));
        if(gold!=null)localStorage.setItem('klamp6.save',JSON.stringify({gold}));
        if(ms)localStorage.setItem('klamp.iapmock',JSON.stringify(ms));}""", [rec, mockst, lang, allopen, gold])
    await pg.reload()
    await pg.wait_for_timeout(400)
    await pg.evaluate(BOTS)
    return pg, errs

def rec_for(ids):
    return {i: ({'stars': 3, 'score': 1000} if not i.startswith('n_') else {'won': True, 'best': 10}) for i in ids}

async def started(pg):
    return await pg.evaluate("()=>{const G=window.__klamp.G();return G.on?(G.mini?G.mini.type:G.lv.id):null}")

async def stop(pg):
    await pg.evaluate("()=>{const K=window.__klamp;if(K.G().on){leaveGame();engStop(true);}K.go('sLevels')}")
    await pg.wait_for_timeout(300)

async def card(pg):
    return await pg.evaluate("()=>({vis:!document.querySelector('#buyCard').hidden,go:document.querySelector('#buyGo').textContent,goDis:document.querySelector('#buyGo').disabled,st:document.querySelector('#buySt').textContent,items:document.querySelectorAll('#buyList li').length})")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        allerr = []
        all_ids = None

        # --- webben: ingen butik, allt är öppet som förut
        pg, errs = await open_page(b, mock=False, rec=rec_for(FREE))
        all_ids = await pg.evaluate("()=>window.__klamp.SAGA.map(N=>N.id)")
        w = await pg.evaluate("()=>{const K=window.__klamp;return {on:K.IAP.on,full:K.fullGame(),open5:K.nodeOpen(6)}}")
        check('webb: ingen spärr', not w['on'] and w['full'] and w['open5'], w)
        await pg.evaluate("()=>window.__klamp.startNode(6)"); await pg.wait_for_timeout(500)
        check('webb: kapitel 2 startar', await started(pg) == 'ship')
        allerr += errs; await pg.close()

        # --- appen, ny spelare: gratisdelen går att spela, resten är låst
        pg, errs = await open_page(b, allopen=True)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {on:K.IAP.on,owned:K.IAP.owned,ready:K.IAP.ready,open:[...Array(K.SAGA.length).keys()].map(K.nodeOpen)}}")
        check('app: spärren är på, inte köpt', s['on'] and not s['owned'] and s['ready'], s['ready'])
        check('app: "Öppna alla" öppnar bara kapitel 1', all(s['open'][:NF]) and not any(s['open'][NF:]))
        await pg.evaluate("()=>window.__klamp.startLevel(0,'free')"); await pg.wait_for_timeout(400)
        check('app: övningen startar', await started(pg) is not None and await pg.evaluate("()=>!!window.__klamp.G().tut")); await stop(pg)
        for n, want in [(0, 'skog'), (2, 'hall'), (4, 'raft'), (5, 'grotta')]:
            await pg.evaluate(f"()=>window.__klamp.startNode({n})"); await pg.wait_for_timeout(400)
            check(f'app: gratisnod {n} startar', await started(pg) == want); await stop(pg)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.tab='mini';K.go('sLevels')}"); await pg.wait_for_timeout(500)
        mm = await pg.evaluate("()=>({open:[...document.querySelectorAll('.mcard:not(.lk) [data-mp]')].map(b=>b.dataset.mp+b.dataset.v),locked:[...document.querySelectorAll('.mcard.lk .ls')].map(e=>e.textContent)})")
        check('minispelsmenyn: bara Jarlens fest och Flottfärden (normal + endless)', sorted(mm['open']) == ['hall1', 'halle', 'raft1', 'rafte'], mm['open'])
        nmt = await pg.evaluate("()=>Object.keys(window.__klamp.MVAR).length")
        check('minispelsmenyn: låsta visar "Ingår i hela sagan"', len(mm['locked']) == nmt - 2 and all('hela sagan' in t for t in mm['locked']), (len(mm['locked']), nmt - 2))
        await pg.screenshot(path=str(OUT / 'iap_minimenu.png'))
        for t, v in [('ship', '1'), ('hall', '2'), ('eagle', "'e'")]:
            await pg.evaluate(f"()=>window.__klamp.startMini('{t}',{{v:{v}}})"); await pg.wait_for_timeout(300)
            check(f'minispel {t} {v} startar inte', await started(pg) is None)
        await pg.evaluate("()=>window.__klamp.startMini('hall',{v:'e'})"); await pg.wait_for_timeout(400)
        check('Jarlens fest endless startar', await started(pg) == 'hall'); await stop(pg)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.tab='saga';K.SET.allOpen=false;K.go('sLevels')}"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>openNode(5)"); await pg.wait_for_timeout(200)
        c = await card(pg)
        check('kapitel 1 inte klart: inget köpkort, vanligt låst kort', not c['vis'] and await pg.evaluate("()=>!document.querySelector('#nodeCard').hidden"))
        allerr += errs; await pg.close()

        # --- gammal sparfil med hela sagan klar: progress finns kvar men är låst
        pg, errs = await open_page(b, rec=rec_for(all_ids), gold=999)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {open:[...Array(K.SAGA.length).keys()].map(K.nodeOpen),done10:K.nodeDone(10),gold:K.SAVE.gold}}")
        check('gammal sparfil: kapitel 2–7 låsta', all(s['open'][:NF]) and not any(s['open'][NF:]))
        check('gammal sparfil: framstegen finns kvar', s['done10'] and s['gold'] == 999)
        await pg.evaluate("()=>window.__klamp.startNode(10)"); await pg.wait_for_timeout(300)
        check('gammal sparfil: startNode(10) visar köpkortet', await started(pg) is None and (await card(pg))['vis'])
        await pg.evaluate("()=>document.querySelector('#buyFree').click()"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>window.__klamp.startLevel(window.__klamp.LEVELS.findIndex(l=>l.id==='torn'))"); await pg.wait_for_timeout(300)
        check('gammal sparfil: startLevel(torn) startar inte', await started(pg) is None)
        await pg.evaluate("()=>{document.querySelector('#buyCard').hidden=true;window.__klamp.go('sLevels')}"); await pg.wait_for_timeout(600)
        lk = await pg.evaluate("()=>document.querySelectorAll('.mnode.lk').length")
        nl = await pg.evaluate("()=>window.__klamp.SAGA.length")
        check(f'kartan: alla utom de {NF} gratisnoderna låsta ({nl - NF})', lk == nl - NF, lk)
        allerr += errs; await pg.close()

        # --- köpflöden efter kapitel 1
        pg, errs = await open_page(b, rec=rec_for(FREE), gold=345, mockst={'next': 'cancel'})
        await pg.evaluate("()=>window.__klamp.go('sLevels')"); await pg.wait_for_timeout(900)
        await pg.screenshot(path=str(OUT / 'iap_map.png'))
        await pg.evaluate("()=>document.querySelector('.mnode.cur').click()"); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('kartan: nästa kapitel öppnar köpkortet', c['vis'] and c['items'] == 5, c)
        check('priset kommer från butiken', '39,00 kr' in c['go'] and not c['goDis'], c['go'])
        await pg.screenshot(path=str(OUT / 'iap_card_sv.png'))
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('avbrutet köp: meddelande, fortfarande låst', 'avbröts' in c['st'] and not await pg.evaluate("()=>window.__klamp.IAP.owned"), c['st'])
        await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock'));s.next='fail';localStorage.setItem('klamp.iapmock',JSON.stringify(s))}")
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        check('misslyckat köp: meddelande', 'gick inte igenom' in (await card(pg))['st'])
        await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock'));s.offline=true;localStorage.setItem('klamp.iapmock',JSON.stringify(s));const K=window.__klamp;K.IAP.product=null;}")
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('inget nät: tydligt meddelande och "Försök igen"', 'Ingen kontakt' in c['st'] and 'Försök igen' in c['go'], c)
        await pg.screenshot(path=str(OUT / 'iap_card_offline.png'))
        await pg.click('#buyFree'); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>window.__klamp.startNode(3)"); await pg.wait_for_timeout(400)
        check('inget nät: gratisdelen går att spela', await started(pg) == 'gard'); await stop(pg)
        await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock'));s.offline=false;s.next='pending';localStorage.setItem('klamp.iapmock',JSON.stringify(s))}")
        await pg.evaluate("()=>window.__klamp.showBuy(6)"); await pg.wait_for_timeout(500)
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('väntande köp: meddelande, fortfarande låst', 'väntar på godkännande' in c['st'] and not await pg.evaluate("()=>window.__klamp.nodeOpen(6)"), c['st'])
        await pg.screenshot(path=str(OUT / 'iap_card_pending.png'))
        await pg.evaluate("()=>window.__klampStoreMock.approve()"); await pg.wait_for_timeout(300)
        c = await card(pg)
        check('väntande köp godkänt: upplåst av sig själv', 'Tack' in c['st'] and 'Fortsätt sagan' in c['go'] and await pg.evaluate("()=>window.__klamp.nodeOpen(6)"), c)
        await pg.screenshot(path=str(OUT / 'iap_card_ok.png'))
        await pg.evaluate("()=>window.__klampStoreMock.revoke()"); await pg.wait_for_timeout(300)
        check('återbetalat köp: låst igen', not await pg.evaluate("()=>window.__klamp.nodeOpen(6)"))
        await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock'));s.next='ok';localStorage.setItem('klamp.iapmock',JSON.stringify(s))}")
        await pg.evaluate("()=>window.__klamp.showBuy(6)"); await pg.wait_for_timeout(300)
        await pg.click('#buyGo'); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('godkänt köp: upplåst', 'Tack' in c['st'] and await pg.evaluate("()=>window.__klamp.IAP.owned"), c['st'])
        await pg.click('#buyGo'); await pg.wait_for_timeout(400)
        nc = await pg.evaluate("()=>({buy:document.querySelector('#buyCard').hidden,node:!document.querySelector('#nodeCard').hidden,name:document.querySelector('#ncName').textContent})")
        check('"Fortsätt sagan" visar kapitel 2', nc['buy'] and nc['node'], nc['name'])
        await pg.click('#ncPlay'); await pg.wait_for_timeout(500)
        check('kapitel 2 startar efter köp', await started(pg) == 'ship'); await stop(pg)
        # omstart: köprätten läses från butiken igen, framstegen finns kvar
        await pg.reload(); await pg.wait_for_timeout(600)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {owned:K.IAP.owned,open5:K.nodeOpen(6),rec:!!K.REC().grotta,gold:K.SAVE.gold}}")
        check('omstart: fortfarande upplåst, framsteg och guld kvar', s['owned'] and s['open5'] and s['rec'] and s['gold'] == 345, s)
        log = await pg.evaluate("()=>JSON.parse(localStorage.getItem('klamp.iapmock')).log")
        check('köprätten läses från butiken vid start', log.count('entitlement') >= 2, log[-4:])
        allerr += errs; await pg.close()

        # --- återställning: köpt på Apple-ID:t men inte på den här enheten
        pg, errs = await open_page(b, rec=rec_for(FREE), mockst={'server': True, 'local': False})
        await pg.evaluate("()=>window.__klamp.go('sSet')"); await pg.wait_for_timeout(400)
        r = await pg.evaluate("()=>({vis:!document.querySelector('#rowIap').hidden,v:document.querySelector('#vIap').textContent})")
        check('inställningar: raden "Hela sagan" syns i appen', r['vis'] and r['v'] == 'Gratisdel', r)
        await pg.click('#bRestore'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("()=>({owned:window.__klamp.IAP.owned,v:document.querySelector('#vIap').textContent,s:document.querySelector('#sIap').textContent})")
        check('återställ köp i inställningarna: upplåst', r['owned'] and 'Upplåst' in r['v'], r)
        await pg.screenshot(path=str(OUT / 'iap_settings.png'))
        allerr += errs; await pg.close()
        pg, errs = await open_page(b, rec=rec_for(FREE), mockst={'server': False, 'local': False})
        await pg.evaluate("()=>window.__klamp.showBuy(6)"); await pg.wait_for_timeout(400)
        await pg.click('#buyRest'); await pg.wait_for_timeout(500)
        check('återställ utan tidigare köp: meddelande', 'Inget tidigare köp' in (await card(pg))['st'])
        await pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('klamp.iapmock'));s.restoreCancel=true;localStorage.setItem('klamp.iapmock',JSON.stringify(s))}")
        await pg.click('#buyRest'); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('återställ avbruten: inget felmeddelande, kortet kvar', c['vis'] and c['st'] == '' and not c['goDis'], c)
        allerr += errs; await pg.close()

        # --- engelska
        pg, errs = await open_page(b, rec=rec_for(FREE), lang='en', mockst={'price': '$3.99'})
        await pg.evaluate("()=>window.__klamp.go('sLevels')"); await pg.wait_for_timeout(500)
        await pg.evaluate("()=>window.__klamp.showBuy(6)"); await pg.wait_for_timeout(500)
        c = await card(pg)
        check('engelska: lokaliserat pris från butiken', c['go'] == 'Unlock – $3.99', c['go'])
        await pg.screenshot(path=str(OUT / 'iap_card_en.png'))
        allerr += errs; await pg.close()

        await b.close()
        bad = [n for n, ok in RES if not ok]
        print(f'\n{len(RES) - len(bad)}/{len(RES)} OK' + ('' if not bad else '  FAIL: ' + ', '.join(bad)))
        print('\n'.join(allerr[:20]) or 'no errors')

asyncio.run(main())
