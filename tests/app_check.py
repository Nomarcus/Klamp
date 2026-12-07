"""Kontrollerar app-anpassningarna utan riktig iPhone:
- inga anrop till externa servrar (typsnittet ligger i filen)
- med en låtsas-Capacitor: vibration går till Haptics, sparning speglas till Preferences
  och återställs om webbvyns lagring rensats."""
import asyncio, json
from playwright.async_api import async_playwright
from common import URL, OUT, launch_kw, PHONE, BOTS

FAKE_CAP = """(()=>{const store=JSON.parse(sessionStorage.getItem('fakePrefs')||'{}');window.__hap=[];
 const save=()=>sessionStorage.setItem('fakePrefs',JSON.stringify(store));
 window.Capacitor={isNativePlatform:()=>true,isPluginAvailable:n=>n==='Haptics'||n==='Preferences',
  Plugins:{Haptics:{impact:o=>{window.__hap.push(o.style);return Promise.resolve()}},
   Preferences:{get:o=>Promise.resolve({value:store[o.key]??null}),set:o=>{store[o.key]=o.value;save();return Promise.resolve()}}}};})();"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**launch_kw())
        # 1) webbläsare: inga externa anrop, typsnittet laddat
        pg = await b.new_page(**PHONE); ext = []
        pg.on('request', lambda r: ext.append(r.url) if r.url.startswith('http') else None)
        await pg.goto(URL); await pg.wait_for_timeout(800)
        font = await pg.evaluate("async()=>{await document.fonts.load('16px \"Pixelify Sans\"');return document.fonts.check('16px \"Pixelify Sans\"')}")
        await pg.screenshot(path=str(OUT / 'app_title.png'))
        print('externa anrop:', ext or 'inga', '| typsnitt laddat:', font)
        await pg.close()
        # 2) låtsas-app
        ctx = await b.new_context(**PHONE); await ctx.add_init_script(FAKE_CAP)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(800); await pg.evaluate(BOTS)
        await pg.evaluate("()=>{const K=window.__klamp;K.SET.lang='sv';K.SET.tutDone=true;K.SAVE.gold=123;K.saveGame();K.press(0);K.press(1)}")
        await pg.wait_for_timeout(300)
        r = await pg.evaluate("()=>({hap:window.__hap,prefs:Object.keys(JSON.parse(sessionStorage.getItem('fakePrefs')||'{}')),vibRow:!document.querySelector('#rowVib').hidden})")
        print('haptik:', r['hap'], '| speglat till Preferences:', r['prefs'], '| vibrationsval synligt:', r['vibRow'])
        # rensa webbvyns lagring och ladda om: sparningen ska komma tillbaka
        await pg.evaluate("()=>localStorage.clear()")
        await pg.reload(); await pg.wait_for_timeout(2000)
        gold = await pg.evaluate("()=>window.__klamp.SAVE.gold")
        print('guld efter rensad lagring:', gold, '(ska vara 123)')
        print(errs or 'no errors')
        await b.close()

asyncio.run(main())
