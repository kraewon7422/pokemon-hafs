-- 0079 (2026-12-21) 야외 트레이너 10명 추가 (사막 3 · 설원 2 · 화산 2 · 해변 3) + 운영자: QR 삭제
--  team = 전국도감 번호 (city_battle_start 가 종으로 바꿈). 자리 · 이름 · 대사는 web/js/city.js
insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('tdesert2', 'trainer', '{331,328}',         46, 'bandage',  2),   -- 사막 · 사막 여행자
  ('tdesert3', 'trainer', '{139,141,142}',     50, 'energy',   1),   -- 사막 · 고고학자
  ('tdesert4', 'trainer', '{450,553,330,332}', 51, 'ointment', 2),   -- 사막 · 오아시스 지킴이
  ('tsnow2',   'trainer', '{583,362,221}',     48, 'ointment', 1),   -- 설원 · 눈사람 장인
  ('tsnow3',   'trainer', '{460,471,365,614}', 52, 'firstaid', 1),   -- 설원 · 스노보더
  ('tlava2',   'trainer', '{324,323}',         50, 'ointment', 1),   -- 화산 · 대장장이
  ('tlava3',   'trainer', '{219,609,555}',     53, 'firstaid', 1),   -- 화산 · 화산 연구원
  ('tbeach4',  'trainer', '{7,54}',            44, 'bandage',  2),   -- 해변 · 튜브 소년
  ('tbeach5',  'trainer', '{129,129,130}',     46, 'energy',   1),   -- 바닷길 · 낚시꾼 (잉어킹 · 잉어킹 · 갸라도스)
  ('tbeach6',  'trainer', '{319,226,171,121}', 49, 'ointment', 2)    -- 바닷길 · 서퍼
on conflict (id) do update set kind = excluded.kind, team = excluded.team, lv = excluded.lv, reward = excluded.reward, qty = excluded.qty;

-- 운영자: 잘못 만든 QR 삭제. 학생이 한 번이라도 찍은 QR · 게임이 내부에서 쓰는 QR 은 지우지 않음 (티켓 · 도감 기록이 함께 지워지므로 → 비활성화로)
create or replace function public.admin_delete_qr(p_id text, p_confirm text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare n int;
begin
  perform public._assert_admin();
  if p_confirm is distinct from p_id then raise exception 'CONFIRM_MISMATCH'; end if;
  if not exists (select 1 from public.qr_points where id = p_id) then raise exception 'BAD_QR'; end if;
  select count(*) into n from public.tickets where qr_id = p_id;
  if n > 0 then return jsonb_build_object('ok', false, 'why', 'used', 'tickets', n); end if;
  -- 게임이 내부에서 쓰는 QR (SAFARI · WILD · RAID · EGG …) = 함수 안에 그 이름이 글자 그대로 나옴 → 지우지 않음
  if exists (select 1 from pg_catalog.pg_proc p join pg_catalog.pg_namespace ns on ns.oid = p.pronamespace
              where ns.nspname = 'public' and p.proname <> 'admin_delete_qr' and position('''' || p_id || '''' in p.prosrc) > 0) then
    return jsonb_build_object('ok', false, 'why', 'system');
  end if;
  delete from public.qr_points where id = p_id;          -- qr_secrets · qr_rewards 는 함께 지워짐
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('delete_qr', p_id));
  return jsonb_build_object('ok', true);
end $$;

revoke all on function public.admin_delete_qr(text, text) from public, anon, authenticated;
grant execute on function public.admin_delete_qr(text, text) to authenticated;
