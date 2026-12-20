-- 0068 합스 시티 (사파리존 남쪽 출구 너머 도시): 트레이너 · 관장 배틀, 보상 (한 번), 선물 주는 사람, 롤콜 (밤 11:30~11:50), 도시괴담 수집
--   모두 새 표 · 새 함수만 (기존 배틀 함수는 그대로 불러 씀). 되돌리기 = 아래 표 5개 + 함수 7개 drop.
--   괴담 정답 · 모스 부호는 저장소에 두지 않음 → settings 의 city_lore_answer · city_lore_morse (운영자가 넣음. 없으면 정답 없음 · 창문은 그냥 켜져 있음)

-- ── 1. 표 ──────────────────────────────────────────────────────────────────────────────────────
create table if not exists public.city_npcs (
  id     text primary key,
  kind   text not null check (kind in ('trainer', 'leader', 'gift')),
  team   int[] not null default '{}',          -- 도감 번호 (배틀 상대 · 순서대로). gift 는 빈 배열
  reward text references public.items (key),
  qty    int not null default 1 check (qty > 0)
);
create table if not exists public.city_battles (
  battle_id bigint primary key references public.battles (id) on delete cascade,
  user_id   uuid not null references public.profiles (user_id) on delete cascade,
  npc       text not null references public.city_npcs (id)
);
create index if not exists city_battles_user_npc on public.city_battles (user_id, npc, battle_id desc);
create table if not exists public.city_wins (              -- 이겨서 (또는 받아서) 보상을 받은 기록 — 계정당 한 번
  user_id   uuid not null references public.profiles (user_id) on delete cascade,
  npc       text not null references public.city_npcs (id),
  battle_id bigint,
  at        timestamptz not null default now(),
  primary key (user_id, npc)
);
create table if not exists public.city_rollcall (          -- 롤콜 출석 (하루 한 번)
  user_id uuid not null references public.profiles (user_id) on delete cascade,
  day     date not null,
  at      timestamptz not null default now(),
  primary key (user_id, day)
);
create table if not exists public.city_lore (              -- 괴담 수집가에게 한 말 (운영자 페이지에서 봄)
  id      bigint generated always as identity primary key,
  user_id uuid not null references public.profiles (user_id) on delete cascade,
  body    text not null,
  ok      boolean not null default false,
  at      timestamptz not null default now()
);
create index if not exists city_lore_user_at on public.city_lore (user_id, at desc);
alter table public.city_npcs enable row level security;       -- 정책 없음 = 함수로만
alter table public.city_battles enable row level security;
alter table public.city_wins enable row level security;
alter table public.city_rollcall enable row level security;
alter table public.city_lore enable row level security;

-- ── 2. 사람 (상대 팀 · 보상) ───────────────────────────────────────────────────────────────────
insert into public.city_npcs (id, kind, team, reward, qty) values
  ('gym1', 'leader', '{131,9,350,130}',     'sp04', 1),   -- 물: 근원의파동
  ('gym2', 'leader', '{62,448,500,392}',    'tm03', 1),   -- 격투: 인파이트
  ('gym3', 'leader', '{429,94,609,477}',    'tm15', 1),   -- 고스트: 섀도본
  ('gym4', 'leader', '{59,6,467,637}',      'sp01', 1),   -- 불꽃: 성스러운불꽃
  ('gym5', 'leader', '{103,254,465,497}',   'sp05', 1),   -- 풀: 시드플레어
  ('gym6', 'leader', '{181,405,462,466}',   'sp06', 1),   -- 전기: 볼트태클
  ('gym7', 'leader', '{36,468,282,184}',    'sp13', 1),   -- 페어리: 플뢰르캐논
  ('gym8', 'leader', '{612,445,373,149,635}', 'sp11', 1), -- 드래곤: 공간절단
  ('gym1t', 'trainer', '{365,160}', 'bandage', 2),
  ('gym2t', 'trainer', '{257,475}', 'bandage', 2),
  ('gym3t', 'trainer', '{426,711}', 'bandage', 2),
  ('gym4t', 'trainer', '{157,727}', 'ointment', 1),
  ('gym5t', 'trainer', '{470,673}', 'ointment', 1),
  ('gym6t', 'trainer', '{135,523}', 'ointment', 1),
  ('gym7t', 'trainer', '{210,184}', 'energy', 1),
  ('gym8t', 'trainer', '{706,715}', 'firstaid', 1),
  ('gym1u', 'trainer', '{260,395}', 'bandage', 2),      -- 체육관마다 두 번째 트레이너
  ('gym2u', 'trainer', '{448,652}', 'bandage', 2),
  ('gym3u', 'trainer', '{724,781}', 'bandage', 2),
  ('gym4u', 'trainer', '{655,257}', 'bandage', 2),
  ('gym5u', 'trainer', '{652,724}', 'bandage', 2),
  ('gym6u', 'trainer', '{604,738}', 'bandage', 2),
  ('gym7u', 'trainer', '{303,547}', 'bandage', 2),
  ('gym8u', 'trainer', '{230,784}', 'bandage', 2),
  ('gym1v', 'trainer', '{121,171}', 'ointment', 1),      -- 세 번째 트레이너 (관장 앞)
  ('gym2v', 'trainer', '{68,297}', 'ointment', 1),
  ('gym3v', 'trainer', '{94,426}', 'ointment', 1),
  ('gym4v', 'trainer', '{38,78}', 'ointment', 1),
  ('gym5v', 'trainer', '{3,547}', 'ointment', 1),
  ('gym6v', 'trainer', '{26,181}', 'ointment', 1),
  ('gym7v', 'trainer', '{685,683}', 'ointment', 1),
  ('gym8v', 'trainer', '{149,334}', 'ointment', 1),
  ('trainer1', 'trainer', '{395,9,230}',   'ointment', 1),
  ('trainer2', 'trainer', '{143,628,508}', 'bandage', 3),
  ('trainer3', 'trainer', '{681,781,429}', 'energy', 1),
  ('trainer4', 'trainer', '{474,242,289}', 'firstaid', 1),
  ('trainer5', 'trainer', '{448,392,500}', 'ointment', 2),
  ('trainer6', 'trainer', '{604,738,405}', 'iv', 1),
  ('trainer7', 'trainer', '{445,706,230}', 'mint', 1),
  ('giver1', 'gift', '{}', 'bandage', 2),
  ('giver2', 'gift', '{}', 'energy', 1),
  ('giver3', 'gift', '{}', 'ointment', 1),
  ('letter', 'gift', '{}', 'firstaid', 1)                  -- 졸업생의 편지에 들어 있던 선물
on conflict (id) do update set kind = excluded.kind, team = excluded.team, reward = excluded.reward, qty = excluded.qty;

-- ── 3. 배틀 시작: 연습 배틀 (cpu) 과 같은 판 · 상대 팀만 정해져 있음 · 양쪽 Lv.50 공정 규칙 ──────────────
create or replace function public.city_battle_start(p_npc text, p_mons bigint[])
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; mine int[]; foe int[]; b public.battles;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('trainer', 'leader');
  if not found then raise exception 'BAD_NPC'; end if;
  perform public._assert_open();
  perform public._bt_no_pvp(uid);
  mine := public._bt_team(uid, p_mons, 6);
  if coalesce(cardinality(mine), 0) < 1 then raise exception 'BAD_TEAM'; end if;
  foe := array(select (select s.id from public.species s where s.dex = u.d and s.form_of is null order by s.id limit 1)
                 from unnest(n.team) with ordinality u(d, o) order by u.o);
  if coalesce(cardinality(foe), 0) < 1 or array_position(foe, null) is not null then raise exception 'BAD_NPC'; end if;
  perform public._bt_close_mine(uid);
  b := public._bt_new(uid, 'cpu', null, mine, foe, 'single', true, 50, p_mons, null);
  insert into public.city_battles (battle_id, user_id, npc) values (b.id, uid, p_npc);
  return public._bt_json(b, uid);
end $$;

-- ── 4. 배틀이 끝난 뒤: 이겼는지 + 처음 이겼으면 보상 (계정당 한 번) ───────────────────────────────
create or replace function public.city_battle_claim(p_npc text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; b public.battles; c int := 0;
begin
  if uid is null then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('trainer', 'leader');
  if not found then raise exception 'BAD_NPC'; end if;
  select bt.* into b from public.city_battles cb join public.battles bt on bt.id = cb.battle_id
   where cb.user_id = uid and cb.npc = p_npc order by cb.battle_id desc limit 1;
  if not found then return jsonb_build_object('fought', false, 'won', false); end if;
  if b.status <> 'over' or b.p1 <> uid or b.winner is distinct from 0 then
    return jsonb_build_object('fought', true, 'won', false, 'over', b.status = 'over');
  end if;
  insert into public.city_wins (user_id, npc, battle_id) values (uid, p_npc, b.id) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then perform public._give_item(uid, n.reward, n.qty, 'city:' || p_npc); end if;
  return jsonb_build_object('fought', true, 'won', true, 'first', c = 1, 'item', n.reward, 'qty', n.qty,
    'item_name', (select name from public.items where key = n.reward),
    'move', (select m.name from public.items i join public.moves m on m.id = i.move_id where i.key = n.reward));
end $$;

-- ── 5. 선물 주는 사람 · 졸업생의 편지 (계정당 한 번) ─────────────────────────────────────────────
create or replace function public.city_gift(p_npc text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind = 'gift';
  if not found then raise exception 'BAD_NPC'; end if;
  insert into public.city_wins (user_id, npc) values (uid, p_npc) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then perform public._give_item(uid, n.reward, n.qty, 'city:' || p_npc); end if;
  return jsonb_build_object('first', c = 1, 'item', n.reward, 'qty', n.qty, 'item_name', (select name from public.items where key = n.reward));
end $$;

-- ── 6. 도시 상태: 이긴 사람 · 오늘 롤콜 · 괴담 정답 여부 · 한국 시각 · 모스 부호 (설정값) ─────────────
create or replace function public.city_state()
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t timestamp := now() at time zone 'Asia/Seoul';
begin
  if uid is null then raise exception 'NOT_AUTHENTICATED'; end if;
  return jsonb_build_object(
    'wins', coalesce((select jsonb_agg(npc) from public.city_wins where user_id = uid), '[]'::jsonb),
    'rollcall_done', exists (select 1 from public.city_rollcall where user_id = uid and day = t::date),
    'rollcall_open', t::time >= time '23:30' and t::time < time '23:51',
    'lore_ok', exists (select 1 from public.city_lore where user_id = uid and ok),
    'morse', public._setting('city_lore_morse'),
    'kst', to_char(t, 'HH24:MI'), 'dow', extract(dow from t)::int);
end $$;

-- ── 7. 롤콜: 밤 11:30~11:50 (한국 시각) 에 사감 선생님께 출석 · 하루 한 번 고급상처약 ────────────────
create or replace function public.city_rollcall()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t timestamp := now() at time zone 'Asia/Seoul'; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  if t::time < time '23:30' or t::time >= time '23:51' then return jsonb_build_object('ok', false, 'why', 'time', 'kst', to_char(t, 'HH24:MI')); end if;
  insert into public.city_rollcall (user_id, day) values (uid, t::date) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 0 then return jsonb_build_object('ok', false, 'why', 'done'); end if;
  perform public._give_item(uid, 'ointment', 1, 'city:rollcall');
  return jsonb_build_object('ok', true, 'item_name', (select name from public.items where key = 'ointment'), 'qty', 1);
end $$;

-- ── 8. 괴담 수집가: 한 말을 저장 (운영자가 봄) · 정답 (설정값) 과 같으면 ok ─────────────────────────
create or replace function public.city_lore_tell(p_text text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t text := btrim(coalesce(p_text, '')); ans text; good boolean;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  if t = '' or char_length(t) > 60 then raise exception 'BAD_TEXT'; end if;
  if (select count(*) from public.city_lore where user_id = uid and at > now() - interval '1 day') >= 30 then raise exception 'TOO_MANY'; end if;
  ans := upper(regexp_replace(coalesce(public._setting('city_lore_answer') #>> '{}', ''), '\s', '', 'g'));
  good := ans <> '' and upper(regexp_replace(t, '\s', '', 'g')) = ans;
  insert into public.city_lore (user_id, body, ok) values (uid, t, good);
  return jsonb_build_object('ok', good);
end $$;

-- ── 9. 운영자: 괴담 답변 목록 ─────────────────────────────────────────────────────────────────
create or replace function public.admin_city_lore(p_limit int default 200)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if not public.is_admin() then raise exception 'FORBIDDEN'; end if;
  return jsonb_build_object(
    'total', (select count(*) from public.city_lore), 'ok', (select count(distinct user_id) from public.city_lore where ok),
    'rows', coalesce((select jsonb_agg(x order by x.id desc) from (
      select l.id, l.at, l.body, l.ok, p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       order by l.id desc limit least(500, greatest(1, coalesce(p_limit, 200)))) x), '[]'::jsonb));
end $$;

-- ── 10. 권한: 새 함수는 로그인한 사람만 ──────────────────────────────────────────────────────────
revoke all on function public.city_battle_start(text, bigint[]), public.city_battle_claim(text), public.city_gift(text), public.city_state(),
  public.city_rollcall(), public.city_lore_tell(text), public.admin_city_lore(int) from public, anon, authenticated;
grant execute on function public.city_battle_start(text, bigint[]), public.city_battle_claim(text), public.city_gift(text), public.city_state(),
  public.city_rollcall(), public.city_lore_tell(text), public.admin_city_lore(int) to authenticated;
