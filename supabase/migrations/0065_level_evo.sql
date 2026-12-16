-- 0065 진화의 돌 없애기 · 레벨 진화 · 선생님 포켓몬은 진화 없음 · 레이드 끄기 (2026-12-16, 운영자 요청)
--   1) 진화 = 레벨만. 1단계 → 2단계 Lv.15 · 2단계 → 3단계 Lv.30 (원래 진화 레벨이 더 낮으면 그 레벨). 돌 진화 (how 'item') 도 같은 레벨로.
--      되돌리기용: backup.evolutions_20261216 (바꾸기 전 행 전체).
--   2) 선생님 포켓몬 (lines.form_kind 'teacher') 은 진화하지 않음 (TEACHER_NO_EVO). 대신 QR 에서 진화형이 직접 나옴:
--      단계 무게 teacher_stage_weights [100,20,5] (= 3단계 계열 80/16/4%) · 잡힌 레벨 teacher_stage_levels [5,20,35]. 도감 '새로' 는 종마다.
--   3) 진화의 돌을 주던 곳 (배틀 · 잡기 · 알 · 도전과제 · 소포 · 같은 포켓몬 여러 번 · 운영자) 은 그대로 두고,
--      profiles.evo_tickets 가 늘어나려 하면 트리거가 막고 이상한사탕 (stone_candy_mult 배) 을 가방에 넣음. stone_candy_mult = 0 이면 예전처럼 돌.
--      이미 가진 돌은 0 으로 (운영자 결정 · backup 있음). 룰렛은 끔 (roulette_enabled = false).
--   4) 레이드 끄기: raid_enabled = false → 레이드에 들어가는 RPC 가 RAID_OFF. 레이드에서만 나오던 전설 (파이어 · 썬더 · 프리져 · 제르네아스 · 이벨타르)
--      은 QR 에서 qr_legend_chance (0.5%) 로, 아직 없는 것만, Lv.qr_legend_level (30). 레이드 조건이던 전설 퀘스트: 디아루가 → 배틀 10번 이기기 · 후파 → 50마리 잡기.
--      레이드에서만 나오던 특별 기술머신 (sp*) 은 배틀 보상에서 낮은 확률로.
--   되돌리기: raid_enabled true · roulette_enabled true · stone_candy_mult 0 · backup 에서 evolutions 복원.

create schema if not exists backup;
revoke all on schema backup from anon, authenticated;
create table if not exists backup.evolutions_20261216 as select * from public.evolutions;
create table if not exists backup.settings_20261216 as select * from public.settings;

-- ── 설정 ──
insert into public.settings (key, value) values
  ('raid_enabled', 'false'::jsonb),
  ('stone_candy_mult', '3'::jsonb),
  ('teacher_stage_weights', '[100, 20, 5]'::jsonb),
  ('teacher_stage_levels', '[5, 20, 35]'::jsonb),
  ('qr_legend_chance', '0.005'::jsonb),
  ('qr_legend_lines', '[38, 39, 40, 77, 78]'::jsonb),
  ('qr_legend_level', '30'::jsonb),
  ('evo_lv_cap', '[15, 30]'::jsonb)
on conflict (key) do update set value = excluded.value;
update public.settings set value = 'false'::jsonb where key = 'roulette_enabled';
-- 이미 가진 진화의 돌은 없앰 (운영자 결정 2026-12-16 · 되돌리기용 backup.profiles_evo_tickets_20261216)
create table if not exists backup.profiles_evo_tickets_20261216 as select user_id, student_id, evo_tickets from public.profiles where evo_tickets <> 0;
update public.profiles set evo_tickets = 0 where evo_tickets <> 0;
update public.settings
   set value = (select jsonb_agg(case (q ->> 'dex')::int
                                   when 483 then jsonb_build_object('n', 10, 'dex', 483, 'kind', 'battle_wins', 'reward', q -> 'reward')
                                   when 720 then jsonb_build_object('n', 50, 'dex', 720, 'kind', 'catches', 'reward', q -> 'reward')
                                   else q end order by o)
                from jsonb_array_elements(value) with ordinality x(q, o))
 where key = 'legend_quests';

-- ── 1) 진화 레벨 ──
update public.evolutions e
   set how = 'level',
       lv = least(coalesce(e.lv, 999), case when s.stage >= 2 then 30 else 15 end)
  from public.species s
 where s.id = e.from_species;

-- ── 레이드에서만 나오던 특별 기술머신 → 배틀에서도 가끔 ──
update public.items set drops = drops || jsonb_build_object('battle', 0.15) where key like 'sp%' and pocket = 'tm';

-- ── 3) 진화의 돌 → 이상한사탕 ──
create or replace function public._stone_to_candy() returns trigger
language plpgsql security definer set search_path = '' as $$
declare mult int := coalesce((public._setting('stone_candy_mult'))::int, 0);
begin
  if mult > 0 and new.evo_tickets > old.evo_tickets then
    perform public._give_item(new.user_id, 'candy', (new.evo_tickets - old.evo_tickets) * mult, 'stone');
    new.evo_tickets := old.evo_tickets;
  end if;
  return new;
end $$;
drop trigger if exists profiles_stone_to_candy on public.profiles;
create trigger profiles_stone_to_candy before update of evo_tickets on public.profiles
  for each row execute function public._stone_to_candy();

-- ── 2) 진화: 레벨만 · 선생님 포켓몬은 없음 ──
create or replace function public.evolve(p_mon bigint, p_to integer default null::integer)
returns jsonb language plpgsql security definer set search_path to '' as $function$
declare
  p public.profiles := public._me_locked();
  c public.collection; v_line int; e public.evolutions; n int; to_stage int; min_lv int; leg boolean; cand int[];
begin
  perform public._assert_open();
  select * into c from public.collection where id = p_mon and user_id = p.user_id and released_at is null for update;
  if not found then raise exception 'NOT_OWNED'; end if;
  v_line := c.line_id;
  if exists (select 1 from public.lines where id = v_line and form_kind = 'teacher') then raise exception 'TEACHER_NO_EVO'; end if;
  if c.stage >= (select max_stage from public.lines where id = v_line) then raise exception 'MAX_STAGE'; end if;
  select count(*), min(lv) into n, min_lv from public.evolutions where from_species = c.species_id;
  if n = 0 then raise exception 'MAX_STAGE'; end if;
  if c.level < coalesce(min_lv, 101) then raise exception 'LEVEL_LOW'; end if;
  if n > 1 then
    -- 갈래가 여럿: 고르지 않고 (p_to 무시) 무게대로. 전설 · 환상 갈래는 이미 가진 모습을 뺌 (0058 그대로)
    select l.rarity = 'legendary' or l.legend_src is not null or l.mythic into leg from public.lines l where l.id = v_line;
    select array_agg(x.to_species) into cand from public.evolutions x
     where x.from_species = c.species_id and c.level >= coalesce(x.lv, 101)
       and not (coalesce(leg, false) and exists (
             select 1 from public.collection o where o.user_id = p.user_id and o.released_at is null and o.id <> c.id
                and public._evo_key(o.species_id) = public._evo_key(x.to_species)));
    if cand is null then select array_agg(to_species) into cand from public.evolutions where from_species = c.species_id and c.level >= coalesce(lv, 101); end if;
    select * into e from public.evolutions
     where from_species = c.species_id and to_species = any (cand) and weight > 0
     order by -ln(1 - random()) / weight limit 1;
    if not found then
      select * into e from public.evolutions where from_species = c.species_id and to_species = any (cand) order by random() limit 1;
    end if;
  else
    if p_to is null then
      select * into e from public.evolutions where from_species = c.species_id;
    else
      select * into e from public.evolutions where from_species = c.species_id and to_species = p_to;
      if not found then raise exception 'BAD_BRANCH'; end if;
    end if;
  end if;
  select stage into to_stage from public.species where id = e.to_species;
  update public.collection set stage = coalesce(to_stage, stage + 1), species_id = e.to_species, evo_fails = 0, updated_at = now()
   where id = p_mon returning * into c;
  perform public._recompute(p.user_id);
  insert into public.events (user_id, kind, data)
  values (p.user_id, 'evolve', jsonb_build_object('line', v_line, 'mon', p_mon, 'success', true, 'stage', c.stage, 'by_level', true,
                                                  'to', e.to_species, 'branched', n > 1));
  return jsonb_build_object(
    'success', true, 'stage', c.stage, 'evo_fails', 0, 'by_level', true, 'by_item', false,
    'species_id', c.species_id, 'to', e.to_species, 'mon', p_mon, 'line', v_line, 'branched', n > 1, 'options', n,
    'pool', coalesce(cardinality(cand), 1),
    'evo_tickets', (select evo_tickets from public.profiles where user_id = p.user_id),
    'profile', (select public._profile_json(x) from public.profiles x where x.user_id = p.user_id));
end $function$;

-- ── 2) · 4) QR 받기: 선생님 포켓몬 단계 뽑기 · 레이드 전설 ──
create or replace function public._redeem_ticket(uid uuid, booth uuid, tk tickets)
returns jsonb language plpgsql security definer set search_path to '' as $function$
declare
  line int; sp int; stg int; is_new boolean; cnt int; bonus boolean; c public.collection; disg int; orig int;
  every int := coalesce((public._setting('dup_bonus_every'))::int, 0);
  up_mon bigint; up_lv int; sh boolean; lvl int; teacher boolean := false; ms int; w jsonb; legend boolean := false;
begin
  perform pg_advisory_xact_lock(hashtext('box:' || uid::text));
  if public._box_count(uid) >= public._box_max() then
    return jsonb_build_object('nonce', tk.nonce, 'error', 'box_full',
             'qr_name', (select name from public.qr_points where id = tk.qr_id));
  end if;
  if tk.fixed_species is not null then
    select s.line_id, s.stage, s.id into line, stg, sp from public.species s where s.id = tk.fixed_species;
    disg := tk.disguised_as;
  else
    -- 0065: 레이드 전설 (아직 없는 것) 을 낮은 확률로
    if tk.special is null and random() < coalesce((public._setting('qr_legend_chance'))::numeric, 0) then
      select l.id into line from public.lines l
       where l.id in (select (jsonb_array_elements_text(coalesce(public._setting('qr_legend_lines'), '[]'::jsonb)))::int)
         and not l.withdrawn
         and not exists (select 1 from public.collection o where o.user_id = uid and o.line_id = l.id)
       order by random() limit 1;
      legend := line is not null;
    end if;
    if line is null then line := public._draw_line(tk.qr_id, uid); end if;   -- 0051: 2단계 전엔 야생 없이
    stg := 1;
    if line is not null then
      select l.form_kind = 'teacher', l.max_stage into teacher, ms from public.lines l where l.id = line;
      teacher := coalesce(teacher, false);
      -- 0065: 선생님 포켓몬은 진화하지 않음 → 진화형이 QR 에서 직접 (높은 단계일수록 드물게)
      if teacher and tk.special is null and coalesce(ms, 1) > 1 then
        w := coalesce(public._setting('teacher_stage_weights'), '[100, 20, 5]'::jsonb);
        select g into stg from generate_series(1, ms) g
         where exists (select 1 from public.species s where s.line_id = line and s.stage = g)
           and coalesce((w ->> (g - 1))::numeric, 0) > 0
         order by -ln(1 - random()) / (w ->> (g - 1))::numeric limit 1;
        stg := coalesce(stg, 1);
      end if;
      select id into sp from public.species where line_id = line and stage = stg order by id limit 1;
    end if;
    if line is not null and tk.special is null and stg = 1 and not legend then
      orig := sp;
      disg := public._ditto_roll(line);
      if disg is not null then
        select s.line_id, s.stage, s.id into line, stg, sp from public.species s where s.id = disg;
        disg := orig;
        teacher := false;
      end if;
    end if;
  end if;
  if line is null then
    update public.tickets set status = 'cancelled' where id = tk.id;
    return jsonb_build_object('nonce', tk.nonce, 'error', 'empty_pool',
             'qr_name', (select name from public.qr_points where id = tk.qr_id));
  end if;
  if teacher is null or tk.fixed_species is not null then
    select l.form_kind = 'teacher' into teacher from public.lines l where l.id = line;
    teacher := coalesce(teacher, false);
  end if;
  lvl := case when legend then coalesce((public._setting('qr_legend_level'))::int, 30)
              when teacher then coalesce((public._setting('teacher_stage_levels') ->> (stg - 1))::int, 5)
              else null end;
  -- 선생님 포켓몬은 단계마다 다른 포켓몬 (도감 '새로' · 또 잡으면 레벨 +1 은 같은 종에서)
  is_new := not exists (select 1 from public.collection where user_id = uid and line_id = line and (not teacher or species_id = sp));
  if not is_new and public._lv_on('lv_from_catch') then
    select x.id into up_mon from public.collection x
     where x.user_id = uid and x.line_id = line and x.released_at is null and x.level < 100 and (not teacher or x.species_id = sp)
     order by x.level desc, x.id limit 1;
    if up_mon is not null then up_lv := public._add_levels(uid, up_mon, 1); end if;
  end if;
  c := public._mon_new(uid, line, stg, lvl);
  sh := coalesce(tk.shiny, public._shiny_roll(uid));
  if sh then
    update public.collection set shiny = true, shiny_on = true, updated_at = now() where id = c.id;
  end if;
  select coalesce(sum(catch_count), 0) into cnt from public.collection where user_id = uid and line_id = line;
  bonus := not is_new and every > 0 and cnt % every = 0 and tk.special is null;
  if bonus then update public.profiles set evo_tickets = evo_tickets + 1 where user_id = uid; end if;   -- 0065: 트리거가 이상한사탕으로
  update public.tickets set status = 'redeemed', redeemed_at = now(), booth_user = booth, result_species = sp,
         disguised_as = coalesce(disg, disguised_as), shiny = sh,
         catch_undo = jsonb_build_object('new', is_new, 'bonus', bonus, 'lv', 0, 'mon', c.id)
                      || case when up_lv is not null then jsonb_build_object('lvmon', up_mon, 'lvup', 1) else '{}'::jsonb end
   where id = tk.id;
  perform public._make_quiz(uid, line, tk.id);
  return jsonb_build_object(
    'nonce', tk.nonce, 'qr_name', (select name from public.qr_points where id = tk.qr_id),
    'species_id', sp, 'line_id', line, 'is_new', is_new, 'replay', false, 'bonus_ticket', bonus,
    'special', tk.special, 'rarity', (select rarity from public.lines where id = line),
    'mon_id', c.id, 'level', c.level, 'box', c.pos / 30 + 1, 'disguised_as', coalesce(disg, tk.disguised_as),
    'lv_up_mon', case when up_lv is not null then up_mon end, 'lv_up_level', up_lv, 'shiny', sh, 'qr_legend', legend);
end $function$;

-- ── 4) 레이드 끄기: 들어가는 길을 막음 (설정 하나로 다시 켬) ──
create or replace function public._raid_on() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((public._setting('raid_enabled'))::boolean, true)
$$;
do $$
declare f text; d text;
begin
  foreach f in array array['public.admin_create_raid(integer,integer,integer,boolean,text,text,boolean)',
                           'public.raid_join(text,text,bigint)', 'public.raid_join_open(bigint,bigint)',
                           'public.raid_attack(bigint,integer,bigint)', 'public.admin_set_raid_open(bigint,boolean)'] loop
    d := pg_get_functiondef(f::regprocedure);
    if position('RAID_OFF' in d) = 0 then
      d := regexp_replace(d, '\nbegin\n', E'\nbegin\n  if not public._raid_on() then raise exception ''RAID_OFF''; end if;   -- 0065\n');
      execute d;
    end if;
  end loop;
  -- 앱이 설정을 알도록 (snap.rules.raid_enabled · roulette 는 snap.roulette.enabled 로 이미 감)
  -- TV 화면 (screen_raids) 이 시간대 전설 레이드를 스스로 열지 않게
  d := pg_get_functiondef('public.screen_raids'::regproc);
  if position('_raid_on' in d) = 0 then
    d := regexp_replace(d, 'if public\._is_open\(\) then', 'if public._is_open() and public._raid_on() then   -- 0065: 레이드가 꺼지면 시간대 전설도 안 열림');
    execute d;
  end if;
  d := pg_get_functiondef('public._state_base'::regproc);
  if position('raid_enabled' in d) = 0 then
    d := replace(d, '''box_max'', public._box_max(),', '''box_max'', public._box_max(), ''raid_enabled'', public._raid_on(), ''candy_mult'', coalesce(public._setting(''stone_candy_mult''), ''0''::jsonb),');
    execute d;
  end if;
end $$;

-- ── 권한 (CLAUDE.md 절대 규칙): 새 함수는 기본으로 PUBLIC 실행 → 막음. create or replace 한 함수는 원래 권한 그대로 ──
revoke all on function public._raid_on() from public, anon, authenticated;
revoke all on function public._stone_to_candy() from public, anon, authenticated;
