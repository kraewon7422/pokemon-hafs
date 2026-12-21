-- 0096: 선생님 포켓몬은 단계마다 따로 받는 것 (진화 없음) → 도감도 '실제로 가진 그 단계' 만 등록.
--   지금까지는 가진 포켓몬의 앞 단계까지 본 것으로 쳐서, 선생님 리자몽을 선물로 받으면 선생님 파이리 · 리자드도 등록됐다.
--   일반 포켓몬은 그대로 (진화하므로 앞 단계 포함). 일반 파이리를 잡아도 선생님 파이리는 등록되지 않는다 (종 번호가 다름 — 원래 그랬음).
create or replace function public._seen_species(uid uuid) returns setof integer
language sql stable security definer set search_path = '' as $$
  select x from public.collection c join public.lines l on l.id = c.line_id,
         unnest(case when l.form_kind = 'teacher' then array[c.species_id] else public._sp_path(c.species_id) end) x
   where c.user_id = uid and c.species_id is not null and not c.no_dex
  union
  select species_id from public.trade_seen where user_id = uid
$$;
revoke all on function public._seen_species(uuid) from public, anon, authenticated;

-- 도감 칸 수 다시 세기 (선생님 포켓몬을 가진 사람만)
do $$
declare r record;
begin
  for r in select distinct c.user_id from public.collection c join public.lines l on l.id = c.line_id where l.form_kind = 'teacher' loop
    update public.profiles p set dex_count = (select count(*)::int from public._seen_dex(r.user_id)), quest_rows_cache = null where p.user_id = r.user_id;
  end loop;
end $$;
