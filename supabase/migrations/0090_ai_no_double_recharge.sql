-- 0090: 컴퓨터 상대 (전설 · 체육관 관장 · 트레이너 · 연습) 는 반동 기술 (파괴광선 · 기가임팩트 …) 을 두 턴 연속으로 쓰지 않는다.
--   반동은 맞혔을 때만 생겨서 (원작과 같음), 방어로 막히거나 빗나가면 다음 턴에 또 쓸 수 있었음.
--   _bt_turn 맨 앞: 컴퓨터 쪽 (sides[1].uid 가 없음) 이 지난 턴에 반동 기술을 골랐으면 (mon.rcl) 이번엔 다른 기술로 바꾼다.
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_turn';
  if position('rcl' in d) > 0 then return; end if;
  a := $a$  -- 1) 교체 → 2) 회복약$a$;
  b := $b$  -- 0-1) 0090: 컴퓨터 상대는 반동 기술을 두 턴 연속으로 고르지 않음
  for u in 2 .. 3 loop
    continue when st -> 'sides' -> 1 ->> 'uid' is not null;
    m := public._bt_m(st, u); a := acts -> '1' -> (u % 2);
    continue when m is null or (m ->> 'hp')::int <= 0;
    if coalesce((m ->> 'rch')::boolean, false) then   -- 반동으로 쉬는 턴 = 연속이 끊김
      if m ? 'rcl' then st := public._bt_setm(st, u, m - 'rcl'); end if;
      continue;
    end if;
    continue when a is null or jsonb_typeof(a) <> 'object' or not a ? 'move' or m ? 'rampm';
    n := (a ->> 'move')::int;
    if coalesce((m ->> 'rcl')::boolean, false)
       and exists (select 1 from public.moves where id = (m -> 'moves' -> (n - 1) ->> 'id')::int and effect ? 'recharge') then
      q := null;
      select z.o into q from (
        select y.o::int as o, mv.kind, mv.power from jsonb_array_elements(m -> 'moves') with ordinality y(x, o)
          join public.moves mv on mv.id = (y.x ->> 'id')::int
         where y.o <> n and (y.x ->> 'pp')::int > 0 and not mv.effect ? 'recharge' and not mv.effect ? 'protect'
         order by (mv.kind = 'attack') desc, mv.power desc nulls last limit 1) z;
      if q is not null then acts := jsonb_set(acts, array['1', (u % 2)::text], (a - 'move') || jsonb_build_object('move', q)); n := q; end if;
    end if;
    m := m || jsonb_build_object('rcl', exists (select 1 from public.moves where id = (m -> 'moves' -> (n - 1) ->> 'id')::int and effect ? 'recharge'));
    st := public._bt_setm(st, u, m);
  end loop;
$b$ || a;
  if position(a in d) = 0 then raise exception '_bt_turn: line to patch not found'; end if;
  execute replace(d, a, b);
end $$;
