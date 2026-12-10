"""Bossfighterna: spelar varje bana med en boss och kollar att bossens egen takt dyker upp.
Exempel:  python3 tests/boss_check.py                 (alla bossbanor, perfect, tre åt gången)
          python3 tests/boss_check.py 3,10 sloppy     (bara Gravhögen och Jättens borg, slarvig bot)
Med perfect ska varje bana vinnas, med minst två åskslag och bossens rytm i rätt längd för takten.
Med sloppy kollas bara att inget går fel (slarvet slumpas, så banan kan förloras)."""
import asyncio, sys, json
from playwright.async_api import async_playwright
from common import open_game

async def run(p, li, mode):
    b, pg, errs = await open_game(p)
    await pg.evaluate(f"()=>window.__klamp.startLevel({li})")
    if mode != 'none':
        await pg.evaluate(f"()=>window.__bot('{mode}')")
    for _ in range(420):
        await pg.wait_for_timeout(1000)
        if not await pg.evaluate("()=>window.__klamp.G().on"):
            break
    r = await pg.evaluate("""()=>{const K=window.__klamp,G=K.G(),bo=G.foes.find(f=>f.boss),cs=G.cycles.filter(c=>c&&c.cmd==='BOSS');
      return {id:G.lv.id,boss:bo&&bo.t,over:G.over,hearts:G.hearts,hp:bo&&bo.hp,bpb:G.lv.bpb||4,
        beats:cs.map(c=>c.pat+':'+(c.result||'?')),hits:G.bossHits||0,ph2:!!(bo&&bo.ph2)}}""")
    r['errs'] = errs[:5]
    await b.close()
    return li, r

async def main():
    sel = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != 'all' else ''
    mode = sys.argv[2] if len(sys.argv) > 2 else 'perfect'
    par = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    async with async_playwright() as p:
        b, pg, _ = await open_game(p)
        lv = await pg.evaluate("()=>{const K=window.__klamp;return K.LEVELS.map((L,i)=>L.objs.some(o=>K.FOES[o.t]&&K.FOES[o.t].boss)?i:-1).filter(i=>i>=0)}")
        await b.close()
        todo = [int(x) for x in sel.split(',')] if sel else lv
        out, ok = {}, True
        for i in range(0, len(todo), par):
            for li, r in await asyncio.gather(*[run(p, li, mode) for li in todo[i:i + par]]):
                out[li] = r
        for li in todo:
            r = out[li]
            want = 8 if r['bpb'] == 4 else 6
            lens = all(len(x.split(':')[0]) == want for x in r['beats'])
            if mode == 'perfect':
                good = r['over'] == 'victory' and r['hits'] >= 2 and len(r['beats']) >= 2 and lens and not r['errs']
            else:
                good = not r['errs'] and lens
            ok &= good
            print(('OK  ' if good else 'FEL ') + json.dumps(r, ensure_ascii=False))
        print('ALLA OK' if ok else 'NÅGOT FALLERADE')
        sys.exit(0 if ok else 1)

asyncio.run(main())
