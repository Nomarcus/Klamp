"""Testar fritt spel i sagan: banan fri1 öppnas efter Sköldmuren, går att vinna och låser upp nästa nod.
Exempel:  python3 tests/free_saga.py"""
import asyncio
from playwright.async_api import async_playwright
from common import open_game, OUT

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        await pg.evaluate("()=>{const B=document.querySelector('#segLang button[data-l=sv]');if(B)B.click();}")
        n = await pg.evaluate("""()=>{const K=window.__klamp,R=K.REC();K.SET.sagaSeen=true;const n=K.SAGA.findIndex(x=>x.id==='fri1');
            for(let i=0;i<n;i++)R[K.SAGA[i].id]={stars:3,score:1,won:1};K.saveGame&&K.saveGame();return n}""")
        print('node', n, await pg.evaluate(f"()=>{{const K=window.__klamp;return [K.curNode(),K.nodeOpen({n}),K.nodeOpen({n}+1)]}}"))
        await pg.evaluate("()=>window.__klamp.go('sLevels')"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path=str(OUT / 'free_map.png'))
        await pg.evaluate(f"()=>window.__klamp.startNode({n})"); await pg.wait_for_timeout(600)
        print('started', await pg.evaluate("()=>{const G=window.__klamp.G();return [G.on,G.lv.id,G.free]}"))
        await pg.evaluate("()=>window.__bot('perfect')")
        for _ in range(240):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>window.__klamp.G().on"):
                break
        print('result', await pg.evaluate(f"()=>{{const K=window.__klamp;return [document.querySelector('#rTitle').textContent,K.nodeDone({n}),K.nodeOpen({n}+1),K.curNode()]}}"))
        await pg.screenshot(path=str(OUT / 'free_result.png'))
        print(errs or 'no errors')
        await b.close()

asyncio.run(main())
