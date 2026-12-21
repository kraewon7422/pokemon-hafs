-- 0080 (2026-12-21) 배틀 팀을 저장한 적이 없을 때 (또는 저장한 포켓몬이 모두 박스에서 사라졌을 때) 의 자동 팀: 3마리 → 6마리
--  앱 (web/js/battle.js myTeam) 도 같은 규칙 · 같은 순서 (레벨 → 단계 → 번호)
create or replace function public._team_mons(uid uuid) returns bigint[]
language sql stable security definer set search_path = '' as $$
  select coalesce(
    (select nullif(array(select x from unnest(p.team_mons) with ordinality u(x, o)
                          where exists (select 1 from public.collection c where c.id = u.x and c.user_id = uid and c.released_at is null)
                          order by u.o), '{}')
       from public.profiles p where p.user_id = uid),
    (select array_agg(id) from (select id from public.collection where user_id = uid and released_at is null
                                 order by level desc, stage desc, id limit 6) x))
$$;
revoke all on function public._team_mons(uuid) from public, anon, authenticated;
