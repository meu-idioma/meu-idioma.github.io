"""Passo 1: extrai todos os textos do app (src/app.html) para strs.json.
Uso: python3 tools/pron/dump_strings.py  (precisa do Playwright)"""
import asyncio, functools, http.server, threading, json, os, tempfile
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp()
s = open(os.path.join(RAIZ, 'src', 'app.html'), encoding='utf-8').read()
HOOK = """window.__strs=function(){var seen={},o=[];function walk(x,d){if(d>9||x==null)return;if(typeof x==='string'){var t=x.replace(/<[^>]+>/g,' ').trim();if(t.length>1&&t.length<220&&/[A-Za-zÀ-ÿ]/.test(t)&&!seen[t]){seen[t]=1;o.push(t);}return;}if(Array.isArray(x)){x.forEach(function(y){walk(y,d+1)});return;}if(typeof x==='object'){for(var k in x)walk(x[k],d+1);}}function g(n){try{return eval(n)}catch(e){return undefined}}['Q','EN','FRD','DED','DD','TEXTS','DIALOGS','PH','TRAIL','CRESCE','LIG','DIA','VERS','JM','CU','MI','PT_PROF','COLA','CAR_SONGS_L'].forEach(function(n){walk(g(n),0)});return o;};"""
s = s.replace("var pv=null;", "var pv=null;" + HOOK, 1)
open(os.path.join(TMP, 'index.html'), 'w', encoding='utf-8').write(s)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=TMP))
threading.Thread(target=srv.serve_forever, daemon=True).start()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html'); await pg.wait_for_timeout(800)
        out = {}
        for lg in ['en', 'fr', 'de']:
            await pg.click(f'[data-act=lang][data-v={lg}]'); await pg.wait_for_timeout(300)
            out[lg] = await pg.evaluate("__strs()")
        json.dump(out, open('strs.json', 'w'), ensure_ascii=False)
        await b.close()
asyncio.run(main())
print('strs.json pronto')
