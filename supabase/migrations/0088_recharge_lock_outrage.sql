-- 0088: 배틀 기술 두 가지 바로잡기
--   (1) 파괴광선 류 (recharge): 반동으로 쉬어야 하는 턴에 교체 · 도구를 고르면 반동이 그냥 사라지던 구멍 → 그 턴은 무엇을 골라도 쉰다.
--   (2) 역린: 아무 부작용이 없었음 → 원작처럼 2~3턴 연속으로 나가고 (다른 행동을 골라도 역린), 끝나면 지쳐서 혼란.
--       effect.rampage = true 인 기술이 맞으면 mon.rampm (기술 칸) · mon.ramp (남은 강제 턴 1~2) 을 적는다.
--   긴 함수라 지금 정의에서 필요한 줄만 바꿔 다시 만든다. 이미 바뀌어 있으면 아무것도 하지 않음.
update public.moves set effect = effect || '{"rampage": true}'::jsonb,
       description = '2~3턴 동안 마구 날뛰며 공격한다. 끝나면 지쳐서 혼란에 빠진다.'
 where name = '역린' and not effect ? 'rampage';

do $$
declare d text; a text; b text;
begin
  -- _bt_move: 맞혔을 때 날뛰기 시작
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_move';
  a := $a$if e ? 'recharge' then a := jsonb_set(a, '{rch}', 'true'); end if;$a$;
  b := a || $b$
    if e ? 'rampage' and not a ? 'rampm' and not a ? 'rampend' then a := a || jsonb_build_object('rampm', slot, 'ramp', 1 + floor(random() * 2)::int); end if;$b$;
  if position('rampm' in d) = 0 then
    if position(a in d) = 0 then raise exception '_bt_move: line to patch not found'; end if;
    execute replace(d, a, b);
  end if;

  -- _bt_turn: 턴 시작에 강제 행동, 기술이 다 끝난 뒤 날뛰기가 끝났으면 혼란
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_turn';
  if position('rampm' in d) = 0 then
    a := $a$  -- 1) 교체 → 2) 회복약$a$;
    b := $b$  -- 0) 0088: 반동으로 쉬는 턴 · 날뛰는 턴에는 무엇을 골랐든 정해진 행동
  for u in 0 .. 3 loop
    m := public._bt_m(st, u);
    continue when m is null or (m ->> 'hp')::int <= 0 or acts -> (u / 2)::text -> (u % 2) is null;
    a := acts -> (u / 2)::text -> (u % 2);
    if coalesce((m ->> 'rch')::boolean, false) then
      if not coalesce(a, '{}'::jsonb) ? 'move' then acts := jsonb_set(acts, array[(u / 2)::text, (u % 2)::text], '{"move": 1}'); end if;
    elsif m ? 'rampm' then
      acts := jsonb_set(acts, array[(u / 2)::text, (u % 2)::text],
                jsonb_build_object('move', (m ->> 'rampm')::int) || case when coalesce(a, '{}'::jsonb) ? 'move' and a ? 'target' then jsonb_build_object('target', a -> 'target') else '{}'::jsonb end);
      n := coalesce((m ->> 'ramp')::int, 1) - 1;
      m := case when n <= 0 then (m - 'rampm' - 'ramp') || '{"rampend": true}' else jsonb_set(m, '{ramp}', to_jsonb(n)) end;
      st := public._bt_setm(st, u, m);
    end if;
  end loop;
$b$ || a;
    if position(a in d) = 0 then raise exception '_bt_turn: line 1 to patch not found'; end if;
    d := replace(d, a, b);
    a := $a$  -- 4) 턴 끝
$a$;
    b := $b$  -- 3-1) 0088: 날뛰기가 끝난 포켓몬은 지쳐서 혼란
  for u in 0 .. 3 loop
    m := public._bt_m(st, u);
    continue when m is null or not m ? 'rampend';
    m := m - 'rampend';
    if (m ->> 'hp')::int > 0 then
      nm := '@' || (u / 2) || (m ->> 'name');
      lg := lg || jsonb_build_object('m', public._bt_j(nm, '은', '는') || ' 날뛰다 지쳤다!');
      select * into m, lg, ok from public._bt_status(m, lg, false, 'cnf', nm, u, st, false);
    end if;
    st := public._bt_setm(st, u, m);
  end loop;

$b$ || a;
    if position(a in d) = 0 then raise exception '_bt_turn: line 4 to patch not found'; end if;
    execute replace(d, a, b);
  end if;
end $$;
