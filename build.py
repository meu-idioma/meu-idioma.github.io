#!/usr/bin/env python3
"""Gera docs/index.html (o site publicado) a partir de src/app.html (o app) + src/gate.html (entrada, conta e painel).

Uso: python3 build.py
"""
import pathlib, re, sys
R = pathlib.Path(__file__).parent
app = (R / 'src/app.html').read_text(encoding='utf-8')
gate = (R / 'src/gate.html').read_text(encoding='utf-8')

def rep(s, a, b):
    if s.count(a) != 1:
        sys.exit(f'build: esperava achar 1 vez: {a[:60]!r} (achou {s.count(a)})')
    return s.replace(a, b)

# 1) O app só começa depois que o aluno entra.
app = rep(app, "<script>\n(function(){\n'use strict';", "<script>\nwindow.__startApp=function(){(function(){\n'use strict';")
i = app.index("window.__startApp=function(){")
j = app.index("})();\n</script>", i)
app = app[:j] + "})();};\n</script>" + app[j + len("})();\n</script>"):]
# 2) "Zerar meu progresso" também zera na nuvem antes de recarregar.
app = rep(app, "try{LS.set('tab','hoje');location.reload();}",
          "try{LS.set('tab','hoje');(window.__syncNow?window.__syncNow():Promise.resolve()).then(function(){location.reload();},function(){location.reload();});}")
# 3) Título e descrição do site.
app = rep(app, "<title>Inglês Passo a Passo</title>", "<title>Meu Idioma</title>")
app = re.sub(r'<meta name="claude:search"[^>]*>', '<meta name="description" content="Meu Idioma: curso de inglês, francês e alemão para ouvir, entender e falar.">', app)
# 3b) Nome do curso no topo do app.
app = rep(app, "{en:'Inglês Passo a Passo',fr:'Francês Passo a Passo',de:'Alemão Passo a Passo'}", "{en:'Meu Idioma · Inglês',fr:'Meu Idioma · Francês',de:'Meu Idioma · Alemão'}")
# 4) Ícone, cor e manifesto para "Adicionar à tela inicial".
app = rep(app, "<title>Meu Idioma</title>", '<title>Meu Idioma</title>\n<link rel="icon" type="image/png" href="img/icon-192.png">\n<link rel="apple-touch-icon" href="img/icon-180.png">\n<link rel="manifest" href="manifest.webmanifest">\n<meta name="theme-color" content="#0F1B2D">\n<meta name="apple-mobile-web-app-title" content="Meu Idioma">')
# 5) Tela de entrada, conta e painel no fim da página.
i = app.rindex('</body>') if '</body>' in app else len(app)
app = app[:i] + gate + app[i:]
(R / 'docs/index.html').write_text(app, encoding='utf-8')
print('docs/index.html gerado:', len(app), 'bytes')
