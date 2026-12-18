"""Teste dos cursos missionários (separados), do tradutor de conversa e do vídeo "Como usar".
O Supabase e o serviço de tradução são simulados. Uso: python3 tests/test_missao_tradutor.py"""
import asyncio, json, pathlib, urllib.parse
from playwright.async_api import async_playwright
# O site é servido por HTTP local (como no GitHub Pages), não por file://.
import functools, http.server, threading
_DOCS = str((pathlib.Path(__file__).parent.parent / 'docs').resolve())
_srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=_DOCS))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
SITE = f'http://127.0.0.1:{_srv.server_address[1]}/index.html'
ALUNO = {'email': 'ana@x.com', 'nome': 'Ana', 'langs': ['en', 'mi-en', 'mi-fr', 'mi-de'], 'expira': None, 'admin': False}
async def sb(r):
    fn = r.request.url.rsplit('/', 1)[1]
    body = {'token': 't', 'primeiro': False, 'progresso': {}, **ALUNO} if fn in ('entrar', 'sessao') else None
    await r.fulfill(status=200, content_type='application/json', body=json.dumps(body) if body is not None else '')
PEDIDOS = []
async def mm(r):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(r.request.url).query)
    PEDIDOS.append(q['langpair'][0])
    out = {'Que Deus te abençoe.': 'Que Dieu te bénisse.'}.get(q['q'][0], '?')
    await r.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'},
                    body=json.dumps({'responseData': {'translatedText': out}, 'responseStatus': 200}))
async def abrir_curso(pg, cid):
    """Menu → Tela inicial → curso (trocar de curso recarrega a página)."""
    await pg.click('#mi-acct'); await pg.click('#mi-sheet [data-mi=inicio]'); await pg.wait_for_timeout(300)
    await pg.click(f'[data-curso="{cid}"]'); await pg.wait_for_timeout(1500)
async def main():
    erros = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await (await b.new_context(viewport={'width': 390, 'height': 844})).new_page()
        pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.route('https://ysiywprgyixxuqhdxzjb.supabase.co/**', sb)
        await pg.route('https://api.mymemory.translated.net/**', mm)
        await pg.goto(SITE)
        # tela inicial com o vídeo de apresentação
        assert await pg.locator('#mi-pick video').get_attribute('src') == 'video/tutorial.mp4'
        await pg.click('[data-curso=en]')
        await pg.fill('#mi-email', ALUNO['email']); await pg.fill('#mi-pin', '1234')
        await pg.click('#mi-login button[type=submit]'); await pg.wait_for_timeout(800)
        # primeira entrada: o vídeo "Como usar" abre sozinho
        assert await pg.locator('#mi-sheet:not([hidden]) video').count() == 1, 'vídeo depois do login'
        await pg.click('#mi-sheet [data-mi=fechar] >> nth=0'); await pg.wait_for_timeout(300)
        # curso normal: Hoje com atalhos, sem aba nem cartão do missionário
        assert await pg.locator('main [data-act=howto]').count() == 1
        assert await pg.locator('main [data-act=pgo][data-v="dd:ddtrad"]').count() == 1
        assert await pg.locator('#tabs [data-v=missao]').count() == 0
        await pg.click('[data-act=tab][data-v=diaadia]'); await pg.wait_for_timeout(300)
        assert await pg.locator('text=Missionário · 10 aulas').count() == 0, 'missionário fora do curso normal'
        # curso Inglês Missionário: só Missão e Praticar
        await abrir_curso(pg, 'mi-en')
        tabs = await pg.eval_on_selector_all('#tabs [data-act=tab]', 'es=>es.map(e=>e.dataset.v)')
        assert tabs == ['missao', 'pratica'], tabs
        t = (await pg.inner_text('main')).lower()
        assert 'inglês missionário · 0 de 70 dias' in t, t[:400]
        assert 'missão 1 · eu sou missionário' in t
        assert await pg.locator('main [data-act=pgo][data-v="dd:ddtrad"]').count() == 1, 'atalho do tradutor na Missão'
        # o dia 1 tem: professor, modo carro, treino do dia e as tarefas da aula
        assert 'modo carro: 10 minutos' in (await pg.inner_text('main')).lower()
        assert 'tarefas feitas' in (await pg.inner_text('main')), 'bolinha do dia'
        n = await pg.locator('[data-act=ddtask][data-v^="0|"]').count()
        assert n == 5, n
        for k in await pg.eval_on_selector_all('[data-act=ddtask][data-v^="0|"]', 'es=>es.map(e=>e.dataset.v)'):
            await pg.click(f'[data-act=ddtask][data-v="{k}"]'); await pg.wait_for_timeout(150)
        assert 'dia 2 de 7' in (await pg.inner_text('main')).lower()
        # abrir uma tarefa e voltar: volta para a Missão
        await pg.click('[data-act=ddmode] >> nth=0'); await pg.wait_for_timeout(400)
        await pg.click('[data-act=ddback] >> nth=0'); await pg.wait_for_timeout(400)
        assert 'inglês missionário · ' in (await pg.inner_text('main')).lower(), 'voltou para a Missão'
        # Praticar do missionário: só as ferramentas da missão
        await pg.click('[data-act=tab][data-v=pratica]'); await pg.wait_for_timeout(200)
        cards = await pg.eval_on_selector_all('main [data-act=pgo]', 'es=>es.map(e=>e.dataset.v)')
        assert 'dd:ddtrad' in cards and 'tab:aula' not in cards, cards
        await pg.click('[data-act=pgo][data-v="dd:ddtxts"]'); await pg.wait_for_timeout(300)
        assert await pg.locator('[data-act=txopen][data-v=m7]').count() == 1
        # francês e alemão missionário
        for cid, nome in (('mi-fr', 'francês missionário'), ('mi-de', 'alemão missionário')):
            await abrir_curso(pg, cid)
            t = (await pg.inner_text('main')).lower()
            assert nome + ' · ' in t, (cid, t[:300])
        # tradutor (no curso de alemão missionário; idiomas: os dos cursos liberados)
        await pg.click('[data-act=tab][data-v=pratica]'); await pg.wait_for_timeout(200)
        await pg.click('[data-act=pgo][data-v="dd:ddtrad"]'); await pg.wait_for_timeout(300)
        assert await pg.locator('[data-act=mic][data-v=xa]').count() == 1 and await pg.locator('[data-act=mic][data-v=xb]').count() == 1
        langs = await pg.eval_on_selector_all('[data-act=trxlang]', 'es=>es.map(e=>e.dataset.v)')
        assert sorted(langs) == ['de', 'en', 'fr'], langs
        await pg.evaluate("window.__t=[];speechSynthesis.speak=function(u){window.__t.push([u.text,u.lang]);setTimeout(()=>u.onend&&u.onend(),10)};0")
        await pg.click('[data-act=trxlang][data-v=fr]'); await pg.wait_for_timeout(200)
        await pg.fill('#trxin', 'Que Deus te abençoe.'); await pg.click('[data-act=trxtype]'); await pg.wait_for_timeout(4000)
        assert 'Que Dieu te bénisse.' in await pg.inner_text('main')
        assert PEDIDOS[-1] == 'pt-BR|fr', PEDIDOS
        print('fala:', await pg.evaluate('window.__t'))
        # menu: sair da conta volta para a tela inicial
        await pg.click('#mi-acct'); await pg.click('#mi-sheet [data-mi=sair]'); await pg.wait_for_timeout(1200)
        assert await pg.is_visible('#mi-pick') and await pg.locator('[data-curso]').count() == 6
        await b.close()
    print('ERROS JS:', erros)
    assert not erros
    print('OK: cursos missionários, tradutor e vídeo')
asyncio.run(main())
