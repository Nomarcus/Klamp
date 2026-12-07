"""Testar sagaflödet: misslyckas med ett minispel två gånger, hoppar över det, spelar nästa bana och går vidare."""
import asyncio
from playwright.async_api import async_playwright
from common import open_game, OUT

async def wait_end(pg, secs):
    for _ in range(secs):
        await pg.wait_for_timeout(1000)
        if not await pg.evaluate("()=>window.__klamp.G().on"):
            return

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.sagaSeen=true;const R=K.REC();R.skog={stars:3,score:1};R.bro={stars:2,score:1};}")
        print('open:', await pg.evaluate("()=>{const K=window.__klamp;return [K.curNode(),K.nodeOpen(2),K.nodeOpen(3)]}"))
        for k in range(2):
            await pg.evaluate("()=>window.__klamp.startNode(2)")
            await wait_end(pg, 120)
            print('try', k, await pg.evaluate("()=>[document.querySelector('#rTitle').textContent,document.querySelector('#rSkip').hidden]"))
        await pg.click('#rSkip'); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>window.__bot('perfect')")
        await wait_end(pg, 200)
        print('level:', await pg.evaluate("()=>[document.querySelector('#rTitle').textContent,document.querySelector('#rNext').disabled]"))
        await pg.click('#rNext'); await pg.wait_for_timeout(1500)
        print('next:', await pg.evaluate("()=>{const G=window.__klamp.G();return [G.on,G.lv.id]}"))
        await pg.evaluate("()=>{window.__klamp.G().on=false;window.__klamp.go('sLevels')}"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=str(OUT / 'saga_map.png'))
        print(errs or 'no errors')
        await b.close()

asyncio.run(main())
