-- 0105: 시간대 전설 레이드 자동 열림을 통째로 켜고 끄는 스위치 (settings.raid_slots_on, 기본 켜짐).
--   꺼 두면 TV 화면이 켜져 있어도 시간표대로 자동으로 열리지 않음 → 운영자가 [레이드 만들기] 로 직접 올림. 시간표 (raid_slots) 는 그대로 남음.
insert into public.settings (key, value) values ('raid_slots_on', 'true'::jsonb) on conflict (key) do nothing;

do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = 'screen_raids';
  a := $a$if public._is_open() and public._raid_on() then$a$;
  b := $b$if public._is_open() and public._raid_on() and coalesce(public._setting('raid_slots_on') #>> '{}', 'true') = 'true' then$b$;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0105: screen_raids line not found'; end if;
  execute replace(d, a, b);
end $$;
