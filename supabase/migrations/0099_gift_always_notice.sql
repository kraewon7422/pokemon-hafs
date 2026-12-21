-- 0099: 운영자가 포켓몬을 보내면 (admin_gift_monster) 메시지를 안 적어도 학생 앱에 "선물이 도착했다!" 전체 화면 알림이 뜨게.
--   지금까지는 메시지를 적었을 때만 알림이 갔고, 안 적으면 말없이 박스에 들어갔다. 메시지가 없으면 기본 글을 씀.
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = 'admin_gift_monster';
  a := $a$  if msg is not null then
    perform public._notice(uid, 'gift', c.species_id, '선물이 도착했다!', msg, jsonb_build_object('shiny', coalesce(p_shiny, false), 'from_admin', true));
  end if;$a$;
  b := $b$  perform public._notice(uid, 'gift', c.species_id, '선물이 도착했다!', coalesce(msg, '포켓몬이 박스에 들어왔어요. 박스에서 만나 보세요!'),
    jsonb_build_object('shiny', coalesce(p_shiny, false), 'from_admin', true));$b$;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0099: lines to patch not found'; end if;
  execute replace(d, a, b);
end $$;
