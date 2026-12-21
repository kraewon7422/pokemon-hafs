-- 0101: (1) 학생이 설정에서 자기 실명을 고칠 수 있게 (set_name). 2~20자 한글 · 영어, 욕설 막기, 30초에 한 번 · 모두 5번까지, 바꾼 기록은 events 에 남김
--       (2) 하늘의은총 (추가 효과 확률 2배) 의 풀죽음 2배는 사람이 가진 포켓몬에게만. 야생 · 전설 · 트레이너 (컴퓨터) 쪽은 원래 확률
--           → 전설 지라치의 아이언헤드 풀죽음 60% → 30% (지라치 전설 배틀 승률이 15% 로 가장 낮았음)
create or replace function public.set_name(p_name text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); p public.profiles; v text := btrim(regexp_replace(coalesce(p_name, ''), '\s+', ' ', 'g'));
begin
  if uid is null then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into p from public.profiles where user_id = uid for update;
  if not found then raise exception 'NOT_AUTHENTICATED'; end if;
  if char_length(v) not between 2 and 20 or v !~ '^[가-힣A-Za-z]+( [가-힣A-Za-z]+)*$' then raise exception 'BAD_REAL_NAME'; end if;
  if public._nick_blocked(v) then raise exception 'NAME_BLOCKED'; end if;
  if v = p.name then return public._profile_json(p); end if;
  if exists (select 1 from public.events where user_id = uid and kind = 'set_name' and at > now() - interval '30 seconds') then raise exception 'TRY_LATER'; end if;
  if (select count(*) from public.events where user_id = uid and kind = 'set_name') >= 5 then raise exception 'NAME_LIMIT'; end if;
  insert into public.events (user_id, kind, data) values (uid, 'set_name', jsonb_build_object('was', p.name, 'now', v));
  update public.profiles set name = v where user_id = uid returning * into p;
  return public._profile_json(p);
end $$;
revoke all on function public.set_name(text) from public, anon, authenticated;
grant execute on function public.set_name(text) to authenticated;

do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_move';
  a := $a$(e ->> 'flinch')::int * (case when aab = 'serene-grace' then 2 else 1 end)$a$;
  b := $b$(e ->> 'flinch')::int * (case when aab = 'serene-grace' and st -> 'sides' -> s ->> 'uid' is not null then 2 else 1 end)$b$;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0101: _bt_move flinch line not found'; end if;
  execute replace(d, a, b);
end $$;
