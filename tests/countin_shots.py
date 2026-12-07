"""Skärmdumpar av starten i minispelen: uppvärmning, inräkning, precis före och efter första slaget.
Exempel:  python3 tests/countin_shots.py ship,run"""
import asyncio, sys
from playwright.async_api import async_playwright
from common import open_game, OUT

async def main():
    types = sys.argv[1].split(',') if len(sys.argv) > 1 else ['ship', 'smith', 'hall', 'duel', 'eagle', 'run', 'shield', 'fish']
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        for t in types:
            await pg.evaluate(f"()=>window.__klamp.startMini('{t}',{{v:1}})")
            for k, expr in [('a', '-E.bar*0.45'), ('b', 'E.beat*1.3'), ('c', 'E.bar-E.beat*0.35'), ('d', 'E.bar+E.beat*0.1')]:
                await pg.wait_for_function(f"()=>{{const K=window.__klamp,E=K.E;return K.songTimeAt(performance.now())>={expr}}}", timeout=15000)
                await pg.screenshot(path=str(OUT / f'start_{t}_{k}.png'))
            await pg.evaluate("()=>{window.__klamp.G().on=false}"); await pg.wait_for_timeout(300)
        print(errs or 'no errors')
        await b.close()

asyncio.run(main())
