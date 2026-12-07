"""Gemensamt för testskripten: sökvägar, webbläsare och sidstart."""
import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = os.environ.get('KLAMP_URL', (ROOT / 'index.html').as_uri())
OUT = pathlib.Path(os.environ.get('KLAMP_OUT', ROOT / 'tests' / 'out'))
OUT.mkdir(parents=True, exist_ok=True)
BOTS = (ROOT / 'tests' / 'bots.js').read_text(encoding='utf-8')
PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
DESK = dict(viewport={'width': 1280, 'height': 800})

def launch_kw():
    kw = dict(args=['--autoplay-policy=no-user-gesture-required', '--no-sandbox'])
    exe = os.environ.get('CHROME') or next((p for p in ('/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(p)), None)
    if exe:
        kw['executable_path'] = exe
    return kw

def watch_errors(pg):
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text)
          if m.type == 'error' and 'fonts' not in m.text and 'ERR_' not in m.text else None)
    return errs

async def open_game(p, phone=True, lang='sv'):
    b = await p.chromium.launch(**launch_kw())
    pg = await b.new_page(**(PHONE if phone else DESK))
    errs = watch_errors(pg)
    await pg.goto(URL)
    await pg.wait_for_timeout(500)
    await pg.evaluate(BOTS)
    await pg.evaluate(f"()=>{{const K=window.__klamp;K.SET.lang='{lang}';K.SET.tutDone=true;}}")
    return b, pg, errs
