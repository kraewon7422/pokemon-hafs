-- 0107: 레이드 막타가 끝나지 않던 문제 (체력 0 근처에서 계속 진행).
--   raid_attack 은 "내 참가 줄 → 레이드 줄" 순서로 잠그고, 막타의 _raid_finish 는 "레이드 줄을 쥔 채 모든 참가 줄" 을 잠금
--   → 여럿이 동시에 탭하면 서로 기다리다 deadlock → 막타가 취소됨 (참가자가 많을수록 계속 반복).
--   고침: raid_attack 이 레이드 줄을 먼저 잠금 (한 레이드의 공격이 차례로 처리됨).
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = 'raid_attack';
  a := $a$  select * into p from public.raid_players where raid_id = p_raid and user_id = uid for update;$a$;
  b := $b$  perform 1 from public.raids where id = p_raid for update;   -- 0107: 레이드 줄을 먼저 잠금 (막타가 서로 엉켜 끝나지 않던 문제)
  select * into p from public.raid_players where raid_id = p_raid and user_id = uid for update;$b$;
  if position('0107' in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0107: raid_attack line not found'; end if;
  execute replace(d, a, b);
end $$;
