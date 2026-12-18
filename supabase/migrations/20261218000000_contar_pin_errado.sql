-- Corrige o bloqueio por PIN errado.
-- Antes, entrar() atualizava "tentativas" e depois lançava erro; o erro desfazia
-- a atualização, então a contagem nunca subia e o bloqueio de 15 minutos não acontecia.
-- Agora o PIN errado devolve {"erro": "..."} sem lançar exceção, e a contagem fica gravada.
create or replace function public.entrar(p_email text, p_pin text)
returns json language plpgsql security definer
set search_path to 'public', 'extensions'
as $function$
declare a public.alunos; e text := lower(trim(p_email)); tok uuid; prim boolean := false; n int;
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
    n := a.tentativas + 1;
    if n >= 5 then
      update public.alunos set tentativas = 0, bloqueado_ate = now() + interval '15 minutes' where email = e;
      return json_build_object('erro', 'bloqueado');
    end if;
    update public.alunos set tentativas = n where email = e;
    return json_build_object('erro', 'pin_errado');
  else
    update public.alunos set tentativas = 0, bloqueado_ate = null where email = e;
  end if;
  insert into public.sessoes(email) values (e) returning token into tok;
  select * into a from public.alunos where email = e;
  return public._resposta(a, tok, prim);
end $function$;
