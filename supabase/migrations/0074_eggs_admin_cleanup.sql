-- 0074 (2026-12-21) 합스 시티 이스터에그 + 운영자 기록 지우기
--  1. 숨은 물건 4곳 (계정당 한 번 — city_gift 를 그대로 씀) · 밤의 배 그림자를 본 기록 (eggshadow)
--  2. city_egg: 배 그림자는 밤 (한국 시각 19:00~06:30) 에만 기록 — 시각 판정은 서버
--  3. city_lore_shadow: 괴담 수집가에게 "항구의 그림자" 를 알려 줌 — 직접 본 사람만 두 번째 선물
--  4. city_state · city_rollcall: 롤콜 연속 출석 일수 · 기수
--  5. admin_city_lore: 정답자 한 줄에 맞힌 괴담을 모두 보여 줌 (창문 / 그림자)
--  6. admin_clear_records: 괴담 답변 · 앱 오류 · 끝난 레이드 · 처리한 문의/요청 지우기 ("지우기" 입력)
--  7. 서버가 읽지 않는 설정 줄 tmp_seed_exec_open 삭제

-- ── 1. 숨은 물건 · 그림자 표식 ────────────────────────────────────────────────────────────────
insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('hid1', 'gift', '{}', 1, 'bandage', 1),      -- 항구: 등대 뒤
  ('hid2', 'gift', '{}', 1, 'energy', 1),       -- 시가지: 분수대 옆
  ('hid3', 'gift', '{}', 1, 'mint', 1),         -- 학교 앞: 정문 울타리 끝
  ('hid4', 'gift', '{}', 1, 'ointment', 1),     -- 항구: 모래사장 바위 옆
  ('eggshadow', 'gift', '{}', 1, null, 1)       -- 밤의 배 그림자를 봄 (물건 없음 · city_egg 로만 기록)
on conflict (id) do update set kind = excluded.kind, reward = excluded.reward, qty = excluded.qty;

-- city_gift: 'egg…' 표식은 여기서 못 받음 (시각 판정이 있는 city_egg 로만)
create or replace function public.city_gift(p_npc text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  select * into n from public.city_npcs where id = p_npc and kind = 'gift' and id not like 'egg%';
  if not found then raise exception 'BAD_NPC'; end if;
  insert into public.city_wins (user_id, npc) values (uid, p_npc) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 1 then perform public._give_item(uid, n.reward, n.qty, 'city:' || p_npc); end if;
  return jsonb_build_object('first', c = 1, 'item', n.reward, 'qty', n.qty, 'item_name', (select name from public.items where key = n.reward));
end $$;

-- ── 2. 이스터에그 기록 (지금은 'shadow' 하나) ─────────────────────────────────────────────────
create or replace function public.city_egg(p_key text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t timestamp := now() at time zone 'Asia/Seoul';
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  if p_key is distinct from 'shadow' then raise exception 'BAD_KEY'; end if;
  if not (t::time >= time '19:00' or t::time < time '06:30') then return jsonb_build_object('ok', false, 'why', 'day'); end if;
  insert into public.city_wins (user_id, npc) values (uid, 'eggshadow') on conflict do nothing;
  return jsonb_build_object('ok', true);
end $$;

-- ── 3. 괴담 수집가: 항구의 그림자 (직접 본 사람만 ok · 운영자 목록에 한 줄) ───────────────────────
create or replace function public.city_lore_shadow()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); seen boolean; body_txt constant text := '[항구의 그림자] 밤에 지나가는 배 그림자를 직접 봄';
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  seen := exists (select 1 from public.city_wins where user_id = uid and npc = 'eggshadow');
  if seen and not exists (select 1 from public.city_lore where user_id = uid and ok and body = body_txt) then
    insert into public.city_lore (user_id, body, ok) values (uid, body_txt, true);
  end if;
  return jsonb_build_object('ok', seen);
end $$;

-- ── 4. 롤콜 연속 출석 · 기수 ──────────────────────────────────────────────────────────────────
create or replace function public._city_streak(uid uuid) returns int
language sql stable security definer set search_path = '' as $$
  with t as (select (now() at time zone 'Asia/Seoul')::date as today),
       b as (select case when exists (select 1 from public.city_rollcall r, t where r.user_id = uid and r.day = t.today) then t.today else t.today - 1 end as base from t),
       d as (select r.day, row_number() over (order by r.day desc) as rn from public.city_rollcall r, b where r.user_id = uid and r.day <= b.base)
  select count(*)::int from d, b where d.day = b.base - (d.rn - 1)::int
$$;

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
    'streak', public._city_streak(uid),
    'gen', (select gen from public.profiles where user_id = uid),
    'kst', to_char(t, 'HH24:MI'), 'dow', extract(dow from t)::int);
end $$;

create or replace function public.city_rollcall()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); t timestamp := now() at time zone 'Asia/Seoul'; c int := 0;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  if t::time < time '23:30' or t::time >= time '23:51' then return jsonb_build_object('ok', false, 'why', 'time', 'kst', to_char(t, 'HH24:MI'), 'streak', public._city_streak(uid)); end if;
  insert into public.city_rollcall (user_id, day) values (uid, t::date) on conflict do nothing;
  get diagnostics c = row_count;
  if c = 0 then return jsonb_build_object('ok', false, 'why', 'done', 'streak', public._city_streak(uid)); end if;
  perform public._give_item(uid, 'ointment', 1, 'city:rollcall');
  return jsonb_build_object('ok', true, 'item_name', (select name from public.items where key = 'ointment'), 'qty', 1, 'streak', public._city_streak(uid));
end $$;

-- ── 5. 운영자: 괴담 답변 목록 (정답자 한 줄에 맞힌 괴담 모두) ──────────────────────────────────
create or replace function public.admin_city_lore(p_limit int default 200)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if not public.is_admin() then raise exception 'FORBIDDEN'; end if;
  return jsonb_build_object(
    'total', (select count(*) from public.city_lore), 'ok', (select count(distinct user_id) from public.city_lore where ok),
    'winners', coalesce((select jsonb_agg(w order by w.id desc) from (
      select max(l.id) as id, max(l.at) as at, string_agg(distinct l.body, ' / ') as body, true as ok, count(distinct l.body)::int as prizes,
             p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       where l.ok group by p.user_id, p.student_id, public._display_name(p)) w), '[]'::jsonb),
    'rows', coalesce((select jsonb_agg(x order by x.id desc) from (
      select l.id, l.at, l.body, l.ok, p.student_id, public._display_name(p) as name
        from public.city_lore l join public.profiles p on p.user_id = l.user_id
       order by l.id desc limit least(500, greatest(1, coalesce(p_limit, 200)))) x), '[]'::jsonb));
end $$;

-- ── 6. 운영자: 기록 지우기 (되돌릴 수 없음 — "지우기" 를 직접 입력) ────────────────────────────
--   lore     = 괴담 답변 전체 (학생의 포켓몬 · 물건 · 배지는 그대로)
--   errors   = 앱 오류 기록 전체
--   raids    = 끝난 지 6시간 넘은 레이드 (아직 안 잡은 보상 포켓몬이 걸려 있는 판은 남김)
--   requests = 처리한 비밀번호 요청 (허용 · 거절) 과 답한 문의
create or replace function public.admin_clear_records(p_what text, p_confirm text) returns int
language plpgsql security definer set search_path = '' as $$
declare n int := 0; n2 int := 0;
begin
  perform public._assert_admin();
  if p_confirm is distinct from '지우기' then raise exception 'CONFIRM_MISMATCH'; end if;
  if p_what = 'lore' then
    delete from public.city_lore where true; get diagnostics n = row_count;
  elsif p_what = 'errors' then
    delete from public.client_errors where true; get diagnostics n = row_count;
  elsif p_what = 'raids' then
    delete from public.raids r where r.status in ('won', 'failed') and coalesce(r.ended_at, r.ends_at) < now() - interval '6 hours'
      and not exists (select 1 from public.raid_encounters e where e.raid_id = r.id and e.resolved_at is null);
    get diagnostics n = row_count;
  elsif p_what = 'requests' then
    delete from public.reset_requests where status <> 'pending'; get diagnostics n = row_count;
    delete from public.inquiries where status = 'done'; get diagnostics n2 = row_count;
    n := n + n2;
  else
    raise exception 'BAD_KIND';
  end if;
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('clear_records', p_what, 'rows', n));
  return n;
end $$;

-- 지우기 전에 몇 건인지 (버튼 옆에 보여 줌)
create or replace function public.admin_record_counts() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  return jsonb_build_object(
    'lore', (select count(*) from public.city_lore),
    'errors', (select count(*) from public.client_errors),
    'raids', (select count(*) from public.raids r where r.status in ('won', 'failed') and coalesce(r.ended_at, r.ends_at) < now() - interval '6 hours'
               and not exists (select 1 from public.raid_encounters e where e.raid_id = r.id and e.resolved_at is null)),
    'requests', (select count(*) from public.reset_requests where status <> 'pending') + (select count(*) from public.inquiries where status = 'done'));
end $$;

-- ── 7. 안 쓰는 설정 줄 (어떤 함수도 읽지 않음) ────────────────────────────────────────────────
delete from public.settings where key = 'tmp_seed_exec_open';

-- ── 권한 ──────────────────────────────────────────────────────────────────────────────────────
revoke all on function public.city_gift(text), public.city_egg(text), public.city_lore_shadow(), public._city_streak(uuid), public.city_state(), public.city_rollcall(),
  public.admin_city_lore(int), public.admin_clear_records(text, text), public.admin_record_counts() from public, anon, authenticated;
grant execute on function public.city_gift(text), public.city_egg(text), public.city_lore_shadow(), public.city_state(), public.city_rollcall(),
  public.admin_city_lore(int), public.admin_clear_records(text, text), public.admin_record_counts() to authenticated;
