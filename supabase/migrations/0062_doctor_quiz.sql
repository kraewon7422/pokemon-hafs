-- 0062: 포켓몬 박사 퀴즈 — 선생님마다 문제를 받지 않고, 게임 자료 (담당 과목 · 선생님의 포켓몬 · 타입 · 분류 · 진화) 로 문제를 저절로 만듦.
--   퀴즈 구조 (quizzes / quiz_answers / quiz_attempts · _make_quiz · answer_quiz · 진화의 돌 보상 · 지라치 연속 정답 퀘스트) 는 그대로.
--   예전 문제 ([샘플] 등 auto = false) 는 끄기만 함 (지우면 quiz_attempts 가 같이 지워져 연속 정답 기록이 사라짐).
--   선생님 · 이름표 · 과목을 바꾼 뒤엔 _regen_doctor_quizzes() (운영자는 admin_regen_quizzes()) 를 다시 부름:
--     지금 자료로 만든 (질문, 정답) 과 같은 자동 문제만 켜 두고, 달라진 옛 자동 문제는 끔 (지우지 않음), 없는 것만 새로 넣음.
--   정답은 늘 choices[0] (보기 순서는 _make_quiz 가 섞음). 오답 보기는 공개된 계열 (켜짐 · 비밀/환상 아님) 에서만 고름.
alter table public.quizzes add column if not exists auto boolean not null default false;

create or replace function public._regen_doctor_quizzes() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  ln record; sp record; pv record; it jsonb; qid int;
  v_lab text; made int := 0; qs jsonb;
  subj text[]; types text[]; cats text[]; evo text[];
begin
  -- 대상: 켜진 선생님 폼 + 이름표 붙은 특별 계열
  create temp table if not exists _dq_lines (id int primary key, lab text, subject text, kind text) on commit drop;
  truncate _dq_lines;
  insert into _dq_lines
  select l.id, l.form_label, nullif(btrim(l.subject), ''), l.form_kind
  from public.lines l
  where l.active and not coalesce(l.withdrawn, false) and coalesce(l.form_label, '') <> ''
    and l.form_kind in ('teacher', 'special');

  -- 오답 보기 풀: 공개된 계열의 종만 (숨은 전설 이름이 새지 않게)
  select array_agg(distinct s.btype) filter (where coalesce(s.btype, '') <> ''),
         array_agg(distinct s.category) filter (where coalesce(s.category, '') <> ''),
         array_agg(distinct s.name) filter (where s.stage > 1)
    into types, cats, evo
  from public.species s join public.lines l on l.id = s.line_id
  where l.active and not coalesce(l.withdrawn, false) and not coalesce(l.secret, false) and not coalesce(l.mythic, false);
  select array_agg(distinct subject) into subj from _dq_lines where kind = 'teacher' and subject is not null and subject <> '야생';

  update public.quizzes set active = false where active;   -- 예전 문제는 끈 채로, 자동 문제는 아래에서 지금 자료와 맞는 것만 다시 켬

  for ln in select * from _dq_lines order by id loop
    v_lab := ln.lab;
    qs := '[]';
    -- 1) 담당 과목 (선생님 폼만 · 보기 넷이 될 만큼 과목이 있을 때)
    if ln.kind = 'teacher' and ln.subject is not null and coalesce(array_length(subj, 1), 0) >= 4 then
      qs := qs || jsonb_build_array(jsonb_build_object('q', v_lab || '의 담당 과목은 무엇일까요?',
        'c', to_jsonb(array[ln.subject] || array(select x from unnest(subj) x where x <> ln.subject order by random() limit 3))));
    end if;
    -- 2) 이 선생님의 포켓몬 (첫 단계 이름) — 다른 선생님 포켓몬 셋과 섞음
    select s.name into pv from public.species s where s.line_id = ln.id order by s.stage, s.id limit 1;
    if found then
      qs := qs || jsonb_build_array(jsonb_build_object('q', v_lab || '의 포켓몬은 누구일까요?',
        'c', to_jsonb(array[pv.name] || array(
          select n from (select distinct s2.name n from public.species s2 join _dq_lines d2 on d2.id = s2.line_id
                         where d2.id <> ln.id and s2.name <> pv.name) z order by random() limit 3))));
    end if;
    -- 3) 계열의 종마다: 타입 · 분류 · 진화
    for sp in select s.* from public.species s where s.line_id = ln.id order by s.stage, s.id loop
      if coalesce(sp.btype, '') <> '' then   -- 두 타입이면 한 타입이라도 겹치는 보기는 뺌 (반쯤 맞는 보기 없음)
        qs := qs || jsonb_build_array(jsonb_build_object('q', v_lab || '의 ' || sp.name || ', 타입은 무엇일까요?',
          'c', to_jsonb(array[sp.btype] || array(select x from unnest(types) x
                where not (string_to_array(x, '/') && string_to_array(sp.btype, '/')) order by random() limit 3))));
      end if;
      if coalesce(sp.category, '') <> '' then
        qs := qs || jsonb_build_array(jsonb_build_object('q', v_lab || '의 ' || sp.name || ', 도감 분류는 무엇일까요?',
          'c', to_jsonb(array[sp.category] || array(select x from unnest(cats) x where x <> sp.category order by random() limit 3))));
      end if;
      select s0.name into pv from public.species s0 where s0.line_id = ln.id and s0.stage = sp.stage - 1 order by s0.id limit 1;
      if found then   -- 갈래 진화 (같은 앞 단계가 둘) 는 질문이 같아서 첫 갈래만 문제가 됨
        qs := qs || jsonb_build_array(jsonb_build_object('q', v_lab || '의 ' || pv.name || ', 진화하면 어떤 포켓몬이 될까요?',
          'c', to_jsonb(array[sp.name] || array(
            select x from unnest(evo) x where x <> sp.name
              and not exists (select 1 from public.species s4 where s4.line_id = ln.id and s4.name = x)
            order by random() limit 3))));
      end if;
    end loop;

    -- 지금 자료와 같은 (질문, 정답) 은 다시 켜고, 없으면 새로 넣음. 보기는 4개가 될 때만.
    for it in select * from jsonb_array_elements(qs) loop
      continue when jsonb_array_length(it->'c') <> 4;
      update public.quizzes z set active = true
      where z.auto and z.line_id = ln.id and z.question = it->>'q' and z.choices->>0 = it->'c'->>0;
      continue when found;
      insert into public.quizzes (line_id, question, choices, active, auto)
      values (ln.id, it->>'q', it->'c', true, true) returning id into qid;
      insert into public.quiz_answers (quiz_id, answer) values (qid, 0);
      made := made + 1;
    end loop;
  end loop;

  return jsonb_build_object('made', made,
    'active', (select count(*) from public.quizzes where active),
    'lines', (select count(*) from _dq_lines));
end $$;

-- 운영자용: 선생님을 바꾼 뒤 다시 만들기
create or replace function public.admin_regen_quizzes() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb;
begin
  perform public._assert_admin();
  r := public._regen_doctor_quizzes();
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('regen_quizzes', r));
  return r;
end $$;

-- 나중 마이그레이션이 'revoke execute on all functions' 를 하면 admin_regen_quizzes 를 다시 grant 할 것
revoke execute on function public._regen_doctor_quizzes() from public, anon, authenticated;
revoke execute on function public.admin_regen_quizzes() from public, anon;
grant execute on function public.admin_regen_quizzes() to authenticated;

select public._regen_doctor_quizzes();
notify pgrst, 'reload schema';
