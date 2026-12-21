-- 0093: 타입에 따른 상태 이상 면역 (원작 규칙)
--   불꽃 = 화상 · 얼음 = 얼음 · 전기 = 마비 · 독 / 강철 = 독 · 맹독 에 걸리지 않는다.
--   기술 · 부가 효과 · 접촉 특성 (정전기 · 독가시 · 불꽃몸) 모두 _bt_status 를 거치므로 한곳에서 막는다.
--   (독압정 · 부식 특성은 이 게임에 없음.) 0092 의 '강철 = 독' 한 줄을 이 표로 바꾼다.
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_status';
  if position('0093' in d) > 0 then return; end if;
  a := $a$  if stt = 'psn' and public._bt_hastype(m, '강철') then   -- 0092: 강철 타입은 독에 걸리지 않음$a$;
  b := $b$  if (stt = 'psn' and (public._bt_hastype(m, '강철') or public._bt_hastype(m, '독')))   -- 0093: 타입 면역
     or (stt = 'brn' and public._bt_hastype(m, '불꽃')) or (stt = 'frz' and public._bt_hastype(m, '얼음'))
     or (stt = 'par' and public._bt_hastype(m, '전기')) then$b$;
  if position(a in d) = 0 then raise exception '_bt_status: line to patch not found'; end if;
  execute replace(d, a, b);
end $$;

-- 가루 · 포자 기술 (effect.powder) 은 풀 타입에게 통하지 않고, 전기 타입 상태 기술 (전기자석파) 은 땅 타입에게 통하지 않는다.
--   (모래바람: 바위 · 땅 · 강철 피해 없음, 바위 특수방어 1.5배 는 이미 있음. 교체 막기 · 압정은 이 게임에 없음.)
update public.moves set effect = effect || '{"powder": true}'::jsonb
 where not effect ? 'powder' and name in ('독가루', '저리가루', '수면가루', '버섯포자', '목화포자');

do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_move';
  if position('powder' in d) > 0 then return; end if;
  a := $a$    if e ? 'foe_status' then
      tmp := jsonb_array_length(lg);$a$;
  b := $b$    if (e ? 'powder' and public._bt_hastype(d, '풀'))                                           -- 0093: 가루 · 포자 → 풀 타입 무효
       or (mv.type = '전기' and e ->> 'foe_status' = 'par' and public._bt_hastype(d, '땅')) then   --       전기자석파 → 땅 타입 무효
      lg := lg || jsonb_build_object('m', dn || '에게는 효과가 없는 것 같다...');
    elsif e ? 'foe_status' then
      tmp := jsonb_array_length(lg);$b$;
  if position(a in d) = 0 then raise exception '_bt_move: status line to patch not found'; end if;
  d := replace(d, a, b);
  a := $a$    if e ? 'foe' then select * into d, lg from public._bt_stages(d, lg, e -> 'foe', dn || '의 ', tu, true); end if;
    if e ? 'self' then select * into a, lg from public._bt_stages(a, lg, e -> 'self', an || '의 ', u); end if;
    if e ? 'screen' then$a$;
  b := $b$    if e ? 'foe' and not (e ? 'powder' and public._bt_hastype(d, '풀')) then select * into d, lg from public._bt_stages(d, lg, e -> 'foe', dn || '의 ', tu, true); end if;
    if e ? 'self' then select * into a, lg from public._bt_stages(a, lg, e -> 'self', an || '의 ', u); end if;
    if e ? 'screen' then$b$;
  if position(a in d) = 0 then raise exception '_bt_move: stage line to patch not found'; end if;
  execute replace(d, a, b);
end $$;
