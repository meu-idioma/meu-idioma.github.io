"""Teste do site com o Supabase simulado (o banco real foi testado direto em SQL).
Uso: python3 tests/test_site.py"""
import asyncio, json, uuid, datetime, pathlib
from playwright.async_api import async_playwright
# O site é servido por HTTP local (como no GitHub Pages), não por file://.
import functools, http.server, threading
_DOCS = str((pathlib.Path(__file__).parent.parent / 'docs').resolve())
_srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=_DOCS))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
SITE = f'http://127.0.0.1:{_srv.server_address[1]}/index.html'
today = datetime.date.today()
DB = {'alunos': {'prof@x.com': {'email': 'prof@x.com', 'nome': 'Professor', 'langs': ['en','fr','de'], 'expira': None, 'admin': True, 'nota': None, 'pin': None}}, 'sess': {}, 'dados': {}}
def err(m): return 400, {'message': m, 'code': 'P0001'}
def who(t):
    e = DB['sess'].get(t); a = DB['alunos'].get(e) if e else None
    if not a: return None
    if not a['admin'] and a['expira'] and datetime.date.fromisoformat(a['expira']) < today: return None
    return a
def resp(a, t, prim): return {'token': t, 'email': a['email'], 'nome': a['nome'], 'langs': a['langs'], 'expira': a['expira'], 'admin': a['admin'], 'primeiro': prim, 'progresso': DB['dados'].get(a['email'], {})}
def call(fn, p):
    if fn == 'entrar':
        e = p['p_email'].strip().lower(); a = DB['alunos'].get(e)
        if not a: return err('nao_autorizado')
        if not a['admin'] and a['expira'] and datetime.date.fromisoformat(a['expira']) < today: return err('expirado')
        prim = False
        if a['pin'] is None: a['pin'] = p['p_pin']; prim = True
        elif a['pin'] != p['p_pin']: return 200, {'erro': 'pin_errado'}  # como o banco devolve hoje
        t = str(uuid.uuid4()); DB['sess'][t] = e; return 200, resp(a, t, prim)
    if fn == 'sessao':
        a = who(p['p_token']); return (200, resp(a, p['p_token'], False)) if a else err('sessao_invalida')
    if fn == 'salvar':
        a = who(p['p_token']);
        if not a: return err('sessao_invalida')
        DB['dados'][a['email']] = p['p_progresso']; return 200, None
    if fn == 'sair': DB['sess'].pop(p['p_token'], None); return 200, None
    a = who(p['p_token'])
    if not a or not a['admin']: return err('sem_permissao')
    if fn == 'admin_listar': return 200, [{**{k: v for k, v in x.items() if k != 'pin'}, 'tem_pin': x['pin'] is not None} for x in DB['alunos'].values()]
    if fn == 'admin_salvar':
        e = p['p_email'].strip().lower(); DB['alunos'].setdefault(e, {'pin': None}); DB['alunos'][e].update({'email': e, 'nome': p['p_nome'], 'langs': p['p_langs'], 'expira': p['p_expira'], 'admin': p['p_admin'], 'nota': p['p_nota']}); return 200, None
    if fn == 'admin_zerar_pin': DB['alunos'][p['p_email']]['pin'] = None; return 200, None
    if fn == 'admin_remover': DB['alunos'].pop(p['p_email'], None); return 200, None
    return err('fn?')
async def route(r):
    fn = r.request.url.rsplit('/', 1)[1]; st, body = call(fn, json.loads(r.request.post_data or '{}'))
    await r.fulfill(status=st, content_type='application/json', body=json.dumps(body) if body is not None else '')
# O vídeo "Como usar" abre sozinho na primeira entrada; aqui marcamos como já visto.
PULA_VIDEO = "localStorage.setItem('mi_video_visto','1')"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx.add_init_script(PULA_VIDEO); pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('https://ysiywprgyixxuqhdxzjb.supabase.co/**', route)
        await pg.goto(SITE); await pg.wait_for_timeout(500)
        # tela inicial: apresentação e os 6 cursos
        assert await pg.is_visible('#mi-pick') and 'Escolha o seu curso' in await pg.inner_text('#mi-pick')
        assert await pg.locator('[data-curso]').count() == 6
        await pg.screenshot(path='/tmp/s_home.png', full_page=True)
        # escolhe Inglês → pede e-mail e PIN; e-mail não liberado
        await pg.click('[data-curso=en]'); await pg.wait_for_timeout(200)
        assert 'Inglês' in await pg.inner_text('#gate h2')
        await pg.fill('#mi-email', 'nada@x.com'); await pg.fill('#mi-pin', '1234'); await pg.click('#mi-login button[type=submit]'); await pg.wait_for_timeout(300)
        assert 'ainda não foi liberado' in await pg.inner_text('#gate'), 'msg não liberado'
        # professor entra (cria PIN) direto no Alemão... não liberado → volta à tela inicial com aviso
        await pg.click('#gate [data-mi=inicio]'); await pg.click('[data-curso=mi-de]'); await pg.wait_for_timeout(200)
        await pg.fill('#mi-email', 'PROF@x.com'); await pg.fill('#mi-pin', '2468'); await pg.click('#mi-login button[type=submit]'); await pg.wait_for_timeout(600)
        assert await pg.is_visible('#mi-pick') and 'não está liberado' in await pg.inner_text('#mi-pick'), 'curso não liberado'
        assert 'Conectado como' in await pg.inner_text('#mi-pick')
        # curso normal de alemão: idioma fixo, sem aba Missão
        await pg.click('[data-curso=de]'); await pg.wait_for_timeout(500)
        assert await pg.is_hidden('#mi-pick') and await pg.is_visible('#mi-acct')
        assert await pg.evaluate("JSON.parse(localStorage.getItem('ipp_lang'))") == 'de', 'idioma do curso'
        assert await pg.is_hidden('#lg-en') and await pg.is_visible('#lg-de'), 'idioma fixo'
        assert await pg.locator('#tabs [data-v=missao]').count() == 0 and await pg.locator('#tabs [data-v=hoje]').count() == 1
        # menu → painel: libera Francês Missionário para um aluno
        await pg.click('#mi-acct'); await pg.click('#mi-sheet [data-mi=painel]'); await pg.wait_for_timeout(300)
        await pg.click('[data-mi=novo]'); await pg.fill('#ma-email', 'Aluno@x.com'); await pg.fill('#ma-nome', 'Aluno Teste')
        await pg.uncheck('.ma-lang[value=en]'); await pg.check('.ma-lang[value="mi-fr"]'); await pg.click('[data-mi=dias][data-v="30"]')
        await pg.click('#mi-aform button[type=submit]'); await pg.wait_for_timeout(400)
        await pg.screenshot(path='/tmp/s_painel.png', full_page=True)
        assert DB['alunos']['aluno@x.com']['langs'] == ['mi-fr'], DB['alunos']['aluno@x.com']
        await pg.click('[data-mi=conta]'); await pg.click('#mi-sheet [data-mi=sair]'); await pg.wait_for_timeout(800)
        assert await pg.is_visible('#mi-pick') and 'Conectado' not in await pg.inner_text('#mi-pick'), 'sair volta à tela inicial'
        # aluno: só o Francês Missionário
        await pg.click('[data-curso="mi-fr"]'); await pg.wait_for_timeout(200)
        await pg.fill('#mi-email', 'aluno@x.com'); await pg.fill('#mi-pin', '1357'); await pg.click('#mi-login button[type=submit]'); await pg.wait_for_timeout(800)
        assert await pg.is_hidden('#mi-pick'), 'entra direto no curso'
        assert await pg.is_hidden('#lg-en') and await pg.is_visible('#lg-fr'), 'idiomas'
        tabs = await pg.eval_on_selector_all('#tabs [data-act=tab]', 'es=>es.map(e=>e.dataset.v)')
        assert tabs == ['missao', 'pratica'], tabs
        assert 'francês missionário' in (await pg.inner_text('main')).lower()
        await pg.screenshot(path='/tmp/s_aluno.png')
        await pg.click('[data-act=tab][data-v=pratica]'); await pg.click('[data-act=p2edit]') if await pg.locator('[data-act=p2edit]').count() else None
        if await pg.locator('[data-pf="me.name"]').count():
            await pg.fill('[data-pf="me.name"]', 'Joana'); await pg.click('[data-act=p2save]')
        else:
            await pg.evaluate("localStorage.setItem('ipp_perfil2',JSON.stringify({me:{name:'Joana'}}))")
        await pg.evaluate('window.__syncNow()'); await pg.wait_for_timeout(300)
        assert 'ipp_perfil2' in DB['dados']['aluno@x.com'], 'sync'
        # menu: tela inicial mostra os cursos com cadeado nos não liberados
        await pg.click('#mi-acct'); await pg.click('#mi-sheet [data-mi=inicio]'); await pg.wait_for_timeout(300)
        assert await pg.is_visible('#mi-pick') and await pg.locator('[data-curso=en][aria-disabled=true]').count() == 1
        await pg.click('[data-curso=en]', force=True); await pg.wait_for_timeout(200)
        assert 'não está liberado para aluno@x.com' in await pg.inner_text('#mi-pick')
        assert await pg.locator('#mi-pick [data-mi=outro][data-v=en]').count() == 1, 'botão entrar com outro e-mail'
        await pg.click('[data-curso="mi-fr"]'); await pg.wait_for_timeout(300)
        assert await pg.is_hidden('#mi-pick'), 'volta ao curso'
        await pg.click('#mi-acct'); await pg.click('#mi-sheet [data-mi=inicio]'); await pg.wait_for_timeout(300)
        await pg.click('[data-curso=de]', force=True); await pg.wait_for_timeout(200)
        await pg.click('#mi-pick [data-mi=outro]'); await pg.wait_for_load_state('load'); await pg.wait_for_selector('#gate:not([hidden]) #mi-email'); await pg.wait_for_timeout(400)
        assert await pg.is_visible('#gate') and 'Alemão' in await pg.inner_text('#gate h2'), 'login do curso escolhido'
        assert await pg.input_value('#mi-email') == '', 'e-mail anterior limpo'
        # outro aparelho: progresso volta e entra no curso
        ctx2 = await b.new_context(viewport={'width': 390, 'height': 844}); await ctx2.add_init_script(PULA_VIDEO); pg2 = await ctx2.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.route('https://ysiywprgyixxuqhdxzjb.supabase.co/**', route)
        await pg2.goto(SITE); await pg2.wait_for_timeout(300)
        await pg2.click('[data-curso="mi-fr"]')
        await pg2.fill('#mi-email', 'aluno@x.com'); await pg2.fill('#mi-pin', '0000'); await pg2.click('#mi-login button[type=submit]'); await pg2.wait_for_timeout(300)
        assert 'PIN errado' in await pg2.inner_text('#gate')
        await pg2.fill('#mi-email', 'aluno@x.com'); await pg2.fill('#mi-pin', '1357'); await pg2.click('#mi-login button[type=submit]'); await pg2.wait_for_timeout(800)
        assert await pg2.evaluate("localStorage.getItem('ipp_perfil2')") and 'Joana' in await pg2.evaluate("localStorage.getItem('ipp_perfil2')"), 'progresso no 2º aparelho'
        # recarregar a página: continua no curso salvo
        await pg2.reload(); await pg2.wait_for_load_state('load'); await pg2.wait_for_function("!document.getElementById('mi-acct').hidden", timeout=8000)
        assert await pg2.is_hidden('#mi-pick') and await pg2.is_hidden('#gate'), 'continua no curso'
        # acesso vencido
        DB['alunos']['aluno@x.com']['expira'] = (today - datetime.timedelta(days=1)).isoformat()
        await pg2.reload(); await pg2.wait_for_load_state('load'); await pg2.wait_for_selector('#mi-pick:not([hidden])', timeout=8000)
        assert await pg2.is_visible('#mi-pick'), 'vencido volta para a tela inicial'
        await pg2.click('[data-curso="mi-fr"]')
        await pg2.fill('#mi-email', 'aluno@x.com'); await pg2.fill('#mi-pin', '1357'); await pg2.click('#mi-login button[type=submit]'); await pg2.wait_for_timeout(300)
        assert 'acesso terminou' in await pg2.inner_text('#gate')
        print('ERROS JS:', errs); print('OK: todos os testes passaram' if not errs else 'FALHOU')
        await b.close()
asyncio.run(main())
