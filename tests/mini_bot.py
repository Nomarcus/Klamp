"""Spelar minispel med bot och skriver ut resultatet.
Exempel:  python3 tests/mini_bot.py perfect ship:1,hall:2,run:e
  mode: perfect | sloppy | none      typ:variant  (1 = vanlig, 2 = svår, n = mardröm, e = endless)
  SECS=120 sätter max antal sekunder per spel."""
import asyncio, sys, json, os
from playwright.async_api import async_playwright
from common import open_game, OUT

RESULT = """()=>{const K=window.__klamp,G=K.G(),m=G.mini;const o={t:Math.round(K.songTimeAt(performance.now())),over:G.over,hearts:G.hearts,stats:G.stats,score:G.score,
 res:document.querySelector('#rTitle').textContent+' '+document.querySelector('#rStars').textContent};
 o.stage=m.stage;o.bpm=m.cfg.bpm;for(const k of ['dist','rd','cr','meter','hit','tot','got','best','round','rounds','rock'])if(m[k]!==undefined)o[k]=typeof m[k]==='number'?Math.round(m[k]*10)/10:m[k];return o;}"""

async def play(pg, typ, mode, secs):
    t_, v_ = typ.split(':') if ':' in typ else (typ, '1')
    vv = f"'{v_}'" if v_ in ('e', 'n') else v_
    await pg.evaluate(f"()=>window.__klamp.startMini('{t_}',{{v:{vv}}})")
    if mode != 'none':
        await pg.evaluate(f"()=>window.__mbot('{mode}')")
    for _ in range(secs):
        await pg.wait_for_timeout(1000)
        if not await pg.evaluate("()=>window.__klamp.G().on"):
            break
    return await pg.evaluate(RESULT)

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'perfect'
    types = sys.argv[2].split(',') if len(sys.argv) > 2 else ['ship', 'smith', 'hall', 'duel', 'eagle', 'run', 'shield', 'fish']
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        for typ in types:
            r = await play(pg, typ, mode, int(os.environ.get('SECS', '150')))
            print(typ, mode, json.dumps(r, ensure_ascii=False))
            await pg.screenshot(path=str(OUT / f"mini_{typ.replace(':', '_')}.png"))
        print('\n'.join(errs[:20]) or 'no errors')
        await b.close()

asyncio.run(main())
