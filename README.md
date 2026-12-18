# Meu Idioma

Curso de inglês, francês e alemão para **ouvir, entender e falar**. O site fica no GitHub Pages
(pasta `docs/`) e os acessos, cadastros e progresso ficam no Supabase (projeto `meu-idioma`).

## Como funciona o acesso

1. O site abre na **tela inicial**: apresentação da plataforma e a lista de **cursos**:
   Inglês, Francês, Alemão (curso normal, códigos `en`, `fr`, `de`) e Inglês, Francês e Alemão
   **Missionário** (cursos separados, códigos `mi-en`, `mi-fr`, `mi-de`).
2. O **professor** entra e abre **☰ Menu → Painel do professor**. Ele libera o **e-mail** do aluno,
   marca os **cursos** e a data **até quando** o aluno pode estudar (ou "sem prazo").
3. O aluno toca no curso, digita esse e-mail e **cria um PIN** de 4 a 8 números no primeiro acesso.
   Depois entra sempre com e-mail + PIN. Com 5 PINs errados, fica 15 minutos bloqueado.
4. Dentro do curso o idioma é fixo. No curso missionário aparecem só as abas **Missão** e **Praticar**.
   O botão **☰ Menu** tem: tela inicial (trocar de curso), vídeo "Como usar", Painel e **Sair da conta**.
5. Esqueceu o PIN? O professor clica em **Zerar PIN** e o aluno cria outro.
6. O cadastro (família, rotina…) e o progresso são salvos na nuvem a cada 20 segundos e ao sair,
   e voltam em qualquer aparelho onde o aluno entrar. O curso aberto fica salvo no aparelho (`mi_curso`).

Professor inicial: `manolo.kruger@gmail.com` (criado pela migration).

## Estrutura

| Caminho | O que é |
|---|---|
| `src/app.html` | O app de estudo (aulas, treino do dia, modo carro, cadastro). Funciona sozinho. |
| `src/gate.html` | Tela inicial com os cursos, entrada por e-mail + PIN, ☰ Menu e Painel do professor. Diz ao app qual curso está aberto em `window.__curso`. |
| `build.py` | Junta os dois e gera `docs/index.html`. |
| `docs/index.html` | **Gerado.** É o que o GitHub Pages publica. Não edite à mão. |
| `supabase/migrations/` | Tabelas e funções do banco. |
| `tests/test_site.py` | Teste do site no navegador (tela inicial, cursos, PIN, Painel), com o Supabase simulado. |
| `tests/test_missao_tradutor.py` | Teste dos cursos missionários, do dia (professor, modo carro, treino), do tradutor e do vídeo. |

## Banco (Supabase)

- Tabelas `alunos`, `sessoes`, `dados`, todas com RLS ligado **e sem políticas**: ninguém lê ou
  grava nelas diretamente pela API.
- O site só chama funções (`entrar`, `sessao`, `salvar`, `sair`, `admin_*`). Elas são
  `security definer` de propósito e validam o token da sessão por dentro; as `admin_*` exigem
  que a sessão seja de um professor. Os avisos do linter do Supabase sobre isso são esperados.
- O PIN é guardado com hash bcrypt (`pgcrypto`).
- A chave usada no site é a **publishable** (pública por natureza). Nunca coloque a chave
  `service_role` no site.

## Desenvolvimento

```bash
python3 build.py            # gera docs/index.html
python3 tests/test_site.py  # precisa de: pip install playwright && playwright install chromium
python3 tests/test_missao_tradutor.py  # os testes sobem um servidor HTTP local para a pasta docs/
```

Fluxo de mudanças: ramo → commit → push → Pull Request → merge na `main`.
O GitHub Pages publica a pasta `docs/` da `main`.

## Publicar (primeira vez)

No GitHub: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `docs`**.
