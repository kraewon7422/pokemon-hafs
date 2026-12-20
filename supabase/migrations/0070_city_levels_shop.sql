-- 0070 합스 시티: 체육관이 갈수록 강해짐 (상대 레벨 · 포켓몬 수) + 항구 시장 상점 (합스 코인)
--   · city_npcs.lv = 상대 포켓몬 레벨. 내 포켓몬은 그대로 Lv.50 공정 규칙, 상대만 그 레벨.
--     체육관 1~8 (항구 → 시가지 → 학교 앞 거리 왼쪽→오른쪽 · 위→아래): Lv.44 → 60, 포켓몬 4 → 6마리. 마지막 두 곳이 고비.
--   · 합스 코인: 도시 승부에서 처음 이길 때 (트레이너 40 · 관장 150) + 롤콜 출석 (50). 따로 지갑을 두지 않고
--     "번 것 (city_wins · city_rollcall) − 쓴 것 (city_buys)" 으로 셈 → 어긋날 일이 없음.
--   · 시장 상인 3명 (shop1~3) 이 코인으로 물건을 팖. 값 · 물건 = city_shop 표.
--   새 표 2 · 새 함수 3 · 0068/0069 의 내 함수 2개 (city_battle_start · city_battle_claim) 만 다시 만듦. 기존 배틀 함수는 건드리지 않음.

-- ── 1. 상대 레벨 · 팀 ───────────────────────────────────────────────────────────────────────
alter table public.city_npcs add column if not exists lv int not null default 50 check (lv between 1 and 100);

update public.city_npcs n set team = v.team, lv = v.lv
  from (values
    ('gym1', '{131,9,350,130}'::int[],          44),   -- 물 (항구)
    ('gym2', '{62,448,500,392}'::int[],         46),   -- 격투 (시가지)
    ('gym3', '{429,94,609,477}'::int[],         48),   -- 고스트
    ('gym4', '{59,6,467,637,257}'::int[],       50),   -- 불꽃
    ('gym5', '{103,254,465,497,3}'::int[],      52),   -- 풀
    ('gym6', '{181,405,462,466,26}'::int[],     54),   -- 전기
    ('gym7', '{36,468,282,184,700,303}'::int[], 57),   -- 페어리
    ('gym8', '{612,445,373,149,635,706}'::int[], 60)   -- 드래곤
  ) as v(id, team, lv) where n.id = v.id;
-- 체육관 안 트레이너 3명: 관장보다 4 · 3 · 2 낮게
update public.city_npcs n set lv = g.lv - case right(n.id, 1) when 't' then 4 when 'u' then 3 else 2 end
  from public.city_npcs g where n.kind = 'trainer' and n.id ~ '^gym[1-8][tuv]$' and g.id = left(n.id, 4);
-- 거리의 트레이너
update public.city_npcs n set lv = v.lv
  from (values ('trainer1', 43), ('trainer2', 45), ('trainer3', 46), ('trainer4', 47), ('trainer5', 49), ('trainer6', 52), ('trainer7', 56)) as v(id, lv)
 where n.id = v.id;

-- ── 2. 상점 표 · 산 기록 ────────────────────────────────────────────────────────────────────
create table if not exists public.city_shop (
  npc   text not null,
  item  text not null references public.items (key) on delete cascade,
  price int  not null check (price > 0),
  sort  int  not null default 0,
  primary key (npc, item)
);
create table if not exists public.city_buys (
  id      bigint generated always as identity primary key,
  user_id uuid not null references public.profiles (user_id) on delete cascade on update cascade,
  npc     text not null,
  item    text not null,
  qty     int  not null check (qty > 0),
  cost    int  not null check (cost > 0),
  at      timestamptz not null default now()
);
create index if not exists city_buys_user on public.city_buys (user_id);
alter table public.city_shop enable row level security;      -- 정책 없음 = 함수로만
alter table public.city_buys enable row level security;

insert into public.city_shop (npc, item, price, sort) values
  ('shop1', 'bandage',   30, 1),     -- 약 상인
  ('shop1', 'ointment',  60, 2),
  ('shop1', 'iv',       100, 3),
  ('shop1', 'mint',      80, 4),
  ('shop2', 'choco',    150, 1),     -- 열매 상인 (지니는 열매)
  ('shop2', 'mask',     150, 2),
  ('shop2', 'hotpack',  150, 3),
  ('shop3', 'energy',    80, 1),     -- 도구 상인
  ('shop3', 'firstaid', 120, 2),
  ('shop3', 'maxrevive', 250, 3),
  ('shop3', 'candy',    400, 4)
on conflict (npc, item) do update set price = excluded.price, sort = excluded.sort;

-- ── 3. 합스 코인 = 번 것 − 쓴 것 ────────────────────────────────────────────────────────────
create or replace function public._city_coins(uid uuid) returns int
language sql stable security definer set search_path = '' as $$
  select coalesce((select sum(case n.kind when 'leader' then 150 when 'trainer' then 40 else 0 end)::int
                     from public.city_wins w join public.city_npcs n on n.id = w.npc where w.user_id = uid), 0)
       + 50 * (select count(*)::int from public.city_rollcall r where r.user_id = uid)
       - coalesce((select sum(b.cost)::int from public.city_buys b where b.user_id = uid), 0);
$$;

-- 상인의 물건 목록 + 내 코인
create or replace function public.city_shop(p_npc text)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare uid uuid := auth.uid();
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  return jsonb_build_object('coins', public._city_coins(uid),
    'items', coalesce((select jsonb_agg(jsonb_build_object('key', s.item, 'name', i.name, 'price', s.price, 'desc', i.description) order by s.sort)
                         from public.city_shop s join public.items i on i.key = s.item where s.npc = p_npc), '[]'::jsonb));
end $$;

-- 사기: 코인이 모자라면 NO_COINS. 같은 사람의 요청은 한 줄로 세워 (advisory lock) 동시에 눌러도 코인이 음수가 되지 않음
create or replace function public.city_buy(p_npc text, p_item text, p_qty int default 1)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); s public.city_shop; have int; cost int;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  if p_qty is null or p_qty < 1 or p_qty > 10 then raise exception 'BAD_ITEM'; end if;
  select * into s from public.city_shop where npc = p_npc and item = p_item;
  if not found then raise exception 'BAD_ITEM'; end if;
  perform pg_advisory_xact_lock(hashtextextended('city_buy:' || uid::text, 0));
  have := public._city_coins(uid);
  cost := s.price * p_qty;
  if have < cost then raise exception 'NO_COINS'; end if;
  insert into public.city_buys (user_id, npc, item, qty, cost) values (uid, p_npc, p_item, p_qty, cost);
  perform public._give_item(uid, p_item, p_qty, 'city:shop');
  return jsonb_build_object('ok', true, 'coins', have - cost, 'qty', p_qty, 'cost', cost,
    'item_name', (select name from public.items where key = p_item));
end $$;

-- ── 4. 배틀 시작: 내 쪽 = Lv.50 공정 규칙 그대로 · 상대 쪽 = 그 사람의 레벨 (city_npcs.lv) ───────────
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
  -- _bt_new 와 같은 판이되, 두 쪽의 레벨 규칙만 다름 (내 쪽 fair = Lv.50 · 상대 쪽 = n.lv)
  insert into public.battles (mode, format, p1, p2, state, deadline)
  values ('cpu', 'single', uid, null,
          jsonb_build_object('turn', 0, 'fmt', 'single', 'fair', true, 'field', public._bt_field(),
            'sides', jsonb_build_array(public._bt_side(mine, 'single', uid, null, true, p_mons),
                                       public._bt_side(foe, 'single', null, n.lv, false, null))),
          null)
  returning * into b;
  insert into public.city_battles (battle_id, user_id, npc) values (b.id, uid, p_npc);
  return public._bt_json(b, uid);
end $$;

-- ── 5. 보상 받기: 처음 이기면 물건 + 코인 (coin = 이번에 번 코인 · coins = 지금 가진 코인) ─────────────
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
    'move', (select m.name from public.items i join public.moves m on m.id = i.move_id where i.key = n.reward),
    'coin', case when c = 1 then case n.kind when 'leader' then 150 else 40 end else 0 end,
    'coins', public._city_coins(uid));
end $$;

-- ── 권한 ───────────────────────────────────────────────────────────────────────────────────
revoke all on function public._city_coins(uuid), public.city_shop(text), public.city_buy(text, text, int),
  public.city_battle_start(text, bigint[]), public.city_battle_claim(text) from public, anon, authenticated;
grant execute on function public.city_shop(text), public.city_buy(text, text, int),
  public.city_battle_start(text, bigint[]), public.city_battle_claim(text) to authenticated;
