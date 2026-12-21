-- 0097: 점수를 날짜로 나눔 — 첫날 (12/21) 점수는 profiles.score_d1 에 따로 두고, 둘째 날부터 보이는 점수 = 전체 점수 − 첫날 점수.
--   profiles.score 는 예전 그대로 '전체 점수' (모은 포켓몬으로 계산). 나누는 시각 = settings.score_day2_from (없으면 나누지 않음).
--   그 시각 전: 화면은 예전과 같고 score_d1 이 전체 점수를 따라감. 그 시각 뒤: score_d1 은 멈추고, 랭킹 · 내 점수는 둘째 날 점수, 첫날 점수는 prev 로 같이 내려줌.
alter table public.profiles add column if not exists score_d1 integer;
update public.profiles set score_d1 = score where score_d1 is null;

insert into public.settings (key, value) values ('score_day2_from', to_jsonb('2026-12-22T00:00:00+09:00'::text))
on conflict (key) do nothing;

create or replace function public._score_split_on() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce(now() >= (public._setting('score_day2_from') #>> '{}')::timestamptz, false)
$$;
-- 보이는 점수 (둘째 날부터는 전체 − 첫날, 0 아래로는 안 내려감)
create or replace function public._sc(score integer, d1 integer) returns integer
language sql stable security definer set search_path = '' as $$
  select case when public._score_split_on() then greatest(coalesce(score, 0) - coalesce(d1, 0), 0) else score end
$$;
-- 첫날 점수 (나누기 전에는 null = 화면에 안 보임)
create or replace function public._sc_prev(d1 integer) returns integer
language sql stable security definer set search_path = '' as $$
  select case when public._score_split_on() then coalesce(d1, 0) end
$$;
revoke all on function public._score_split_on() from public, anon, authenticated;
revoke all on function public._sc(integer, integer) from public, anon, authenticated;
revoke all on function public._sc_prev(integer) from public, anon, authenticated;

do $$
declare r record; d text; n int;
begin
  for r in select * from (values
    -- 점수를 다시 셀 때: 나누기 전이면 첫날 점수도 같이 따라감
    ('_recompute', 'score = s, dex_count = d', 'score = s, dex_count = d, score_d1 = case when public._score_split_on() then score_d1 else s end'),
    ('get_ranking', 'select p.user_id, p.gen, p.score, p.score_at,', 'select p.user_id, p.gen, public._sc(p.score, p.score_d1) as score, public._sc_prev(p.score_d1) as prev, p.score_at,'),
    ('get_ranking', 'order by p.score desc, p.score_at asc', 'order by public._sc(p.score, p.score_d1) desc, p.score_at asc'),
    ('get_ranking', 'p.in_ranking and p.score > 0', 'p.in_ranking and public._sc(p.score, p.score_d1) > 0'),
    ('get_ranking', '''gen'', gen, ''score'', score,', '''gen'', gen, ''score'', score, ''prev'', prev,'),
    ('get_ranking', '''rank'', rk, ''score'', score)', '''rank'', rk, ''score'', score, ''prev'', prev)'),
    ('get_ranking_by', 'else p.score end as val,', 'else public._sc(p.score, p.score_d1) end as val,'),
    ('get_ranking_by', 'p.score, p.dex_count, p.battle_wins', 'public._sc(p.score, p.score_d1) as score, public._sc_prev(p.score_d1) as prev, p.dex_count, p.battle_wins'),
    ('get_ranking_by', '''value'', val, ''score'', score,', '''value'', val, ''score'', score, ''prev'', prev,'),
    ('get_ranking_by', '''rank'', rk, ''value'', val)', '''rank'', rk, ''value'', val, ''prev'', prev)'),
    ('_profile_json', '''score'', p.score,', '''score'', public._sc(p.score, p.score_d1), ''score_prev'', public._sc_prev(p.score_d1), ''score_total'', p.score,'),
    ('_profile_json', 'p.role = ''student'' and p.score > 0 then', 'p.role = ''student'' and public._sc(p.score, p.score_d1) > 0 then'),
    ('_profile_json', '(o.score > p.score or (o.score = p.score and o.score_at < p.score_at))',
       '(public._sc(o.score, o.score_d1) > public._sc(p.score, p.score_d1) or (public._sc(o.score, o.score_d1) = public._sc(p.score, p.score_d1) and o.score_at < p.score_at))'),
    ('class_ranking', 'select p.* from public.profiles p',
       'select p.* from (select (jsonb_populate_record(null::public.profiles, to_jsonb(q) || jsonb_build_object(''score'', public._sc(q.score, q.score_d1)))).* from public.profiles q) p'),
    ('screen_feed', 'sum(score) total, count(*) filter (where score > 0) n', 'sum(public._sc(score, score_d1)) total, count(*) filter (where public._sc(score, score_d1) > 0) n'),
    ('admin_export_ranking', 'p.score > 0', 'public._sc(p.score, p.score_d1) > 0'),
    ('admin_export_ranking', 'order by p.score desc, p.score_at', 'order by public._sc(p.score, p.score_d1) desc, p.score_at'),
    ('admin_export_ranking', '''score'', p.score,', '''score'', public._sc(p.score, p.score_d1), ''score_prev'', public._sc_prev(p.score_d1), ''score_total'', p.score,')
  ) v(fn, a, b) loop
    select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = r.fn;
    if d is null then raise exception '0097: function % not found', r.fn; end if;
    if position(r.b in d) > 0 then continue; end if;
    n := (length(d) - length(replace(d, r.a, ''))) / length(r.a);
    if n = 0 then raise exception '0097: anchor not found in %: %', r.fn, r.a; end if;
    execute replace(d, r.a, r.b);
  end loop;
end $$;
