-- 0092: 강철 타입 포켓몬은 독 · 맹독에 걸리지 않는다 (기술 · 접촉 특성 모두 _bt_status 를 거침).
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_status';
  if position('0092' in d) > 0 then return; end if;
  a := $a$  if (m ->> 'hp')::int <= 0 then return; end if;
$a$;
  b := a || $b$  if stt = 'psn' and public._bt_hastype(m, '강철') then   -- 0092: 강철 타입은 독에 걸리지 않음
    if not p_quiet then lg := lg || jsonb_build_object('m', who || '에게는 효과가 없는 것 같다...'); end if;
    return;
  end if;
$b$;
  if position(a in d) = 0 then raise exception '_bt_status: line to patch not found'; end if;
  execute replace(d, a, b);
end $$;
