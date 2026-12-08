"""Spelar hela kapitel 1 utan köp, via kartan och Nästa-knappen, med testbutiken (tests/iap_mock.js).
Efter sista gratisbanan ska Nästa visa köpkortet i stället för att starta kapitel 2. Ett godkänt köp öppnar sedan kapitel 2.
Tar några minuter (bottarna spelar i realtid).
Exempel:  python3 tests/iap_chapter.py            (webbens index.html)
          KLAMP_URL=file:///…/ios/App/App/public/index.html python3 tests/iap_chapter.py allopen
          (appens bygge, med en gammal allOpen=true i sparfilen)"""
import asyncio, pathlib, json, sys
from playwright.async_api import async_playwright
from common import URL, OUT, PHONE, BOTS, launch_kw, watch_errors

MOCK = str(pathlib.Path(__file__).with_name('iap_mock.js'))

async def wait_end(pg, secs=240):
    for _ in range(secs):
        await pg.wait_for_timeout(1000)
        if not await pg.evaluate("()=>window.__klamp.G().on"):
            return True
    return False

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        pg = await b.new_page(**PHONE)
        errs = watch_errors(pg)
        await pg.add_init_script(path=MOCK)
        await pg.goto(URL)
        ao = 'allopen' in sys.argv[1:]
        await pg.evaluate("ao=>{localStorage.clear();localStorage.setItem('klamp3.set',JSON.stringify({lang:'sv',v5:true,v6:true,tutDone:true,sagaSeen:true,allOpen:ao}));localStorage.setItem('klamp.iapmock',JSON.stringify({next:'ok'}))}", ao)
        await pg.reload(); await pg.wait_for_timeout(500)
        if ao:
            o = await pg.evaluate("()=>[...Array(window.__klamp.SAGA.length).keys()].filter(n=>window.__klamp.nodeOpen(n))")
            print('allOpen=true, öppna noder vid start:', o)
        await pg.evaluate(BOTS)
        await pg.evaluate("()=>window.__klamp.go('sLevels')"); await pg.wait_for_timeout(800)
        await pg.click('.mnode.cur', force=True); await pg.wait_for_timeout(400)
        await pg.click('#ncPlay'); await pg.wait_for_timeout(600)
        played = []
        for step in range(6):
            g = await pg.evaluate("()=>{const G=window.__klamp.G();return {on:G.on,id:G.mini?G.mini.node:G.lv.id,mini:!!G.mini}}")
            if not g['on']:
                print('stannade', g); break
            await pg.evaluate("()=>window.__klamp.G().mini?window.__mbot('perfect'):window.__bot('perfect')")
            await wait_end(pg)
            r = await pg.evaluate("()=>({t:document.querySelector('#rTitle').textContent,next:!document.querySelector('#rNext').hidden&&!document.querySelector('#rNext').disabled,id:window.__klamp.G().mini?window.__klamp.SAGA[window.__klamp.G().mini.node].id:window.__klamp.G().lv.id})")
            played.append(r); print('spelade', r)
            if step == 5:
                await pg.screenshot(path=str(OUT / 'iap_chapter_res.png'))
            await pg.click('#rNext'); await pg.wait_for_timeout(900)
        s = await pg.evaluate("()=>{const K=window.__klamp;return {buy:!document.querySelector('#buyCard').hidden,on:K.G().on,done:[0,1,2,3,4,5].map(K.nodeDone),open5:K.nodeOpen(6)}}")
        print('efter kapitel 1', s)
        await pg.screenshot(path=str(OUT / 'iap_chapter_buy.png'))
        ok1 = [r['id'] for r in played] == ['skog', 'bro', 'n_hall1', 'gard', 'n_raft1', 'grotta'] and all(r['t'] == 'SEGER!' and r['next'] for r in played)
        ok2 = s['buy'] and not s['on'] and all(s['done']) and not s['open5']
        await pg.wait_for_function("()=>/39,00/.test(document.querySelector('#buyGo').textContent)", timeout=5000)
        await pg.click('#buyGo'); await pg.wait_for_timeout(600)
        await pg.click('#buyGo'); await pg.wait_for_timeout(600)
        await pg.click('#ncPlay'); await pg.wait_for_timeout(600)
        g = await pg.evaluate("()=>{const G=window.__klamp.G();return {on:G.on,mini:G.mini&&G.mini.type}}")
        ok3 = g['on'] and g['mini'] == 'ship'
        print('kapitel 1 klart utan köp:', 'PASS' if ok1 else 'FAIL')
        print('Nästa efter Gravhögen visar köpkortet:', 'PASS' if ok2 else 'FAIL')
        print('kapitel 2 startar efter köp:', 'PASS' if ok3 else 'FAIL', g)
        print('\n'.join(errs[:20]) or 'no errors')
        await b.close()

asyncio.run(main())
