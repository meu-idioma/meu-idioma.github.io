"""Teste do módulo Inglês Missionário, do tradutor de conversa e do vídeo na entrada.
O Supabase e o serviço de tradução são simulados. Uso: python3 tests/test_missao_tradutor.py"""
import asyncio, json, pathlib, urllib.parse
from playwright.async_api import async_playwright
SITE = (pathlib.Path(__file__).parent.parent / 'docs/index.html').resolve().as_uri()
ALUNO = {'email': 'ana@x.com', 'nome': 'Ana', 'langs': ['en', 'fr'], 'expira': None, 'admin': False}
async def sb(r):
    fn = r.request.url.rsplit('/', 1)[1]
    body = {'token': 't', 'primeiro': False, 'progresso': {}, **ALUNO} if fn in ('entrar', 'sessao') else None
    await r.fulfill(status=200, content_type='application/json', body=json.dumps(body) if body is not None else '')
PEDIDOS = []
async def mm(r):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(r.request.url).query)
    PEDIDOS.append(q['langpair'][0])
    out = {'Good morning, brother!': 'Bom dia, irmão!', 'Que Deus te abençoe.': 'Que Dieu te bénisse.'}.get(q['q'][0], '?')
    await r.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'},
                    body=json.dumps({'responseData': {'translatedText': out}, 'responseStatus': 200}))
async def main():
    erros = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await (await b.new_context(viewport={'width': 390, 'height': 844})).new_page()
        pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.route('https://ysiywprgyixxuqhdxzjb.supabase.co/**', sb)
        await pg.route('https://api.mymemory.translated.net/**', mm)
        await pg.goto(SITE)
        assert await pg.locator('#mi-video video').count() == 1, 'vídeo na entrada'
        assert await pg.locator('#mi-video video').get_attribute('src') == 'video/tutorial.mp4'
        await pg.fill('#mi-email', ALUNO['email']); await pg.fill('#mi-pin', '1234')
        await pg.click('#mi-login button[type=submit]'); await pg.wait_for_timeout(700)
        await pg.click('[data-pick=en]'); await pg.wait_for_timeout(600)
        # primeira entrada: o vídeo "Como usar" abre sozinho
        assert await pg.locator('#mi-sheet:not([hidden]) video').count() == 1, 'vídeo depois do login'
        await pg.click('#mi-sheet [data-mi=fechar] >> nth=0'); await pg.wait_for_timeout(300)
        # atalhos no Hoje
        assert await pg.locator('main [data-act=howto]').count() == 1
        assert await pg.locator('main [data-act=pgo][data-v="dd:ddtrad"]').count() == 1
        await pg.click('main [data-act=howto]'); await pg.wait_for_timeout(300)
        assert await pg.locator('#mi-sheet:not([hidden]) video').count() == 1
        await pg.click('#mi-sheet [data-mi=fechar] >> nth=0'); await pg.wait_for_timeout(300)
        # módulo missionário no Curso
        await pg.click('[data-act=tab][data-v=diaadia]'); await pg.wait_for_timeout(300)
        assert await pg.locator('text=Inglês Missionário · 10 aulas').count() == 1, 'card do módulo'
        assert await pg.locator('[data-act=ddth][data-v=m5]').count() == 1
        await pg.click('[data-act=ddth][data-v=m5]'); await pg.wait_for_timeout(400)
        assert await pg.locator('text=Compartilhar o evangelho').count() >= 1
        # aba Missão separada do curso normal
        assert await pg.locator('#tabs [data-v=missao]').count() == 1, 'aba Missão'
        await pg.click('#tabs [data-v=missao]'); await pg.wait_for_timeout(400)
        t = await pg.inner_text('main')
        assert 'inglês missionário · 0 de 70 dias' in t.lower(), t[:400]
        assert 'missão 1 · eu sou missionário' in t.lower()
        assert await pg.locator('[data-act=jgo][data-v=m10]').count() == 1
        for d in range(3):
            await pg.click(f'[data-act=ddtask][data-v="0|{d}"]'); await pg.wait_for_timeout(150)
        assert 'dia 2 de 7' in (await pg.inner_text('main')).lower()
        # abrir uma tarefa e voltar: deve voltar para a Missão
        await pg.click('[data-act=ddmode] >> nth=0'); await pg.wait_for_timeout(400)
        await pg.click('[data-act=ddback] >> nth=0'); await pg.wait_for_timeout(400)
        assert 'inglês missionário · ' in (await pg.inner_text('main')).lower(), 'voltou para a Missão'
        # o Hoje continua no curso normal
        await pg.click('#tabs [data-v=hoje]'); await pg.wait_for_timeout(300)
        assert 'Nível Básico · ' in await pg.inner_text('main')
        # francês e alemão missionário
        for lg, nome, frase in (('fr', 'francês missionário', 'Je suis missionnaire'), ('de', 'alemão missionário', 'Ich bin Missionar')):
            await pg.evaluate(f"localStorage.setItem('ipp_lang',JSON.stringify('{lg}'))")
            ALUNO['langs'] = ['en', 'fr', 'de']
            await pg.reload(); await pg.wait_for_timeout(900)
            if await pg.locator('[data-pick]').count(): await pg.click(f'[data-pick={lg}]'); await pg.wait_for_timeout(600)
            await pg.click('#tabs [data-v=missao]'); await pg.wait_for_timeout(400)
            t = (await pg.inner_text('main')).lower()
            assert nome + ' · ' in t, (lg, t[:300])
            await pg.click('[data-act=ddth][data-v=m1]') if await pg.locator('[data-act=ddth][data-v=m1]').count() else None
        ALUNO['langs'] = ['en', 'fr']
        await pg.evaluate("localStorage.setItem('ipp_lang',JSON.stringify('en'))"); await pg.reload(); await pg.wait_for_timeout(900)
        if await pg.locator('[data-pick]').count(): await pg.click('[data-pick=en]'); await pg.wait_for_timeout(600)
        # textos missionários
        await pg.click('[data-act=tab][data-v=pratica]'); await pg.wait_for_timeout(200)
        await pg.click('[data-act=pgo][data-v="dd:ddtxts"]'); await pg.wait_for_timeout(300)
        assert await pg.locator('[data-act=txopen][data-v=m7]').count() == 1
        # tradutor
        await pg.click('[data-act=tab][data-v=pratica]'); await pg.wait_for_timeout(200)
        await pg.click('[data-act=pgo][data-v="dd:ddtrad"]'); await pg.wait_for_timeout(300)
        assert await pg.locator('[data-act=mic][data-v=xa]').count() == 1 and await pg.locator('[data-act=mic][data-v=xb]').count() == 1
        langs = await pg.eval_on_selector_all('[data-act=trxlang]', 'es=>es.map(e=>e.dataset.v)')
        assert langs == ['en', 'fr'], langs  # só os idiomas liberados
        await pg.evaluate("window.__t=[];speechSynthesis.speak=function(u){window.__t.push([u.text,u.lang]);setTimeout(()=>u.onend&&u.onend(),10)};0")
        # a outra pessoa fala em inglês (simula o resultado do microfone)
        await pg.evaluate("document.querySelector('[data-act=mic][data-v=xa]') && 0")
        await pg.fill('#trxin', 'Que Deus te abençoe.')
        await pg.click('[data-act=trxlang][data-v=fr]'); await pg.wait_for_timeout(200)
        await pg.fill('#trxin', 'Que Deus te abençoe.'); await pg.click('[data-act=trxtype]'); await pg.wait_for_timeout(4000)
        t = await pg.inner_text('main')
        print('PED',PEDIDOS);await pg.screenshot(path='/tmp/trad.png',full_page=True);print(await pg.evaluate('typeof self.Translator'))
        assert 'Que Dieu te bénisse.' in t
        assert PEDIDOS[-1] == 'pt-BR|fr', PEDIDOS
        print('fala:', await pg.evaluate('window.__t'))
        await pg.screenshot(path='/tmp/trad.png')
        await b.close()
    print('ERROS JS:', erros)
    assert not erros
    print('OK: módulo missionário, tradutor e vídeo')
asyncio.run(main())
