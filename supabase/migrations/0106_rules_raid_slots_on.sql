-- 0106: 시간대 전설 스위치 (raid_slots_on, 0105) 를 학생 앱에도 알려 줌 → 꺼져 있으면 레이드 탭의 "시간대 전설 레이드" 안내 칸을 숨김.
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_state_base';
  a := $a$'rules', jsonb_build_object(
      'bag_max', public._setting('bag_max'),$a$;
  b := $b$'rules', jsonb_build_object(
      'raid_slots_on', coalesce(public._setting('raid_slots_on') #>> '{}', 'true') = 'true',
      'bag_max', public._setting('bag_max'),$b$;
  if position('''raid_slots_on''' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0106: _state_base rules line not found'; end if;
  execute replace(d, a, b);
end $$;
