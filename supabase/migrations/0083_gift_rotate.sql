-- 0083: 이상한 소포 — 받을 때마다 바뀌는 코드 + "받을 수 있는 소포 N개" 에서 빼기
--  · gift_codes.rotate: 켜면 누가 받을 때마다 코드 끝 4자리 숫자가 새로 바뀜 (잠만보3876 → 잠만보4872). 친구에게 알려 줘도 이미 바뀐 코드.
--    prev_code · last_claim_at · last_claim_by = 운영자 화면에 "방금 누가 받아서 바뀜" 을 보여 주려고.
--  · gift_codes.counted: 끄면 학생 앱의 "★ 지금 받을 수 있는 소포가 N개" 숫자 · 소포 단추의 ★ 에서 빠짐 (부스 상품 소포 등).
--  · admin_set_gift_opts(id, rotate, counted, rotate_now): null = 그대로. rotate 를 켜거나 rotate_now 면 바로 새 코드.
alter table public.gift_codes
  add column if not exists rotate boolean not null default false,
  add column if not exists counted boolean not null default true,
  add column if not exists prev_code text,
  add column if not exists last_claim_at timestamptz,
  add column if not exists last_claim_by text;

-- 코드 끝의 숫자 4자리를 떼고 (없으면 그대로) 새 4자리를 붙임. 같은 코드 · 이미 있는 코드는 피함
create or replace function public._gift_rotate(p_id bigint, p_by text) returns text
language plpgsql security definer set search_path = '' as $$
declare g public.gift_codes; base text; nc text; i int := 0;
begin
  select * into g from public.gift_codes where id = p_id for update;
  if not found then return null; end if;
  base := left(regexp_replace(g.code, '[0-9]{4}$', ''), 36);
  if base = '' then base := left(g.code, 36); end if;
  loop
    nc := base || lpad((floor(random() * 10000))::int::text, 4, '0');
    i := i + 1;
    exit when nc <> g.code and nc is distinct from g.prev_code and not exists (select 1 from public.gift_codes where code = nc);
    if i > 50 then return g.code; end if;
  end loop;
  update public.gift_codes set code = nc, prev_code = g.code,
    last_claim_at = case when p_by is null then last_claim_at else now() end,
    last_claim_by = case when p_by is null then last_claim_by else p_by end
   where id = p_id;
  return nc;
end $$;
revoke all on function public._gift_rotate(bigint, text) from public, anon, authenticated;

create or replace function public.admin_set_gift_opts(p_id bigint, p_rotate boolean default null, p_counted boolean default null, p_rotate_now boolean default false) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g public.gift_codes; turned_on boolean;
begin
  perform public._assert_admin();
  select * into g from public.gift_codes where id = p_id for update;
  if not found then raise exception 'NOT_FOUND'; end if;
  turned_on := coalesce(p_rotate, false) and not g.rotate;
  update public.gift_codes set rotate = coalesce(p_rotate, rotate), counted = coalesce(p_counted, counted) where id = p_id;
  if turned_on or (coalesce(p_rotate_now, false) and coalesce(p_rotate, g.rotate)) then perform public._gift_rotate(p_id, null); end if;
  return (select jsonb_build_object('ok', true, 'code', code, 'rotate', rotate, 'counted', counted) from public.gift_codes where id = p_id);
end $$;
revoke all on function public.admin_set_gift_opts(bigint, boolean, boolean, boolean) from public, anon, authenticated;
grant execute on function public.admin_set_gift_opts(bigint, boolean, boolean, boolean) to authenticated;

-- 받을 수 있는 소포 수: counted 만
create or replace function public._gifts_open(uid uuid) returns integer
language sql stable security definer set search_path = '' as $$
  select count(*)::int from public.gift_codes g
   where g.active and g.counted and (g.starts_at is null or now() >= g.starts_at) and (g.ends_at is null or now() <= g.ends_at)
     and (g.max_claims is null or (select count(*) from public.gift_claims c where c.gift_id = g.id) < g.max_claims)
     and not exists (select 1 from public.gift_claims c where c.gift_id = g.id and c.user_id = uid)
$$;
revoke all on function public._gifts_open(uuid) from public, anon, authenticated;

-- gift_claim: 받은 기록 바로 뒤에서 코드 바꾸기 (나머지는 그대로)
do $$
declare d text; a text := 'insert into public.gift_claims (gift_id, user_id) values (g.id, uid);';
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = 'gift_claim';
  if position('_gift_rotate' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'gift_claim: anchor not found'; end if;
  execute replace(d, a, a || E'\n  if g.rotate then perform public._gift_rotate(g.id, p.student_id || '' '' || coalesce(p.name, '''')); end if;');
end $$;
