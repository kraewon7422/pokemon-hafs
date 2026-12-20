-- 0078 (2026-12-21) 검토 보완: 두 번째 괴담 선물은 계정당 한 번만 운영자 목록에 올라감 (괴담 기록을 지운 뒤에도 다시 올라오지 않음)
--  · city_lore_shadow: 받은 표시를 city_wins 'eggprize' 로 남기고, 그 표시가 처음 생길 때만 city_lore 에 한 줄
--  · admin_city_lore: 선물 수 = 창문 괴담 (있으면 1) + 항구의 그림자 (있으면 1) — 같은 정답을 띄어쓰기만 달리 두 번 적어도 1
insert into public.city_npcs (id, kind, team, lv, reward, qty) values ('eggprize', 'gift', '{}', 1, null, 1) on conflict (id) do nothing;
insert into public.city_wins (user_id, npc)
select distinct l.user_id, 'eggprize' from public.city_lore l where l.ok and l.body like '[항구의 그림자]%' on conflict do nothing;

create or replace function public.city_lore_shadow()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); seen boolean; c int;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  seen := exists (select 1 from public.city_wins where user_id = uid and npc = 'eggshadow');
  if seen then
    insert into public.city_wins (user_id, npc) values (uid, 'eggprize') on conflict do nothing;
    get diagnostics c = row_count;
    if c = 1 then insert into public.city_lore (user_id, body, ok) values (uid, '[항구의 그림자] 밤에 지나가는 배 그림자를 직접 봄', true); end if;
  end if;
  return jsonb_build_object('ok', seen);
end $$;

create or replace function public.admin_city_lore(p_limit int default 200)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if not public.is_admin() then raise exception 'FORBIDDEN'; end if;
  return jsonb_build_object(
    'total', (select count(*) from public.city_lore), 'ok', (select count(distinct user_id) from public.city_lore where ok),
    'winners', coalesce((select jsonb_agg(w order by w.id desc) from (
      select max(l.id) as id, max(l.at) as at, string_agg(distinct l.body, ' / ') as body, true as ok,
             ((count(*) filter (where l.body not like '[항구의 그림자]%') > 0)::int + (count(*) filter (where l.body like '[항구의 그림자]%') > 0)::int) as prizes,
             p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       where l.ok group by p.user_id, p.student_id, public._display_name(p)) w), '[]'::jsonb),
    'rows', coalesce((select jsonb_agg(x order by x.id desc) from (
      select l.id, l.at, l.body, l.ok, p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       order by l.id desc limit least(500, greatest(1, coalesce(p_limit, 200)))) x), '[]'::jsonb));
end $$;

revoke all on function public.city_lore_shadow(), public.admin_city_lore(int) from public, anon, authenticated;
grant execute on function public.city_lore_shadow(), public.admin_city_lore(int) to authenticated;
