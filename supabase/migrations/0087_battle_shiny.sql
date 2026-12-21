-- 0087: 배틀에서 반짝이는 (이로치) 포켓몬을 상대 화면에도 그 색으로.
--   _bt_side 가 배틀용 포켓몬을 만들 때 그 한 마리의 shiny_on 을 'shiny' 로 같이 넣는다 (앱은 이미 m.shiny 를 읽음).
--   함수 본문이 길어서, 지금 정의에서 그 한 줄만 바꿔 다시 만든다. 이미 바뀌어 있으면 아무것도 하지 않음.
do $$
declare d text; a text := $a$|| jsonb_build_object('mon', c.id));$a$;
  b text := $b$|| jsonb_build_object('mon', c.id, 'shiny', coalesce(c.shiny_on, false)));$b$;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.proname = '_bt_side';
  if d is null then raise exception '_bt_side not found'; end if;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '_bt_side: line to patch not found'; end if;
  execute replace(d, a, b);
end $$;

-- 상대에게 보내는 배틀 정보 (_bt_json) 는 나와 있는 포켓몬의 정해진 항목만 보낸다 → 거기에 shiny 를 추가 (반짝일 때만).
do $$
declare d text; a text := $a$'tf', x -> 'tf', 'tsp', x -> 'tsp',$a$;
  b text := $b$'tf', x -> 'tf', 'tsp', x -> 'tsp', 'shiny', case when coalesce((x ->> 'shiny')::boolean, false) then true end,$b$;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.proname = '_bt_json';
  if d is null then raise exception '_bt_json not found'; end if;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '_bt_json: line to patch not found'; end if;
  execute replace(d, a, b);
end $$;
