-- 0071 합스 시티 3차: 트레이너 자리 · 팀 (2026-12-20)
--   · 도시 길 위의 트레이너 7명은 모래사장 · 사파리존으로 옮김 (자리와 이름은 web/js/city.js — 여기는 팀 · 레벨 · 보상만)
--   · 관장이 아닌 트레이너는 포켓몬 2~4마리 (체육관 안: 2 · 3 · 3~4 / 야외: 2~4). 야돈 애호가만 일부러 야돈 6마리
--   · 새 트레이너 7명 (모래사장 1 · 사파리존 6). 표 구조 · 함수는 그대로 (0068 · 0070)
-- 되돌리기: 아래 새 id 7줄을 지우고 (city_wins · city_battles 의 그 npc 줄 먼저) 팀을 0070 값으로 되돌리면 됨.

-- 체육관 안 트레이너: t = 2마리 (그대로), u = 3마리, v = 3마리 (1~4번) · 4마리 (5~8번)
update public.city_npcs n set team = v.team
  from (values
    ('gym1u', '{260,395,55}'::int[]),  ('gym1v', '{121,171,73}'::int[]),
    ('gym2u', '{448,652,106}'::int[]), ('gym2v', '{68,297,107}'::int[]),
    ('gym3u', '{724,781,93}'::int[]),  ('gym3v', '{94,426,200}'::int[]),
    ('gym4u', '{655,257,136}'::int[]), ('gym4v', '{38,78,59}'::int[]),
    ('gym5u', '{652,724,45}'::int[]),  ('gym5v', '{3,547,71,182}'::int[]),
    ('gym6u', '{604,738,82}'::int[]),  ('gym6v', '{26,181,101,135}'::int[]),
    ('gym7u', '{303,547,40}'::int[]),  ('gym7v', '{685,683,176,36}'::int[]),
    ('gym8u', '{230,784,148}'::int[]), ('gym8v', '{149,334,373,445}'::int[])
  ) as v(id, team)
  where n.id = v.id;

-- 야외 트레이너 (있던 7명은 팀 · 레벨을 새 자리에 맞게, 새 7명은 추가)
insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('trainer1', 'trainer', '{395,9,230}',        43, 'ointment', 1),   -- 항구 모래사장 · 물놀이 소년
  ('trainer2', 'trainer', '{130,119}',          45, 'bandage',  3),   -- 항구 모래사장 · 낚시꾼
  ('tbeach3',  'trainer', '{99,91}',            44, 'bandage',  2),   -- 항구 모래사장 · 모래성 장인
  ('trainer3', 'trainer', '{12,15,123,127}',    40, 'bandage',  2),   -- 사파리존 · 곤충채집 소년
  ('trainer4', 'trainer', '{25,39,133}',        42, 'energy',   1),   -- 사파리존 · 소풍 온 소녀
  ('trainer5', 'trainer', '{6,65,94,130}',      50, 'ointment', 2),   -- 사파리존 · 엘리트 트레이너
  ('yadon',    'trainer', '{79,79,79,79,79,79}', 45, 'firstaid', 1),  -- 사파리존 연못가 · 야돈 애호가 (야돈 6마리)
  ('trainer6', 'trainer', '{121,73,131}',       46, 'iv',       1),   -- 해변 · 수영 선수
  ('trainer7', 'trainer', '{68,62}',            48, 'mint',     1),   -- 해변 바닷길 · 뱃사람
  ('tflower',  'trainer', '{45,182,71}',        47, 'energy',   1),   -- 꽃의 섬 · 꽃집 아가씨
  ('tdesert',  'trainer', '{28,105,76}',        49, 'ointment', 1),   -- 모래바람 지대 · 유적 탐험가
  ('tsnow',    'trainer', '{87,131}',           50, 'firstaid', 1),   -- 설원 · 스키 선수
  ('tlava',    'trainer', '{59,78,126,38}',     52, 'ointment', 2),   -- 용암 지대 · 불꽃 곡예사
  ('tsky',     'trainer', '{18,22,142}',        54, 'firstaid', 1)    -- 하늘 언덕 · 새 조련사
on conflict (id) do update set kind = excluded.kind, team = excluded.team, lv = excluded.lv, reward = excluded.reward, qty = excluded.qty;

-- 확인: 모든 팀의 도감 번호가 실제로 있는지 (없으면 여기서 멈춤)
do $$
declare bad text;
begin
  select string_agg(n.id || ':' || u.d, ', ') into bad
    from public.city_npcs n, unnest(n.team) u(d)
   where not exists (select 1 from public.species s where s.dex = u.d and s.form_of is null);
  if bad is not null then raise exception 'city_npcs team has unknown dex: %', bad; end if;
  select string_agg(n.id, ', ') into bad from public.city_npcs n
   where n.kind = 'trainer' and n.id <> 'yadon' and cardinality(n.team) not between 2 and 4;
  if bad is not null then raise exception 'trainer team size out of 2..4: %', bad; end if;
end $$;
