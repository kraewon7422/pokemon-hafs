-- 0100: 포켓몬 리그 (트레이너 스쿨 안 사천왕 4명 + 챔피언) · 공지사항
--  A. 리그
--   · 체육관 8곳을 모두 이긴 사람만 도전 (league_start 가 서버에서 확인).
--   · 순서: e41 (비행) → e42 (땅) → e43 (독) → e44 (강철) → champ (챔피언 민호, 2 대 2).
--     city_league.stage = 이번 도전에서 이긴 사천왕 수 (0~4). 지면 0 으로 (처음부터), 단 stage 4 (챔피언 방 도달) 는 져도 그대로.
--     챔피언을 이기면 clears + 1, stage 는 0 으로 (다음 도전은 처음부터).
--   · 사천왕 · 챔피언은 배틀마다 회복약 (체력 전부 + 상태 이상) 을 한 번 씀 (sides[1].potion).
--   · 챔피언은 기술 배치가 따로 있고 (sides[1].ai = 'champ'), 상성이 나쁘면 교체 · 아군까지 맞는 광역기를 아낌 · 첫 턴 순풍.
--  B. 공지사항: announcements 표 + announce_list (학생) · admin_announce_* (운영자). 저장할 때 "폰 알림으로도" 를 고르면 모든 학생에게 전체 화면 알림.

-- ───────────── A. 리그 ─────────────
alter table public.city_npcs drop constraint if exists city_npcs_kind_check;
alter table public.city_npcs add constraint city_npcs_kind_check check (kind = any (array['trainer', 'leader', 'gift', 'elite', 'champ']));

insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('e41',   'elite', '{227,663,472,468,142}',     62, 'iv',        2),
  ('e42',   'elite', '{450,464,530,330,473}',     64, 'iv',        2),
  ('e43',   'elite', '{169,452,34,454,73}',       65, 'maxrevive', 1),
  ('e44',   'elite', '{376,212,448,462,306}',     66, 'maxrevive', 1),
  ('champ', 'champ', '{547,485,445,701,730,248}', 70, 'candy',     5)
on conflict (id) do update set kind = excluded.kind, team = excluded.team, lv = excluded.lv, reward = excluded.reward, qty = excluded.qty;

create table if not exists public.city_league (
  user_id uuid primary key references public.profiles(user_id) on update cascade on delete cascade,
  stage int not null default 0 check (stage between 0 and 4),
  last_battle bigint, last_npc text,
  clears int not null default 0, cleared_at timestamptz,
  updated_at timestamptz not null default now());
alter table public.city_league enable row level security;
revoke all on public.city_league from public, anon, authenticated;

-- 합스 코인: 사천왕 300 · 챔피언 1000 (처음 이길 때)
create or replace function public._city_coins(uid uuid) returns integer
language sql stable security definer set search_path = '' as $$
  select coalesce((select sum(case n.kind when 'leader' then 150 when 'trainer' then 40 when 'elite' then 300 when 'champ' then 1000 else 0 end)::int
                     from public.city_wins w join public.city_npcs n on n.id = w.npc where w.user_id = uid), 0)
       + 50 * (select count(*)::int from public.city_rollcall r where r.user_id = uid)
       - coalesce((select sum(b.cost)::int from public.city_buys b where b.user_id = uid), 0);
$$;
revoke all on function public._city_coins(uuid) from public, anon, authenticated;

-- 끝난 리그 배틀을 진행 상황에 반영 (진행 중인 배틀은 건드리지 않음)
create or replace function public._league_settle(uid uuid) returns public.city_league
language plpgsql security definer set search_path = '' as $$
declare g public.city_league; b public.battles; k int;
begin
  insert into public.city_league (user_id) values (uid) on conflict do nothing;
  select * into g from public.city_league where user_id = uid for update;
  if g.last_battle is null then return g; end if;
  select * into b from public.battles where id = g.last_battle;
  if found and b.status = 'active' then return g; end if;
  if found and b.status = 'over' and b.winner = 0 and b.p1 = uid then
    if g.last_npc = 'champ' then
      g.stage := 0; g.clears := g.clears + 1; g.cleared_at := coalesce(g.cleared_at, now());
    else
      k := substr(g.last_npc, 3, 1)::int;
      if g.stage = k - 1 then g.stage := k; end if;
    end if;
  elsif g.stage < 4 then
    g.stage := 0;                      -- 졌거나 그만둠 → 첫 사천왕부터 (챔피언 방에 닿았으면 그대로)
  end if;
  update public.city_league set stage = g.stage, clears = g.clears, cleared_at = g.cleared_at, last_battle = null, last_npc = null, updated_at = now()
   where user_id = uid returning * into g;
  return g;
end $$;
revoke all on function public._league_settle(uuid) from public, anon, authenticated;

create or replace function public.league_state() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); g public.city_league; n int;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  select count(*) into n from public.city_wins where user_id = uid and npc ~ '^gym[1-8]$';
  if n < 8 then return jsonb_build_object('open', false, 'gyms', n, 'stage', 0, 'clears', 0); end if;
  g := public._league_settle(uid);
  return jsonb_build_object('open', true, 'gyms', n, 'stage', g.stage, 'clears', g.clears);
end $$;
revoke all on function public.league_state() from public, anon, authenticated;
grant execute on function public.league_state() to authenticated;

create or replace function public.league_start(p_npc text, p_mons bigint[]) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; g public.city_league; mine int[]; foe int[]; b public.battles; fmt text; sd jsonb; i int; mv jsonb;
  cm constant jsonb := '{"547":["순풍","문포스","에너지볼","방어"],"485":["열풍","러스터캐논","대지의힘","방어"],"445":["지진","스톤샤워","드래곤클로","칼춤"],
                         "701":["애크러뱃","인파이트","칼춤","방어"],"730":["하이퍼보이스","문포스","아쿠아제트","하이드로펌프"],"248":["스톤샤워","깨물어부수기","지진","방어"]}';
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('elite', 'champ');
  if not found then raise exception 'BAD_NPC'; end if;
  perform public._assert_open();
  perform public._bt_no_pvp(uid);
  if (select count(*) from public.city_wins where user_id = uid and npc ~ '^gym[1-8]$') < 8 then raise exception 'LEAGUE_LOCKED'; end if;
  mine := public._bt_team(uid, p_mons, 6);
  if coalesce(cardinality(mine), 0) < 1 then raise exception 'BAD_TEAM'; end if;
  foe := array(select (select s.id from public.species s where s.dex = u.d and s.form_of is null order by s.id limit 1)
                 from unnest(n.team) with ordinality u(d, o) order by u.o);
  if coalesce(cardinality(foe), 0) < 1 or array_position(foe, null) is not null then raise exception 'BAD_NPC'; end if;
  perform public._bt_close_mine(uid);
  g := public._league_settle(uid);
  if g.stage <> (case when n.kind = 'champ' then 4 else substr(p_npc, 3, 1)::int - 1 end) then raise exception 'LEAGUE_ORDER'; end if;
  fmt := case when n.kind = 'champ' and cardinality(mine) >= 2 then 'double' else 'single' end;
  sd := public._bt_side(foe, fmt, null, n.lv, false, null);
  if n.kind = 'champ' then
    for i in 0 .. jsonb_array_length(sd -> 'mons') - 1 loop
      select jsonb_agg(jsonb_build_object('id', m.id, 'pp', m.pp) order by x.o) into mv
        from jsonb_array_elements_text(cm -> (n.team[i + 1])::text) with ordinality x(nm, o)
        join lateral (select id, pp from public.moves where name = x.nm order by id limit 1) m on true;
      if mv is not null and jsonb_array_length(mv) = 4 then sd := jsonb_set(sd, array['mons', i::text, 'moves'], mv); end if;
    end loop;
  end if;
  sd := sd || jsonb_build_object('ai', n.kind, 'potion', 1);
  insert into public.battles (mode, format, p1, p2, state, deadline)
  values ('cpu', fmt, uid, null,
          jsonb_build_object('turn', 0, 'fmt', fmt, 'fair', false, 'field', public._bt_field(),
            'sides', jsonb_build_array(public._bt_side(mine, fmt, uid, null, false, p_mons), sd)),
          null)
  returning * into b;
  insert into public.city_battles (battle_id, user_id, npc) values (b.id, uid, p_npc);
  update public.city_league set last_battle = b.id, last_npc = p_npc, updated_at = now() where user_id = uid;
  return public._bt_json(b, uid);
end $$;
revoke all on function public.league_start(text, bigint[]) from public, anon, authenticated;
grant execute on function public.league_start(text, bigint[]) to authenticated;

create or replace function public.league_claim(p_npc text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; b public.battles; g public.city_league; c int := 0; won boolean;
begin
  if uid is null then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('elite', 'champ');
  if not found then raise exception 'BAD_NPC'; end if;
  select bt.* into b from public.city_battles cb join public.battles bt on bt.id = cb.battle_id
   where cb.user_id = uid and cb.npc = p_npc order by cb.battle_id desc limit 1;
  won := found and b.status = 'over' and b.winner = 0 and b.p1 = uid;
  g := public._league_settle(uid);
  if not won then return jsonb_build_object('won', false, 'stage', g.stage, 'clears', g.clears); end if;
  insert into public.city_wins (user_id, npc, battle_id) values (uid, p_npc, b.id) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then
    perform public._give_item(uid, n.reward, n.qty, 'league:' || p_npc);
    if n.kind = 'champ' then
      update public.profiles set titles = case when coalesce(titles, '{}') @> array['챔피언'] then titles else coalesce(titles, '{}') || array['챔피언'] end where user_id = uid;
    end if;
  end if;
  return jsonb_build_object('won', true, 'first', c = 1, 'stage', g.stage, 'clears', g.clears, 'qty', n.qty,
    'item_name', (select name from public.items where key = n.reward),
    'coin', case when c = 1 then case n.kind when 'champ' then 1000 else 300 end else 0 end, 'coins', public._city_coins(uid));
end $$;
revoke all on function public.league_claim(text) from public, anon, authenticated;
grant execute on function public.league_claim(text) to authenticated;

-- 운영자 현황: 챔피언이 된 사람 (괴담 정답자처럼) + 지금 도전 중인 사람 수
create or replace function public.admin_league_hall() returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  return jsonb_build_object(
    'champs', coalesce((select jsonb_agg(jsonb_build_object('student_id', p.student_id, 'name', p.name, 'gen', p.gen, 'clears', g.clears, 'at', g.cleared_at) order by g.cleared_at)
                          from public.city_league g join public.profiles p on p.user_id = g.user_id where g.clears > 0), '[]'),
    'open', (select count(*) from (select user_id from public.city_wins where npc ~ '^gym[1-8]$' group by 1 having count(*) = 8) q),
    'trying', (select count(*) from public.city_league where stage > 0));
end $$;
revoke all on function public.admin_league_hall() from public, anon, authenticated;
grant execute on function public.admin_league_hall() to authenticated;

-- 컴퓨터 쪽 회복약: 가방 대신 sides[s].potion 을 씀
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_item';
  if position('''potion''' in d) = 0 then
    a := $a$  if not found or uid is null then return; end if;$a$;
    b := $b$  if not found then return; end if;
  if uid is null and coalesce((st -> 'sides' -> s ->> 'potion')::int, 0) <= 0 then return; end if;$b$;
    if position(a in d) = 0 then raise exception '0100: _bt_item anchor 1 not found'; end if;
    d := replace(d, a, b);
    a := $a$  update public.inventory set qty = qty - 1 where user_id = uid and item = p_key and qty > 0;
  if not found then lg := lg || jsonb_build_object('m', '@' || s || '가방에 ' || public._bt_j(it.name, '이', '가') || ' 없다!'); return; end if;$a$;
    b := $b$  if uid is null then
    st := jsonb_set(st, array['sides', s::text, 'potion'], to_jsonb((st -> 'sides' -> s ->> 'potion')::int - 1));
  else
    update public.inventory set qty = qty - 1 where user_id = uid and item = p_key and qty > 0;
    if not found then lg := lg || jsonb_build_object('m', '@' || s || '가방에 ' || public._bt_j(it.name, '이', '가') || ' 없다!'); return; end if;
  end if;$b$;
    if position(a in d) = 0 then raise exception '0100: _bt_item anchor 2 not found'; end if;
    execute replace(d, a, b);
  end if;

  -- 챔피언 · 사천왕 판단 (sides[s].ai 가 있을 때만 — 다른 컴퓨터 상대는 그대로)
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_ai';
  if position('''champ''' in d) = 0 then
    a := $a$        if e ? 'recharge' and est < (d ->> 'hp')::int then sc := sc * 0.6; end if;$a$;
    b := a || $b$
        if e ->> 'spread' = 'all' and st -> 'sides' -> s ? 'ai' and public._bt_live(st, s * 2 + 1 - u % 2) then   -- 아군까지 맞는 광역기 (지진 등)
          sc := sc * case when public._bt_tm(mv.type, public._bt_m(st, s * 2 + 1 - u % 2) ->> 'type') = 0 then 1.15 else 0.4 end;
        end if;$b$;
    if position(a in d) = 0 then raise exception '0100: _bt_ai anchor 1 not found'; end if;
    d := replace(d, a, b);
    a := $a$          if coalesce((a -> 'stg' ->> key)::int, 0) >= 1 then sc := 3; end if;
        end loop;$a$;
    b := a || $b$
        if st -> 'sides' -> s ->> 'ai' = 'champ' and sc > 3 then sc := case when coalesce((st ->> 'turn')::int, 0) = 0 then 95 else 45 end; end if;   -- 첫 턴 순풍 · 여유 있을 때 칼춤$b$;
    if position(a in d) = 0 then raise exception '0100: _bt_ai anchor 2 not found'; end if;
    execute replace(d, a, b);
  end if;
end $$;

create or replace function public._bt_ai_side(st jsonb, s integer) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb := '[]'; k int; sd jsonb := st -> 'sides' -> s; ai text := st -> 'sides' -> s ->> 'ai'; m jsonb; idx int; used boolean := false;
  inc numeric; bb int; bv numeric; taken int[] := '{}';
begin
  for k in 0 .. jsonb_array_length(sd -> 'act') - 1 loop
    if not public._bt_live(st, s * 2 + k) then r := r || jsonb_build_array(null); continue; end if;
    if ai is not null then
      m := public._bt_m(st, s * 2 + k); idx := (sd -> 'act' ->> k)::int;
      if not coalesce((m ->> 'rch')::boolean, false) and not m ? 'rampm' then
        -- 회복약 (배틀마다 한 번): 체력이 28% 아래로 떨어지면
        if not used and coalesce((sd ->> 'potion')::int, 0) > 0 and (m ->> 'hp')::numeric / greatest(1, (m ->> 'max')::numeric) < 0.28 then
          r := r || jsonb_build_array(jsonb_build_object('item', 'iv', 'target', idx)); used := true; continue;
        end if;
        -- 챔피언: 상대 타입에 약점을 찔리면 (2배 이상) 반감하는 뒤 포켓몬으로 교체 (연달아 왔다 갔다 하지 않게 홀수 턴에만)
        if ai = 'champ' and coalesce((st ->> 'turn')::int, 0) % 2 = 1 and (m ->> 'hp')::numeric / greatest(1, (m ->> 'max')::numeric) > 0.4 and random() < 0.7 then
          select max(public._bt_tm(public._bt_m(st, (1 - s) * 2 + j) ->> 'type', m ->> 'type')) into inc
            from generate_series(0, 1) j where public._bt_live(st, (1 - s) * 2 + j);
          if coalesce(inc, 1) >= 2 then
            bb := null;
            select q.b, q.v into bb, bv from (
              select x.b, (select max(public._bt_tm(public._bt_m(st, (1 - s) * 2 + j) ->> 'type', sd -> 'mons' -> x.b ->> 'type'))
                             from generate_series(0, 1) j where public._bt_live(st, (1 - s) * 2 + j)) as v
                from unnest(public._bt_bench(st, s)) x(b) where x.b <> all (taken)) q
             order by q.v, random() limit 1;
            if bb is not null and bv <= 0.5 then
              r := r || jsonb_build_array(jsonb_build_object('switch', bb)); taken := taken || bb; continue;
            end if;
          end if;
        end if;
      end if;
    end if;
    r := r || jsonb_build_array(public._bt_ai(st, s * 2 + k));
  end loop;
  return r;
end $$;
revoke all on function public._bt_ai_side(jsonb, integer) from public, anon, authenticated;

-- ───────────── B. 공지사항 ─────────────
create table if not exists public.announcements (
  id bigint generated always as identity primary key,
  title text not null, body text not null, active boolean not null default true,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now());
alter table public.announcements enable row level security;
revoke all on public.announcements from public, anon, authenticated;

create or replace function public.announce_list() returns jsonb
language sql stable security definer set search_path = '' as $$
  select case when auth.uid() is null then '{"items": [], "hall": []}'::jsonb else jsonb_build_object(
    'items', coalesce((select jsonb_agg(jsonb_build_object('id', a.id, 'title', a.title, 'body', a.body, 'at', a.created_at) order by a.id desc)
                         from (select * from public.announcements where active order by id desc limit 30) a), '[]'),
    'hall', coalesce((select jsonb_agg(jsonb_build_object('name', p.name, 'gen', p.gen, 'at', g.cleared_at) order by g.cleared_at)
                        from (select * from public.city_league where clears > 0 order by cleared_at limit 50) g
                        join public.profiles p on p.user_id = g.user_id where p.role = 'student'), '[]')) end
$$;
revoke all on function public.announce_list() from public, anon, authenticated;
grant execute on function public.announce_list() to authenticated;

create or replace function public.admin_announce_list() returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  return coalesce((select jsonb_agg(jsonb_build_object('id', a.id, 'title', a.title, 'body', a.body, 'active', a.active, 'at', a.created_at) order by a.id desc)
                     from public.announcements a), '[]');
end $$;
revoke all on function public.admin_announce_list() from public, anon, authenticated;
grant execute on function public.admin_announce_list() to authenticated;

create or replace function public.admin_announce_save(p_id bigint, p_title text, p_body text, p_active boolean default true, p_push boolean default false) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare t text := btrim(coalesce(p_title, '')); bd text := btrim(coalesce(p_body, '')); v_id bigint; n int := 0;
begin
  perform public._assert_admin();
  if char_length(t) < 1 or char_length(t) > 60 or char_length(bd) < 1 or char_length(bd) > 1500 or (t || bd) ~ '[<>{}\\]' then raise exception 'BAD_TEXT'; end if;
  if p_id is null then
    insert into public.announcements (title, body, active) values (t, bd, coalesce(p_active, true)) returning id into v_id;
  else
    update public.announcements set title = t, body = bd, active = coalesce(p_active, true), updated_at = now() where id = p_id returning id into v_id;
    if v_id is null then raise exception 'NOT_FOUND'; end if;
  end if;
  if coalesce(p_push, false) and coalesce(p_active, true) then
    insert into public.notices (user_id, kind, species_id, title, body, data)
    select p.user_id, 'news', null, '새 소식이 도착했다!', t, jsonb_build_object('item', 'news', 'news', v_id) from public.profiles p;
    get diagnostics n = row_count;
  end if;
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('announce', v_id, 'push', n));
  return jsonb_build_object('ok', true, 'id', v_id, 'pushed', n);
end $$;
revoke all on function public.admin_announce_save(bigint, text, text, boolean, boolean) from public, anon, authenticated;
grant execute on function public.admin_announce_save(bigint, text, text, boolean, boolean) to authenticated;

create or replace function public.admin_announce_delete(p_id bigint) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  delete from public.announcements where id = p_id;
  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.admin_announce_delete(bigint) from public, anon, authenticated;
grant execute on function public.admin_announce_delete(bigint) to authenticated;
