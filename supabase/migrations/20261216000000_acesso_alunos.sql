-- Meu Idioma: acesso por e-mail liberado pelo professor + PIN do aluno.
-- O acesso direto às tabelas fica bloqueado (RLS sem políticas). O site só usa as funções abaixo.
create extension if not exists pgcrypto with schema extensions;

create table public.alunos(
  email text primary key check (email = lower(trim(email)) and position('@' in email) > 1),
  nome text,
  langs text[] not null default '{en}' check (langs <@ array['en','fr','de']::text[]),
  expira date,                       -- último dia de acesso (null = sem prazo)
  admin boolean not null default false,
  nota text,
  pin_hash text,                     -- criado pelo aluno no primeiro acesso
  tentativas int not null default 0,
  bloqueado_ate timestamptz,         -- 5 PINs errados = 15 minutos bloqueado
  criado timestamptz not null default now()
);
create table public.sessoes(
  token uuid primary key default gen_random_uuid(),
  email text not null references public.alunos(email) on delete cascade on update cascade,
  criado timestamptz not null default now(),
  expira timestamptz not null default now() + interval '60 days'
);
create index on public.sessoes(email);
create table public.dados(
  email text primary key references public.alunos(email) on delete cascade on update cascade,
  progresso jsonb not null default '{}'::jsonb,   -- cadastro + progresso do app
  atualizado timestamptz not null default now()
);
alter table public.alunos enable row level security;
alter table public.sessoes enable row level security;
alter table public.dados enable row level security;

create or replace function public._aluno_da_sessao(p_token uuid)
returns public.alunos language sql stable security definer set search_path = public as $$
  select a.* from public.sessoes s join public.alunos a on a.email = s.email
  where s.token = p_token and s.expira > now()
    and (a.admin or a.expira is null or a.expira >= current_date);
$$;

create or replace function public._resposta(a public.alunos, p_token uuid, p_primeiro boolean)
returns json language sql stable security definer set search_path = public as $$
  select json_build_object('token', p_token, 'email', a.email, 'nome', a.nome, 'langs', a.langs,
    'expira', a.expira, 'admin', a.admin, 'primeiro', p_primeiro,
    'progresso', coalesce((select d.progresso from public.dados d where d.email = a.email), '{}'::jsonb));
$$;

create or replace function public.entrar(p_email text, p_pin text)
returns json language plpgsql security definer set search_path = public, extensions as $$
declare a public.alunos; e text := lower(trim(p_email)); tok uuid; prim boolean := false;
begin
  select * into a from public.alunos where email = e;
  if not found then raise exception 'nao_autorizado'; end if;
  if not a.admin and a.expira is not null and a.expira < current_date then raise exception 'expirado'; end if;
  if a.bloqueado_ate is not null and a.bloqueado_ate > now() then raise exception 'bloqueado'; end if;
  if p_pin is null or p_pin !~ '^[0-9]{4,8}$' then raise exception 'pin_invalido'; end if;
  if a.pin_hash is null then
    update public.alunos set pin_hash = crypt(p_pin, gen_salt('bf')), tentativas = 0, bloqueado_ate = null where email = e;
    prim := true;
  elsif crypt(p_pin, a.pin_hash) <> a.pin_hash then
    update public.alunos set
      bloqueado_ate = case when tentativas + 1 >= 5 then now() + interval '15 minutes' else null end,
      tentativas = case when tentativas + 1 >= 5 then 0 else tentativas + 1 end
    where email = e;
    raise exception 'pin_errado';
  else
    update public.alunos set tentativas = 0, bloqueado_ate = null where email = e;
  end if;
  insert into public.sessoes(email) values (e) returning token into tok;
  select * into a from public.alunos where email = e;
  return public._resposta(a, tok, prim);
end $$;

create or replace function public.sessao(p_token uuid)
returns json language plpgsql security definer set search_path = public as $$
declare a public.alunos;
begin
  a := public._aluno_da_sessao(p_token);
  if a.email is null then raise exception 'sessao_invalida'; end if;
  return public._resposta(a, p_token, false);
end $$;

create or replace function public.salvar(p_token uuid, p_progresso jsonb)
returns void language plpgsql security definer set search_path = public as $$
declare a public.alunos;
begin
  a := public._aluno_da_sessao(p_token);
  if a.email is null then raise exception 'sessao_invalida'; end if;
  if pg_column_size(p_progresso) > 2000000 then raise exception 'grande_demais'; end if;
  insert into public.dados(email, progresso, atualizado) values (a.email, coalesce(p_progresso,'{}'::jsonb), now())
  on conflict (email) do update set progresso = excluded.progresso, atualizado = now();
end $$;

create or replace function public.sair(p_token uuid)
returns void language sql security definer set search_path = public as $$
  delete from public.sessoes where token = p_token;
$$;

create or replace function public._admin(p_token uuid)
returns public.alunos language plpgsql stable security definer set search_path = public as $$
declare a public.alunos;
begin
  a := public._aluno_da_sessao(p_token);
  if a.email is null or not a.admin then raise exception 'sem_permissao'; end if;
  return a;
end $$;

create or replace function public.admin_listar(p_token uuid)
returns json language plpgsql security definer set search_path = public as $$
begin
  perform public._admin(p_token);
  return coalesce((select json_agg(json_build_object('email', a.email, 'nome', a.nome, 'langs', a.langs, 'expira', a.expira,
      'admin', a.admin, 'nota', a.nota, 'tem_pin', a.pin_hash is not null, 'criado', a.criado,
      'ultimo', (select d.atualizado from public.dados d where d.email = a.email)) order by a.criado desc)
    from public.alunos a), '[]'::json);
end $$;

create or replace function public.admin_salvar(p_token uuid, p_email text, p_nome text, p_langs text[], p_expira date, p_admin boolean, p_nota text)
returns void language plpgsql security definer set search_path = public as $$
declare me public.alunos; e text := lower(trim(p_email));
begin
  me := public._admin(p_token);
  if e = me.email and not coalesce(p_admin, false) then raise exception 'nao_pode_tirar_proprio_admin'; end if;
  insert into public.alunos(email, nome, langs, expira, admin, nota)
  values (e, nullif(trim(p_nome),''), coalesce(p_langs, '{en}'), p_expira, coalesce(p_admin,false), nullif(trim(p_nota),''))
  on conflict (email) do update set nome = excluded.nome, langs = excluded.langs, expira = excluded.expira,
    admin = excluded.admin, nota = excluded.nota;
end $$;

create or replace function public.admin_remover(p_token uuid, p_email text)
returns void language plpgsql security definer set search_path = public as $$
declare me public.alunos;
begin
  me := public._admin(p_token);
  if lower(trim(p_email)) = me.email then raise exception 'nao_pode_remover_a_si_mesmo'; end if;
  delete from public.alunos where email = lower(trim(p_email));
end $$;

create or replace function public.admin_zerar_pin(p_token uuid, p_email text)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform public._admin(p_token);
  update public.alunos set pin_hash = null, tentativas = 0, bloqueado_ate = null where email = lower(trim(p_email));
  delete from public.sessoes where email = lower(trim(p_email));
end $$;

revoke all on function public._aluno_da_sessao(uuid), public._resposta(public.alunos, uuid, boolean), public._admin(uuid) from public, anon, authenticated;
revoke all on function public.entrar(text,text), public.sessao(uuid), public.salvar(uuid,jsonb), public.sair(uuid),
  public.admin_listar(uuid), public.admin_salvar(uuid,text,text,text[],date,boolean,text), public.admin_remover(uuid,text), public.admin_zerar_pin(uuid,text) from public;
grant execute on function public.entrar(text,text), public.sessao(uuid), public.salvar(uuid,jsonb), public.sair(uuid),
  public.admin_listar(uuid), public.admin_salvar(uuid,text,text,text[],date,boolean,text), public.admin_remover(uuid,text), public.admin_zerar_pin(uuid,text) to anon, authenticated;

-- Professor (administrador) inicial
insert into public.alunos(email, nome, langs, admin, nota)
values ('manolo.kruger@gmail.com', 'Professor', '{en,fr,de}', true, 'Administrador do curso')
on conflict (email) do update set admin = true, langs = '{en,fr,de}';
