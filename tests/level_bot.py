"""Spelar en vanlig bana med bot.
Exempel:  python3 tests/level_bot.py 0 perfect     (banindex i LEVELS, mode perfect|sloppy|none)"""
import asyncio, sys, json
from playwright.async_api import async_playwright
from common import open_game, OUT

async def main():
    li = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    mode = sys.argv[2] if len(sys.argv) > 2 else 'perfect'
    secs = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        await pg.evaluate(f"()=>window.__klamp.startLevel({li})")
        if mode != 'none':
            await pg.evaluate(f"()=>window.__bot('{mode}')")
        for _ in range(secs):
            await pg.wait_for_timeout(1000)
            if not await pg.evaluate("()=>window.__klamp.G().on"):
                break
        r = await pg.evaluate("()=>{const G=window.__klamp.G();return {id:G.lv.id,over:G.over,hearts:G.hearts,stats:G.stats,score:G.score,maxCombo:G.maxCombo,res:document.querySelector('#rTitle').textContent+' '+document.querySelector('#rStars').textContent}}")
        print(json.dumps(r, ensure_ascii=False))
        await pg.screenshot(path=str(OUT / f'level_{li}.png'))
        print('\n'.join(errs[:20]) or 'no errors')
        await b.close()

asyncio.run(main())
