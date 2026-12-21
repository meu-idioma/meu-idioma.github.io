"""Teste do modo travado e dos exercícios de memorizar (ordenar, frase que cresce, frase que some) (roda sobre src/app.html, sem login).
Uso: python3 tests/test_prova.py"""
import asyncio, functools, http.server, threading, json, os, tempfile, shutil
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
s = open(os.path.join(RAIZ, 'src', 'app.html'), encoding='utf-8').read()
# só no teste: deixa ver as perguntas para responder certo ou errado de propósito
s = s.replace("var pv=null;", "var pv=null;window.__dd=function(){return dd;};", 1)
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
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(MOCK)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1000)
        await pg.evaluate("localStorage.setItem('ipp_livre2','false')"); await pg.reload(); await pg.wait_for_timeout(1000)
        # modo travado: aulas seguintes não abrem
        await pg.evaluate("document.querySelector('[data-act=tab][data-v=diaadia]').click()"); await pg.wait_for_timeout(300)
        for sel in ['[data-act=ddgoaula][data-v="2"]', '[data-act=ddth][data-v=u4]', '[data-act=ddth][data-v=m3]']:
            await pg.evaluate(f"document.querySelector('{sel}').click()"); await pg.wait_for_timeout(300)
            assert 'Termine' in await pg.inner_text('#toast'), sel
            assert not await pg.evaluate("__dd().th"), sel
        # treino do dia: exercícios de memorizar
        await pg.evaluate("document.querySelector('[data-act=tab][data-v=hoje]').click()"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('[data-v*=drill]').click()"); await pg.wait_for_timeout(500)
        o = await pg.evaluate("(()=>{var o=__dd().dr.mm.ord;return o.bank.map(x=>x.i)})()")
        for j in sorted(range(len(o)), key=lambda j: o[j]):
            await pg.evaluate(f"document.querySelector('[data-act=ddmopick][data-v=\"{j}\"]').click()"); await pg.wait_for_timeout(50)
        assert 'Certo!' in await pg.inner_text('#view')
        for _ in range(5):
            if await pg.locator('[data-act=ddmcnext]').count(): await pg.click('[data-act=ddmcnext]'); await pg.wait_for_timeout(60)
        await pg.click('[data-act=ddmchide]')
        last = await pg.evaluate("(()=>{var c=__dd().dr.mm.cr;return c.L[c.L.length-1][0]})()")
        await pg.evaluate(f"window.__say={json.dumps(last)}"); await pg.click('#view [data-act=mic][data-v=mm]'); await pg.wait_for_timeout(300)
        for _ in range(12):
            if await pg.locator('[data-act=ddmshide]').count(): await pg.click('[data-act=ddmshide]'); await pg.wait_for_timeout(50)
        sp = await pg.evaluate("__dd().dr.mm.sm.p[0]"); await pg.evaluate(f"window.__say={json.dumps(sp)}")
        await pg.click('#view [data-act=mic][data-v=ms]'); await pg.wait_for_timeout(300)
        m = await pg.evaluate("JSON.parse(localStorage.getItem('ipp_drill_en'))")
        assert m['1'].get('c') and m['1'].get('s'), m
        print('ERROS JS:', errs); assert not errs
        await b.close()
    shutil.rmtree(TMP, ignore_errors=True)
    print('OK: modo travado e exercícios de memorizar')
asyncio.run(main())
