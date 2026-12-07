"""Spelar in ljudet från ett minispel (utan att spela) till en .npz-fil för beat_analysis.py.
Exempel:  python3 tests/record_audio.py ship chip 1 15000      (typ, stil chip|ork|techno, variant, millisekunder)
          python3 tests/record_audio.py hall chip 1 15000 2    (Mjödhallen: sista talet väljer låt 0–3)"""
import asyncio, sys, numpy as np
from playwright.async_api import async_playwright
from common import open_game, OUT

async def main():
    typ = sys.argv[1] if len(sys.argv) > 1 else 'hall'
    style = sys.argv[2] if len(sys.argv) > 2 else 'chip'
    v = sys.argv[3] if len(sys.argv) > 3 else '1'
    ms = int(sys.argv[4]) if len(sys.argv) > 4 else 15000
    song = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        await pg.evaluate(f"()=>{{window.__klamp.SET.style='{style}';window.__klamp.SET.hallSong={song}}}")
        vv = "'e'" if v == 'e' else v
        await pg.evaluate(f"()=>window.__klamp.startMini('{typ}',{{v:{vv}}})")
        await pg.evaluate("""()=>{const K=window.__klamp,A=K.A,c=K.ctx();const sp=c.createScriptProcessor(4096,1,1);window.__pcm=[];window.__t0=null;
          sp.onaudioprocess=e=>{window.__pcm.push(Array.from(e.inputBuffer.getChannelData(0)));if(window.__t0===null)window.__t0=e.playbackTime;};
          const z=c.createGain();z.gain.value=0;A.out.connect(sp);sp.connect(z);z.connect(c.destination);}""")
        await pg.wait_for_timeout(ms)
        d = await pg.evaluate("()=>{const K=window.__klamp;return {pcm:window.__pcm.flat(),sr:K.ctx().sampleRate,t0:window.__t0,et0:K.E.t0,bpm:K.E.lv.bpm}}")
        out = OUT / (f'audio_{typ}_{style}.npz' if not song else f'audio_{typ}{song}_{style}.npz')
        np.savez(out, x=np.array(d['pcm'], dtype=np.float32), sr=d['sr'], t0=d['t0'], et0=d['et0'], bpm=d['bpm'])
        print(out, errs or 'no errors')
        await b.close()

asyncio.run(main())
