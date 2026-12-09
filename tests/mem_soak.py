"""Långkörning: spelar banor, minispel och menyer om och om igen och mäter om något växer.
Var 20:e sekund: JS-minne efter skräpsamling, ljudnoder (AudioHandlers), DOM-noder, lyssnare,
skapade ljudnoder per sekund och långa bildrutor. Musiken laggar om sidan blir långsammare med tiden,
så inget av det får växa i en lång session.
Mäter också ljudtrådens belastning (renderCapacity) och skripttiden per intervall.
Exempel:  python3 tests/mem_soak.py [minuter=15] [chip|ork|techno]     (KLAMP_URL väljer fil, som i de andra testerna)"""
import asyncio, json, sys, time
from playwright.async_api import async_playwright
from common import URL, OUT, PHONE, BOTS, launch_kw, watch_errors

MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 15
STYLE = sys.argv[2] if len(sys.argv) > 2 else 'chip'
# räknar ljudnoder som skapas, och bildrutor som tar för lång tid (läggs in före spelet laddas)
PROBE = """(()=>{const P=window.__probe={nodes:0,long50:0,long100:0,frames:0,worst:0,pumpLate:0};
 const B=(window.BaseAudioContext||window.AudioContext).prototype;
 for(const k of Object.getOwnPropertyNames(B))if(/^create(?!Buffer$|PeriodicWave$)/.test(k)&&typeof B[k]==='function'){const f=B[k];B[k]=function(){P.nodes++;return f.apply(this,arguments);};}
 let last=0;const tick=t=>{if(last){const d=t-last;P.frames++;if(d>50)P.long50++;if(d>100)P.long100++;if(d>P.worst)P.worst=d;}last=t;requestAnimationFrame(tick);};requestAnimationFrame(tick);})();"""
# letar arrayer, Map och Set i spelets tillstånd som kan växa
SCAN = """()=>{const K=window.__klamp,out=[],seen=new Set();
 const walk=(o,path,d)=>{if(!o||typeof o!=='object'||seen.has(o)||d>4)return;seen.add(o);
  if(o instanceof AudioNode||o instanceof AudioParam||o instanceof AudioBuffer||o instanceof Node||o instanceof CanvasRenderingContext2D)return;
  if(Array.isArray(o)||ArrayBuffer.isView(o)){if(!ArrayBuffer.isView(o))out.push([path,o.length]);if(ArrayBuffer.isView(o))return;}
  if(o instanceof Map||o instanceof Set){out.push([path,o.size]);return;}
  for(const k of Object.keys(o).slice(0,400)){let v;try{v=o[k];}catch(e){continue;}if(v&&typeof v==='object')walk(v,path+'.'+k,d+1);}};
 const roots={G:K.G(),E:K.E,A:K.A,SAVE:K.SAVE,SET:K.SET,REC:K.REC(),MINI:K.MINI,IAP:K.IAP};
 for(const [n,r] of Object.entries(roots))walk(r,n,0);
 return out.filter(x=>x[1]>=30).sort((a,b)=>b[1]-a[1]).slice(0,25);}"""

PLAN = [('level', 0), ('map', 0), ('mini', 'ship:1'), ('mini', 'hall:1'), ('menu', 0), ('mini', 'raft:1'),
        ('level', 1), ('village', 0), ('mini', 'smith:1'), ('mini', 'run:1'), ('map', 0), ('level', 2), ('mini', 'fish:1'), ('mini', 'eagle:1')]

async def metrics(cdp, ctxs):
    cap = None
    for cid in ctxs[-1:]:
        try:
            cap = (await cdp.send('WebAudio.getRealtimeData', {'contextId': cid}))['realtimeData']['renderCapacity']
        except Exception:
            pass
    await cdp.send('HeapProfiler.collectGarbage')
    m = {x['name']: x['value'] for x in (await cdp.send('Performance.getMetrics'))['metrics']}
    o = {k: m[k] for k in ('JSHeapUsedSize', 'AudioHandlers', 'Nodes', 'JSEventListeners', 'LayoutObjects', 'ArrayBufferContents', 'ScriptDuration', 'TaskDuration')}
    o['cap'] = cap
    return o

async def run_one(pg, kind, arg):
    if kind == 'level':
        await pg.evaluate(f"()=>{{window.__klamp.startLevel({arg});window.__bot('perfect')}}")
    elif kind == 'mini':
        t, v = arg.split(':')
        await pg.evaluate(f"()=>{{window.__klamp.startMini('{t}',{{v:{v}}});window.__mbot('perfect')}}")
    else:
        await pg.evaluate(f"()=>window.__klamp.go('{ {'map': 'sLevels', 'menu': 'sTitle', 'village': 'sVillage'}[kind] }')")
        await pg.wait_for_timeout(8000)
        return
    for _ in range(170):
        await pg.wait_for_timeout(1000)
        if not await pg.evaluate("()=>window.__klamp.G().on"):
            break
    await pg.wait_for_timeout(1500)
    await pg.evaluate("()=>{const G=window.__klamp.G();if(G.on)G.on=false;window.__klamp.go('sLevels')}")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        pg = await b.new_page(**PHONE)
        errs = watch_errors(pg)
        await pg.add_init_script(script=PROBE)
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send('Performance.enable')
        ctxs = []
        cdp.on('WebAudio.contextCreated', lambda e: ctxs.append(e['context']['contextId']))
        await cdp.send('WebAudio.enable')
        await pg.goto(URL)
        await pg.evaluate("(st)=>{localStorage.clear();localStorage.setItem('klamp3.set',JSON.stringify({lang:'sv',v5:true,v6:true,tutDone:true,sagaSeen:true,allOpen:true,mapSeen:99,style:st}))}", STYLE)
        await pg.reload(); await pg.wait_for_timeout(600); await pg.evaluate(BOTS)
        await pg.mouse.click(195, 600)  # ljudet startar på en användargest
        t0 = time.time(); rows = []; done = asyncio.Event()

        async def sampler():
            prev = None
            while not done.is_set():
                m = await metrics(cdp, ctxs)
                pr = await pg.evaluate("()=>Object.assign({},window.__probe)")
                el = time.time() - t0
                dt_ = max(1, el - prev['t']) if prev else 1
                rate = (pr['nodes'] - prev['nodes']) / dt_ if prev else 0
                script = round(100 * (m['ScriptDuration'] - prev['sd']) / dt_, 1) if prev else 0
                row = dict(t=round(el), heapMB=round(m['JSHeapUsedSize'] / 1e6, 2), audio=int(m['AudioHandlers']), dom=int(m['Nodes']),
                           listeners=int(m['JSEventListeners']), ab=int(m['ArrayBufferContents']), nodesPerSec=round(rate),
                           long50=pr['long50'], long100=pr['long100'], worstMs=round(pr['worst']),
                           scriptPct=script, audioLoad=None if m['cap'] is None else round(100 * m['cap'], 2))
                pr['t'] = el; pr['sd'] = m['ScriptDuration']; prev = pr; rows.append(row); print(json.dumps(row), flush=True)
                try:
                    await asyncio.wait_for(done.wait(), 20)
                except asyncio.TimeoutError:
                    pass

        st = asyncio.create_task(sampler())
        scan0 = await pg.evaluate(SCAN)
        i = 0
        while time.time() - t0 < MIN * 60:
            kind, arg = PLAN[i % len(PLAN)]; i += 1
            print('->', kind, arg, flush=True)
            await run_one(pg, kind, arg)
        scan1 = await pg.evaluate(SCAN)
        done.set(); await st
        print('arrayer vid start:', json.dumps(scan0[:12], ensure_ascii=False))
        print('arrayer vid slut :', json.dumps(scan1[:12], ensure_ascii=False))
        (OUT / f'mem_soak_{STYLE}.json').write_text(json.dumps({'rows': rows, 'scan0': scan0, 'scan1': scan1}, ensure_ascii=False))
        print('\n'.join(errs[:10]) or 'no errors')
        await b.close()

asyncio.run(main())
