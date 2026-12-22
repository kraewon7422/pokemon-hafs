-- 0108: 통합 랭킹 (점수 50% · 도감 40% · 배틀 10%) 1~100등 + 정해진 시각의 기록 (ranking_snapshots).
--   부문 점수 (0~100) = 50 × 값 / 1등 값 + 50 × (1 − (순위 − 1) / 그 부문에 기록이 있는 사람 수). 기록이 0 이면 0점.
--   통합 점수 = 0.5 × 점수 + 0.4 × 도감 + 0.1 × 배틀. 같으면 점수 → 도감 → 배틀 → 먼저 달성한 사람.
--   기록은 pg_cron 한 번짜리 예약이 남김 (cron 은 UTC): 2026-12-23 12:00 KST = '0 3 23 12 *'. 꺼내 보기: select rows from ranking_snapshots where label = '2026-12-23 12:00 KST';
create table if not exists public.ranking_snapshots (
  id bigint generated always as identity primary key,
  label text not null unique,
  taken_at timestamptz not null default now(),
  rows jsonb not null
);
alter table public.ranking_snapshots enable row level security;   -- 정책 없음 = 앱에서는 못 봄

create or replace function public._combined_ranking() returns jsonb
language sql stable security definer set search_path = '' as $$
  with base as (
    select p.user_id, p.student_id, p.name, p.nickname, p.gen, p.class_name,
           public._sc(p.score, p.score_d1) s, coalesce(p.dex_count, 0) d, coalesce(p.battle_wins, 0) b, p.score_at
      from public.profiles p where p.role = 'student' and p.in_ranking),
  r as (
    select *, rank() over (order by s desc) rs, rank() over (order by d desc) rd, rank() over (order by b desc) rb,
           count(*) filter (where s > 0) over () ns, count(*) filter (where d > 0) over () nd, count(*) filter (where b > 0) over () nb,
           max(s) over () ms, max(d) over () md, max(b) over () mb
      from base),
  c as (
    select *,
      case when s > 0 then 50.0 * s / ms + 50.0 * (1 - (rs - 1.0) / ns) else 0 end ps,
      case when d > 0 then 50.0 * d / md + 50.0 * (1 - (rd - 1.0) / nd) else 0 end pd,
      case when b > 0 then 50.0 * b / mb + 50.0 * (1 - (rb - 1.0) / nb) else 0 end pb
    from r),
  f as (
    select *, round(0.5 * ps + 0.4 * pd + 0.1 * pb, 2) total,
           row_number() over (order by 0.5 * ps + 0.4 * pd + 0.1 * pb desc, s desc, d desc, b desc, score_at asc nulls last) rk
      from c)
  select coalesce(jsonb_agg(jsonb_build_object('rank', rk, 'total', total, 'student_id', student_id, 'name', name, 'nickname', nickname, 'gen', gen, 'class', class_name,
           'score', s, 'score_rank', case when s > 0 then rs end, 'dex', d, 'dex_rank', case when d > 0 then rd end, 'wins', b, 'wins_rank', case when b > 0 then rb end,
           'p_score', round(ps, 2), 'p_dex', round(pd, 2), 'p_wins', round(pb, 2)) order by rk), '[]')
    from f where rk <= 100 and total > 0
$$;
revoke all on function public._combined_ranking() from public, anon, authenticated;

create or replace function public._combined_snapshot(p_label text) returns void
language sql security definer set search_path = '' as $$
  insert into public.ranking_snapshots (label, rows) values (p_label, public._combined_ranking()) on conflict (label) do nothing
$$;
revoke all on function public._combined_snapshot(text) from public, anon, authenticated;

create extension if not exists pg_cron;
select cron.schedule('combined-ranking-1223-noon', '0 3 23 12 *', $c$select public._combined_snapshot('2026-12-23 12:00 KST')$c$);
