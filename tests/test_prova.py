"""Teste da prova falada, do simulado e do certificado (roda sobre src/app.html, sem login).
Uso: python3 tests/test_prova.py"""
import asyncio, functools, http.server, threading, json, os, tempfile, shutil
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
s = open(os.path.join(RAIZ, 'src', 'app.html'), encoding='utf-8').read()
# só no teste: deixa ver as perguntas para responder certo ou errado de propósito
s = s.replace("var pv=null;", "var pv=null;window.__pvq=function(){return pv;};", 1)
open(os.path.join(TMP, 'index.html'), 'w', encoding='utf-8').write(s)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=TMP))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/index.html'
MOCK = """
window.__say=null;
speechSynthesis.speak=function(u){setTimeout(()=>u.onend&&u.onend(),5)};speechSynthesis.cancel=function(){};
class FakeSR{start(){const me=this;setTimeout(()=>{if(window.__say!=null){me.onresult&&me.onresult({results:[Object.assign([{transcript:window.__say,confidence:.9}],{isFinal:true})]});}me.onend&&me.onend();},30);}stop(){}}
window.SpeechRecognition=FakeSR;window.webkitSpeechRecognition=FakeSR;
"""
async def responder(pg, certo):
    for _ in range(100):
        ph = await pg.evaluate("(()=>{var p=__pvq();return p&&p.stage==='q'?p.phase:null})()")
        if ph == 'falar': break
        await pg.wait_for_timeout(50)
    q = await pg.evaluate("(()=>{var p=__pvq();var q=p.qs[p.i];return {show:q.show,say:q.say}})()")
    await pg.evaluate(f"window.__say={json.dumps(q['show'] if certo else 'banana potato')}")
    await pg.click('#view [data-act=mic][data-v=pv]')
    await pg.wait_for_timeout(150)
    return q
async def prova(pg, k, certo):
    await pg.evaluate(f"document.querySelector('[data-act=pvopen][data-v=\"{k}|prova\"]').click()")
    await pg.wait_for_timeout(200); await pg.click('#view [data-act=pvgo]')
    for _ in range(10):
        q = await responder(pg, certo)
        t = await pg.inner_text('#view')
        assert q['show'] not in t and q['say'] not in t, 'a prova não pode mostrar o texto'
        await pg.wait_for_timeout(1100)
    await pg.wait_for_timeout(300)
    return await pg.inner_text('#view')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(MOCK)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1200)
        await pg.click('[data-act=pvcert]'); await pg.wait_for_timeout(300)
        t = await prova(pg, '1A', False); assert 'recomeçou' in t
        await pg.click('#view [data-act=pvsair]'); await pg.wait_for_timeout(300)
        t = await prova(pg, 'u3', True); assert 'Aprovado' in t
        plano = await pg.evaluate("JSON.parse(localStorage.getItem('ipp_dd_plan_en'))")
        assert plano['u3'].get('d6txq') == 1, plano
        R = {k: {'tries': 1, 'best': 8, 'last': 8, 'ok': True} for k in ['1A', '1B', '2'] + ['u%d' % i for i in range(3, 11)]}
        await pg.evaluate(f"localStorage.setItem('ipp_provas_en',{json.dumps(json.dumps(R))})")
        await pg.reload(); await pg.wait_for_timeout(1000)
        await pg.evaluate("document.querySelector('[data-act=tab][data-v=hoje]').click()"); await pg.wait_for_timeout(300)
        await pg.click('[data-act=pvcert]'); await pg.wait_for_timeout(300)
        assert await pg.locator('#certdoc').count() == 1
        print('ERROS JS:', errs); assert not errs
        await b.close()
    shutil.rmtree(TMP, ignore_errors=True)
    print('OK: prova falada, simulado e certificado')
asyncio.run(main())
