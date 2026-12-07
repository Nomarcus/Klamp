"""Skärmdumpar av fritt spel (bana fri1): inräkning, din tur, truppen och ett ! över en fiende som laddar.
Exempel:  python3 tests/free_shots.py"""
import asyncio
from playwright.async_api import async_playwright
from common import open_game, OUT

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        await pg.evaluate("()=>{const B=document.querySelector('#segLang button[data-l=sv]');if(B)B.click();}")
        li = await pg.evaluate("()=>window.__klamp.LEVELS.findIndex(l=>l.id==='fri1')")
        await pg.evaluate(f"()=>window.__klamp.startLevel({li})")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=str(OUT / 'free_intro.png'))
        await pg.evaluate("()=>{const b=document.querySelector('#lvIntro button, #lvIntro');if(b&&b.click)b.click();}")
        await pg.evaluate("()=>window.__fbot('perfect')")
        shots = [('count', '()=>{const K=window.__klamp;return K.songTimeAt(performance.now())>=K.E.beat*2.2}'),
                 ('you', '()=>{const K=window.__klamp;return K.songTimeAt(performance.now())>=K.E.bar*(1.8)}'),
                 ('army', '()=>{const K=window.__klamp;return K.songTimeAt(performance.now())>=K.E.bar*2.4}'),
                 ('warn', '()=>{const K=window.__klamp,G=K.G(),st=K.songTimeAt(performance.now());return G.foes.some(f=>f.alive&&f.charge&&st>=f.charge.from+K.E.beat*.2&&st<f.charge.at-K.E.bar*.5&&((st/K.E.beat)%1)<.5)}'),
                 ('late', '()=>{const K=window.__klamp;return K.songTimeAt(performance.now())>=K.E.bar*34.3}')]
        for k, fn in shots:
            await pg.wait_for_function(fn, timeout=120000, polling=16)
            await pg.screenshot(path=str(OUT / f'free_{k}.png'))
        print(errs or 'no errors')
        await b.close()

asyncio.run(main())
