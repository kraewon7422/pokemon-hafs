-- 0085: 사파리존 전설 하루 도전 횟수 제한을 끌 수 있게 (legend_tries_limit, 기본 true = 제한 있음).
--  false 면 legend_daily_tries 와 상관없이 몇 번이든 도전 (전설이 "내일 다시 와 보자" 하지 않음). 축제용으로 false 로 둠.
insert into public.settings (key, value) values ('legend_tries_limit', 'false')
on conflict (key) do update set value = excluded.value, updated_at = now();

do $$
declare d text; a text := 'if tries >= maxt then raise exception ''NO_TRIES''; end if;';
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = 'legend_encounter';
  if position('legend_tries_limit' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception 'legend_encounter: anchor not found'; end if;
  execute replace(d, a, 'if tries >= maxt and coalesce((public._setting(''legend_tries_limit''))::boolean, true) then raise exception ''NO_TRIES''; end if;');
end $$;
