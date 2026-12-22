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

## Provas faladas e certificado

- Cada aula tem 7 dias. No **Dia 6** entra o **Simulado da prova falada**. No **Dia 7**, a **Prova falada**.
- A prova tem 10 perguntas sorteadas da aula, **só por voz**: o professor fala (nada aparece escrito, nem a legenda)
  e o aluno tem **10 segundos** para responder segurando o microfone. Não há campo de texto.
  Tipos: *Diga* (português → idioma), *Responda* (pergunta no idioma) e *Repita*.
- Errou ou não respondeu: conta como erro, sem segunda chance. Nota **7 ou mais** passa e marca a tarefa.
  Abaixo de 7, os 7 dias da aula são zerados e a prova volta no Dia 7.
- As tarefas de simulado e prova não podem ser marcadas à mão.
- Notas ficam em `provas_<curso>` e o tempo de estudo em `tempo_<curso>` (conta enquanto o aluno toca no app ou ouve o áudio).
- Aprovado em todas as aulas do curso (11 no Nível Básico, 10 no Missionário), sai o **certificado de conclusão**
  (curso livre, sem valor oficial), com nome, média, tempo de estudo, data, código e espaço para assinatura de professor.
  Dá para imprimir/salvar em PDF ou baixar como imagem.
- Aulas que já estavam concluídas antes da prova existir continuam abertas, mas o certificado só sai com a prova feita.

## Modo travado e exercícios de memorizar

- **Modo livre** (padrão) deixa todas as aulas abertas. Com o modo livre **desligado**, cada aula
  (básico e missionário) só abre quando a anterior está concluída: 7 dias, com a prova falada aprovada.
  A regra fica em `jOpenK(k)` e vale para Hoje, Curso, Missão e a escolha de aula.
- No **Treino do dia** há três exercícios para decorar e falar:
  *Ordene a frase* (palavras embaralhadas da aula atual), *Frase que cresce* (frase que vai aumentando,
  dados em `CRESCE`) e *Frase que some* (as palavras somem e o aluno fala de memória).

## Traduções

- A tradução em português de cada frase vem de pares `[frase, tradução]` dos dados (`buildPTM`).
  Pares em que o segundo texto é só outra forma da mesma frase (respostas aceitas) são ignorados (`sameLang`).
  As falas do professor não geram tradução automática; as que faltavam estão escritas à mão no fim de `buildPTM`.
- `PX()` personaliza nome, idade e idade da filha. A idade troca o número e também o número por extenso
  (quarante-trois, dreiundvierzig, forty-three), para a frase e a tradução sempre baterem.
- Nos exercícios de verbo (to be, être/avoir, sein/haben) aparece a **📌 Cola do verbo** (`COLA`), que dá para esconder.

## Pronúncia em português (🗣️)

- Embaixo de cada frase no idioma aparece como falar, escrito do jeito do português
  (ex.: *Au revoir* → "ô rêvuar", *Thank you* → "théngk iu", *Guten Abend* → "gúten ábent").
- Ordem: pronúncia escrita à mão nas aulas 3–10 (`PHX`) → frase inteira (`PRON.s`) → palavra por palavra (`PRON.w`).
- `PRON` é gerado com o **espeak-ng** pelos scripts em `tools/pron/`:
  1. `python3 tools/pron/dump_strings.py` (extrai os textos do app para `strs.json`)
  2. `python3 tools/pron/classify.py` (separa por idioma com `wordfreq`)
  3. `ESPEAK_DIR=/caminho/do/espeak-ng python3 tools/pron/build.py` (gera `pron.json`)
  4. Cole o conteúdo de `pron.json` em `var PRON=` no `src/app.html` e rode `python3 build.py`.
- A legenda "Como ler a pronúncia" fica em Ajustes › Voz, junto do botão para ligar/desligar.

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
| `tests/test_prova.py` | Teste da prova falada (sem texto na tela, reprovação zera a semana, aprovação marca a tarefa) e do certificado. |
| `tests/test_trava_memo.py` | Teste do modo travado e dos exercícios de memorizar. |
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
python3 tests/test_prova.py
python3 tests/test_trava_memo.py
python3 tests/test_missao_tradutor.py  # os testes sobem um servidor HTTP local para a pasta docs/
```

Fluxo de mudanças: ramo → commit → push → Pull Request → merge na `main`.
O GitHub Pages publica a pasta `docs/` da `main`.

## Publicar (primeira vez)

No GitHub: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `docs`**.
