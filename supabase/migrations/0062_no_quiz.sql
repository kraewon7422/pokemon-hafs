-- 0062: 퀴즈 빼기. 선생님마다 문제를 받기 어려워서 퀴즈 자체를 없애고, 퀴즈로 받던 것은 잡을 때 바로 줌.
--   - 퀴즈가 주던 것 (기대값, 잡은 선생님 포켓몬 1마리당): 진화의 돌 ≈ 0.25 (정답률 ~0.7 × 0.35), 물건 ≈ 0.28 (~0.7 × 0.4)
--     → _make_quiz (잡기 함수 다섯 곳이 부름) 를 '잡을 때 보상' 으로 바꿈: 선생님 폼을 잡으면
--       catch_stone_chance (0.25) 로 진화의 돌 (하루 catch_stone_daily_cap 30개까지), catch_item_chance (0.25) 로 물건 (예전 퀴즈 물건표).
--   - 퀴즈 · 정답 · 푼 기록은 지우지 않고 모두 끔 (학생 기록 보존). answer_quiz 는 NO_QUIZ (옛 앱이 남아 있어도 안전).
--   - 퀴즈 업적 3개 (quiz1 · quiz5 · quiz15) 를 목록에서 뺌. 이미 받은 기록 (achievement_claims) 은 그대로.
--   - 퀴즈 연속 정답 전설 퀘스트: 유크시 (480) → 에스퍼 타입 10마리, 지라치 (385) → 20마리 잡기.

-- 0. 예전 실험 (자동 퀴즈) 흔적이 있으면 정리
drop function if exists public.admin_regen_quizzes();
drop function if exists public._regen_doctor_quizzes();
do $$ begin
  if exists (select 1 from information_schema.columns where table_schema = 'public' and table_name = 'quizzes' and column_name = 'auto') then
    execute 'delete from public.quizzes z where z.auto and not exists (select 1 from public.quiz_attempts a where a.quiz_id = z.id)';
    execute 'alter table public.quizzes drop column auto';
  end if;
end $$;

-- 1. 퀴즈 모두 끄기
update public.quizzes set active = false where active;

-- 2. 설정: 퀴즈 확률은 빼고, 잡을 때 보상 확률
delete from public.settings where key in ('quiz_stone_chance', 'drop_quiz', 'quiz_ticket_daily_cap');
insert into public.settings (key, value) values
  ('catch_stone_chance', '0.25'), ('catch_item_chance', '0.25'), ('catch_stone_daily_cap', '30')
on conflict (key) do nothing;

-- 3. 잡을 때 보상 (이름은 _make_quiz 그대로: 잡기 함수들이 이 이름으로 부름)
create or replace function public._make_quiz(uid uuid, line int, ticket bigint) returns void
language plpgsql security definer set search_path = '' as $$
begin
  -- 예전에도 퀴즈는 선생님 폼에만 있었음
  if not exists (select 1 from public.lines where id = line and form_kind = 'teacher') then return; end if;
  if random() < coalesce((public._setting('catch_stone_chance'))::numeric, 0.25)
     and (select count(*) from public.events e where e.user_id = uid and e.kind = 'catch_stone' and e.at >= public._today_start())
         < coalesce((public._setting('catch_stone_daily_cap'))::int, 30) then
    update public.profiles set evo_tickets = evo_tickets + 1 where user_id = uid;
    insert into public.events (user_id, kind, data) values (uid, 'catch_stone', jsonb_build_object('line', line, 'ticket', ticket));
  end if;
  if random() < coalesce((public._setting('catch_item_chance'))::numeric, 0.25) then
    perform public._give_item(uid, public._roll_item('quiz'), 1, 'catch');   -- 물건표는 예전 퀴즈 것 그대로
  end if;
end $$;

-- 4. 옛 앱이 퀴즈를 풀려고 해도 아무것도 주지 않음
create or replace function public.answer_quiz(p_attempt bigint, p_choice int) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  raise exception 'NO_QUIZ';
end $$;

-- 5. 퀴즈 업적 3개 빼기 (_ach_catalog 의 값 목록에서 그 줄만 지움 — 다른 업적은 그대로)
do $$
declare src text; fixed text;
begin
  select pg_get_functiondef('public._ach_catalog()'::regprocedure) into src;
  fixed := regexp_replace(src, '[ \t]*\(''quiz(1|5|15)'',[^\n]*\n', '', 'g');
  if fixed <> src then execute fixed; end if;
end $$;

-- 6. 전설 퀘스트: 퀴즈 연속 정답 → 잡기 (이미 끝낸 기록 legend_quest_done 은 그대로)
update public.settings
set value = (select jsonb_agg(case
    when (x ->> 'dex')::int = 480 and x ->> 'kind' = 'quiz_streak'
      then jsonb_build_object('dex', 480, 'kind', 'type_catch', 'types', jsonb_build_array('에스퍼'), 'n', 10, 'reward', x -> 'reward')
    when (x ->> 'dex')::int = 385 and x ->> 'kind' = 'quiz_streak'
      then jsonb_build_object('dex', 385, 'kind', 'catches', 'n', 20, 'reward', x -> 'reward')
    else x end order by o)
  from jsonb_array_elements(value) with ordinality t(x, o))
where key = 'legend_quests' and value::text like '%quiz_streak%';

-- 7. 운영자 현황판: 나간 진화의 돌 = 잡기 · 룰렛 · 배틀 (퀴즈 대신 잡기)
do $$
declare src text; fixed text;
begin
  select pg_get_functiondef('public.admin_game_stats()'::regprocedure) into src;
  fixed := replace(src, '''quiz'', (select count(*) from public.quiz_attempts where granted and answered_at >= day0)',
                        '''catch'', (select count(*) from public.events where kind = ''catch_stone'' and at >= day0)');
  if fixed <> src then execute fixed; end if;
end $$;

notify pgrst, 'reload schema';
