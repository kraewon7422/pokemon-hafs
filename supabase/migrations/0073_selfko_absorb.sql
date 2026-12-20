-- 0073 대폭발 보완 (2026-12-21): 상대의 특성 (불가사의부적 등) 이 기술을 막았을 때도 쓴 포켓몬은 쓰러짐.
--   0072 는 빗나감 · 방어 · 타입 무효 · 명중 때만 처리했음. 특성으로 막히는 길에도 _bt_crash 를 한 줄 끼움
--   (끼울 자리가 정확히 한 군데가 아니면 멈춤 · 이미 끼워져 있으면 건너뜀).
do $$
declare src text; anchor text; mark text := '-- 0073'; n int;
begin
  select pg_get_functiondef(p.oid) into src from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_move';
  if position(mark in src) = 0 then
    anchor := '      st := public._bt_setm(public._bt_setm(st, tu, d), u, a); return;';
    n := (length(src) - length(replace(src, anchor, ''))) / length(anchor);
    if n <> 1 then raise exception '0073: _bt_move anchor count %', n; end if;
    execute replace(src, anchor, '      select * into a, lg from public._bt_crash(a, lg, e, u, aw);   ' || mark || ': 특성으로 막혀도 대폭발 · 점프킥의 대가는 치름' || chr(10) || anchor);
  end if;
  if position(mark in (select pg_get_functiondef(p.oid) from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_move')) = 0 then raise exception '0073: not patched'; end if;
end $$;

revoke all on function public._bt_move(jsonb, jsonb, jsonb, int, int, int) from public, anon, authenticated;
