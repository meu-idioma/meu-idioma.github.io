-- Cursos separados: além de en/fr/de (curso normal), o professor pode liberar
-- mi-en, mi-fr e mi-de (Inglês, Francês e Alemão Missionário).
alter table public.alunos drop constraint if exists alunos_langs_check;
alter table public.alunos add constraint alunos_langs_check
  check (langs <@ array['en','fr','de','mi-en','mi-fr','mi-de']::text[]);
-- Os professores já cadastrados recebem também os 3 cursos missionários.
update public.alunos
   set langs = (select array_agg(distinct x order by x) from unnest(langs || array['mi-en','mi-fr','mi-de']) x)
 where admin;
