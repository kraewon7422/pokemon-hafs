-- 0069 합스 시티 고침 (검토에서 나온 것) — 0068 위에 덧붙임. 새 표는 없음.
--   1. 기기 바꾸기 (admin_relink 가 profiles.user_id 를 바꿈) 가 도시 기록 때문에 막히지 않게: 외래키에 on update cascade
--   2. 이긴 뒤 보상을 못 받고 (앱이 꺼짐 · 신호 끊김) 다시 붙어서 지면 보상이 사라지던 것: "이긴 적이 있으면" 받게
--   3. 운영자 괴담 목록: 정답자를 따로 돌려줌 (오답이 많이 쌓여도 정답자가 목록에서 밀려나지 않게)
--   4. 선물 · 롤콜도 축제가 닫히면 멈춤 (배틀과 같게)

-- ── 1. 외래키 ────────────────────────────────────────────────────────────────────────────────
alter table public.city_battles  drop constraint city_battles_user_id_fkey,
  add constraint city_battles_user_id_fkey  foreign key (user_id) references public.profiles (user_id) on delete cascade on update cascade;
alter table public.city_wins     drop constraint city_wins_user_id_fkey,
  add constraint city_wins_user_id_fkey     foreign key (user_id) references public.profiles (user_id) on delete cascade on update cascade;
alter table public.city_rollcall drop constraint city_rollcall_user_id_fkey,
  add constraint city_rollcall_user_id_fkey foreign key (user_id) references public.profiles (user_id) on delete cascade on update cascade;
alter table public.city_lore     drop constraint city_lore_user_id_fkey,
  add constraint city_lore_user_id_fkey     foreign key (user_id) references public.profiles (user_id) on delete cascade on update cascade;

-- ── 2. 보상 받기: 이 사람과 붙어 이긴 배틀이 하나라도 있으면 (계정당 한 번은 그대로) ─────────────────
create or replace function public.city_battle_claim(p_npc text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; b public.battles; c int := 0;
begin
  if uid is null then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('trainer', 'leader');
  if not found then raise exception 'BAD_NPC'; end if;
  select bt.* into b from public.city_battles cb join public.battles bt on bt.id = cb.battle_id
   where cb.user_id = uid and cb.npc = p_npc and bt.status = 'over' and bt.p1 = uid and bt.winner = 0
   order by cb.battle_id desc limit 1;
  if not found then                                   -- 이긴 적 없음: 가장 최근 배틀의 상태만 알려 줌
    select bt.* into b from public.city_battles cb join public.battles bt on bt.id = cb.battle_id
     where cb.user_id = uid and cb.npc = p_npc order by cb.battle_id desc limit 1;
    if not found then return jsonb_build_object('fought', false, 'won', false); end if;
    return jsonb_build_object('fought', true, 'won', false, 'over', b.status = 'over');
  end if;
  insert into public.city_wins (user_id, npc, battle_id) values (uid, p_npc, b.id) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then perform public._give_item(uid, n.reward, n.qty, 'city:' || p_npc); end if;
  return jsonb_build_object('fought', true, 'won', true, 'first', c = 1, 'item', n.reward, 'qty', n.qty,
    'item_name', (select name from public.items where key = n.reward),
    'move', (select m.name from public.items i join public.moves m on m.id = i.move_id where i.key = n.reward));
end $$;

-- ── 3. 운영자 괴담 목록: winners (학생마다 처음 맞힌 한 줄, 최근 순) 를 따로 ─────────────────────────
create or replace function public.admin_city_lore(p_limit int default 200)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if not public.is_admin() then raise exception 'FORBIDDEN'; end if;
  return jsonb_build_object(
    'total', (select count(*) from public.city_lore), 'ok', (select count(distinct user_id) from public.city_lore where ok),
    'winners', coalesce((select jsonb_agg(w order by w.id desc) from (
      select distinct on (l.user_id) l.id, l.at, l.body, l.ok, p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       where l.ok order by l.user_id, l.id) w), '[]'::jsonb),
    'rows', coalesce((select jsonb_agg(x order by x.id desc) from (
      select l.id, l.at, l.body, l.ok, p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       order by l.id desc limit least(500, greatest(1, coalesce(p_limit, 200)))) x), '[]'::jsonb));
end $$;

-- ── 4. 선물 · 롤콜: 축제가 닫히면 멈춤 ─────────────────────────────────────────────────────────
create or replace function public.city_gift(p_npc text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  select * into n from public.city_npcs where id = p_npc and kind = 'gift';
  if not found then raise exception 'BAD_NPC'; end if;
  insert into public.city_wins (user_id, npc) values (uid, p_npc) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then perform public._give_item(uid, n.reward, n.qty, 'city:' || p_npc); end if;
  return jsonb_build_object('first', c = 1, 'item', n.reward, 'qty', n.qty, 'item_name', (select name from public.items where key = n.reward));
end $$;

create or replace function public.city_rollcall()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t timestamp := now() at time zone 'Asia/Seoul'; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  if t::time < time '23:30' or t::time >= time '23:51' then return jsonb_build_object('ok', false, 'why', 'time', 'kst', to_char(t, 'HH24:MI')); end if;
  insert into public.city_rollcall (user_id, day) values (uid, t::date) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 0 then return jsonb_build_object('ok', false, 'why', 'done'); end if;
  perform public._give_item(uid, 'ointment', 1, 'city:rollcall');
  return jsonb_build_object('ok', true, 'item_name', (select name from public.items where key = 'ointment'), 'qty', 1);
end $$;

-- ── 권한 (함수를 다시 만들었으니 다시) ─────────────────────────────────────────────────────────
revoke all on function public.city_battle_claim(text), public.city_gift(text), public.city_rollcall(), public.admin_city_lore(int) from public, anon, authenticated;
grant execute on function public.city_battle_claim(text), public.city_gift(text), public.city_rollcall(), public.admin_city_lore(int) to authenticated;
