-- 0067 (2026-12-18, r68): 배틀 데이터를 실제 포켓몬 자료 (PokeAPI CSV, 모든 버전) 에 맞춤 + 기력의덩어리
--  1. 기술 효과 20개 바로잡기 (냉동빔 얼음 10% · 악의파동 풀죽음 20% · 플레어드라이브 화상 10% · 무릎차기 빗나가면 데미지 등)
--  2. 새 기술 5개 (실제로 배우는 기술이 게임에 없던 포켓몬용): 튀어오르기 · 잠재파워 · 카운터 · 미러코트 · 순간이동
--     엔진: 카운터/미러코트 = 이번 턴 받은 물리/특수 데미지 ×2 를 때린 상대에게, noop = 아무 일도 없음 (글만)
--  3. 기본 기술 중 그 포켓몬이 실제로 못 배우는 것 바꾸기 (같은 종류 → 없으면 실제로 배우는 다른 기술)
--  4. 기술 목록 (learnset) 에서 그 계열 누구도 실제로 못 배우는 줄 259개 지우기 (기술머신 227 · 레벨 32)
--     학생이 이미 배운 기술 (collection.learned) 은 그대로 남음. 학생 기록은 바꾸지 않음.
--  5. 기력의덩어리 (maxrevive, HP 전부로 되살림) 추가 + 기력의조각이 장소 QR · 배틀 · 연습 배틀에서 더 자주 나옴
--  특성은 바꾸지 않음: 7세대 (이 게임 범위 1~809) 기준으로 모두 맞음 (차이 10개는 8·9세대에서 바뀐 것).
--  되돌리기: backup.*_20261218 표에 바꾸기 전 내용이 있음.

create schema if not exists backup;
create table if not exists backup.moves_20261218 as select * from public.moves;
create table if not exists backup.species_moves_20261218 as select * from public.species_moves;
create table if not exists backup.learnset_20261218 as select * from public.learnset;
create table if not exists backup.items_20261218 as select * from public.items;

-- 1. 기술 효과
update public.moves set effect = '{"foe_status": "frz", "chance": 10}'::jsonb where id = 10 and name = '냉동펀치';
update public.moves set effect = '{"flinch": 30}'::jsonb where id = 11 and name = '고드름떨구기';
update public.moves set effect = '{"foe_status": "frz", "chance": 10}'::jsonb where id = 14 and name = '냉동빔';
update public.moves set effect = '{"foe_status": "frz", "chance": 10}'::jsonb where id = 15 and name = '눈보라';
update public.moves set effect = '{"flinch": 20}'::jsonb where id = 17 and name = '사념의박치기';
update public.moves set effect = '{"foe_status": "cnf", "chance": 10}'::jsonb where id = 19 and name = '염동력';
update public.moves set effect = '{"foe_status": "cnf", "chance": 10}'::jsonb where id = 20 and name = '환상빔';
update public.moves set effect = '{"flinch": 30}'::jsonb where id = 25 and name = '아이언헤드';
update public.moves set effect = '{"foe": {"acc": -1}, "chance": 30}'::jsonb where id = 27 and name = '미러샷';
update public.moves set effect = '{"recoil": 3, "foe_status": "brn", "chance": 10}'::jsonb where id = 33 and name = '플레어드라이브';
update public.moves set effect = '{"flinch": 30}'::jsonb where id = 47 and name = '스톤샤워';
update public.moves set effect = '{"flinch": 20}'::jsonb where id = 54 and name = '폭포오르기';
update public.moves set effect = '{"flinch": 20}'::jsonb where id = 66 and name = '악의파동';
update public.moves set effect = '{"flinch": 10}'::jsonb where id = 72 and name = '신통력';
update public.moves set effect = '{"flinch": 30}'::jsonb where id = 84 and name = '에어슬래시';
update public.moves set effect = '{"foe_status": "cnf", "chance": 30}'::jsonb where id = 86 and name = '폭풍';
update public.moves set effect = '{"hits": 5}'::jsonb where id = 102 and name = '스위프뺨치기';
update public.moves set effect = '{"crash": 50}'::jsonb where id = 202 and name = '무릎차기';
update public.moves set effect = '{"break_screen": true}'::jsonb where id = 201 and name = '깨뜨리다';
update public.moves set effect = '{"ignore_stg": true}'::jsonb where id = 69 and name = '성스러운칼';

-- 2. 새 기술
insert into public.moves (id, name, type, category, kind, power, accuracy, pp, priority, effect, description) values
 (404, '튀어오르기', '노말', 'status', 'status', 0, null, 40, 0, '{"noop": "하지만 아무 일도 일어나지 않았다!"}', '아무것도 하지 않고 그냥 퍼덕퍼덕 뛰어오른다.'),
 (405, '잠재파워', '노말', 'special', 'attack', 60, 100, 15, 0, '{}', '자신만의 숨은 힘으로 공격한다. (이 게임에서는 노말 타입)'),
 (406, '카운터', '격투', 'physical', 'attack', 0, null, 20, -5, '{"counter": "physical"}', '이번 턴에 받은 물리 공격의 데미지를 2배로 되돌려준다. 반드시 나중에 움직인다.'),
 (407, '미러코트', '에스퍼', 'special', 'attack', 0, null, 20, -5, '{"counter": "special"}', '이번 턴에 받은 특수 공격의 데미지를 2배로 되돌려준다. 반드시 나중에 움직인다.'),
 (408, '순간이동', '에스퍼', 'status', 'status', 0, null, 20, 0, '{"noop": "그러나 트레이너 배틀에서는 도망칠 수 없다!"}', '순간이동으로 도망치려 하지만 트레이너 배틀에서는 아무 소용이 없다.')
on conflict (id) do nothing;
select setval(pg_get_serial_sequence('public.moves', 'id'), (select max(id) from public.moves));   -- 직접 넣은 번호 뒤로

-- 엔진: 카운터 · 미러코트 · noop
do $patch$
declare d text := pg_get_functiondef('public._bt_move'::regproc); n0 int := length(d);
  a1 text := E'  else\n    ok := true;\n    -- 날씨 기술';
  a2 text := E'  -- 상대를 노리는 기술: 노린 자리가 비었으면 남은 상대로\n';
  a3 text := E'    if nh > 1 then lg := lg || jsonb_build_object(''m'', nhit || ''번 맞았다!''); end if;\n';
begin
  if position('''counter''' in d) > 0 then raise notice '0067: _bt_move already patched'; return; end if;
  if (length(d) - length(replace(d, a1, ''))) / length(a1) <> 1 or (length(d) - length(replace(d, a2, ''))) / length(a2) <> 1
     or (length(d) - length(replace(d, a3, ''))) / length(a3) <> 1 then raise exception '0067: _bt_move anchors not found'; end if;
  d := replace(d, a1, E'  else\n    ok := true;\n    if e ? ''noop'' then lg := lg || jsonb_build_object(''m'', e ->> ''noop''); end if;   -- 0067: 튀어오르기 · 순간이동\n    -- 날씨 기술');
  d := replace(d, a2, E'  -- 0067: 카운터 · 미러코트 = 이번 턴 나를 때린 상대에게 받은 데미지 ×2 (물리/특수가 맞아야 함)\n'
    || E'  if e ? ''counter'' then\n'
    || E'    if fl -> ''took'' ? u::text and fl -> ''took'' -> u::text ->> ''c'' = e ->> ''counter''\n'
    || E'       and (fl -> ''took'' -> u::text ->> ''by'')::int / 2 = o and public._bt_live(st, (fl -> ''took'' -> u::text ->> ''by'')::int) then\n'
    || E'      tu := (fl -> ''took'' -> u::text ->> ''by'')::int;\n'
    || E'      e := e || jsonb_build_object(''fixed'', greatest(1, 2 * (fl -> ''took'' -> u::text ->> ''v'')::int));\n'
    || E'    else\n'
    || E'      lg := lg || jsonb_build_object(''m'', ''그러나 실패했다!''); st := public._bt_setm(st, u, a); return;\n'
    || E'    end if;\n'
    || E'  end if;\n' || a2);
  d := replace(d, a3, a3 || E'    -- 0067: 이번 턴에 받은 데미지 (카운터 · 미러코트용)\n'
    || E'    if tot > 0 then fl := fl || jsonb_build_object(''took'', coalesce(fl -> ''took'', ''{}'') || jsonb_build_object(tu::text, jsonb_build_object(''c'', mv.category, ''v'', tot, ''by'', u))); end if;\n');
  execute d;
  raise notice '0067: _bt_move patched (% -> % chars)', n0, length(d);
end $patch$;

-- 3. 기본 기술 (도감 번호 + 지금 기술이 그 잘못된 기술일 때만 바꿈 → 선생님 · 갈래 복사본도 같이)
with f(dex, slot, old_id, new_id) as (values
 (63, 1, 20, 219), (374, 1, 242, 25), (374, 3, 114, 159), (11, 2, 112, 352), (209, 1, 70, 71), (88, 1, 208, 276), (14, 2, 112, 352),
 (202, 1, 18, 406), (202, 2, 112, 407), (202, 3, 114, 130), (202, 4, 141, 133), (360, 1, 16, 406), (360, 2, 112, 407), (360, 4, 141, 133),
 (568, 1, 208, 276), (610, 1, 109, 354), (665, 2, 112, 352), (665, 3, 114, 143), (658, 4, 231, 73),
 (10, 4, 141, 352), (13, 4, 141, 352), (265, 4, 141, 205), (401, 4, 141, 351), (415, 4, 141, 295), (602, 4, 141, 333), (664, 4, 141, 351),
 (771, 1, 182, 406), (771, 2, 112, 174))
update public.species_moves sm set move_id = f.new_id
  from public.species s, f where s.id = sm.species_id and s.dex = f.dex and sm.slot = f.slot and sm.move_id = f.old_id;
-- 실제 기술이 4개보다 적은 포켓몬: 통째로 다시 (잉어킹 · 안농 · 코스모그 · 코스모움)
with x(dex, moves) as (values (129, '{60,112,404}'::int[]), (201, '{405}'::int[]), (789, '{404,408}'::int[]), (790, '{408,135}'::int[]))
delete from public.species_moves sm using public.species s, x where s.id = sm.species_id and s.dex = x.dex;
insert into public.species_moves (species_id, slot, move_id)
  select s.id, u.o, u.m from public.species s
  join (values (129, '{60,112,404}'::int[]), (201, '{405}'::int[]), (789, '{404,408}'::int[]), (790, '{408,135}'::int[])) x(dex, moves) on x.dex = s.dex
  cross join lateral unnest(x.moves) with ordinality u(m, o);

-- 4. 그 계열 누구도 실제로 못 배우는 기술 목록 줄 (스피드스타 217 · 그림자분신 6 · 방어 4 · 레벨 32)
delete from public.learnset ls using (values (4,164,'tm'),(6,242,'level'),(6,114,'level'),(7,164,'tm'),(8,164,'tm'),(13,164,'tm'),(15,164,'tm'),(17,164,'tm'),(20,164,'tm'),(22,164,'tm'),(23,164,'tm'),(32,164,'tm'),(45,164,'tm'),(49,164,'tm'),(50,164,'tm'),(51,164,'tm'),(52,164,'tm'),(53,164,'tm'),(54,164,'tm'),(55,164,'tm'),(60,70,'level'),(60,164,'tm'),(61,164,'tm'),(66,164,'tm'),(67,208,'level'),(68,112,'level'),(69,164,'tm'),(71,164,'tm'),(73,112,'level'),(73,141,'level'),(73,16,'level'),(73,18,'level'),(73,114,'level'),(73,141,'tm'),(73,169,'tm'),(73,164,'tm'),(74,164,'tm'),(75,164,'tm'),(76,164,'tm'),(79,164,'tm'),(84,164,'tm'),(87,164,'tm'),(89,164,'tm'),(98,164,'tm'),(100,164,'tm'),(101,164,'tm'),(104,164,'tm'),(105,164,'tm'),(106,164,'tm'),(107,164,'tm'),(108,164,'tm'),(112,164,'tm'),(113,164,'tm'),(114,114,'level'),(114,164,'tm'),(115,164,'tm'),(116,141,'tm'),(116,169,'tm'),(116,164,'tm'),(120,164,'tm'),(121,164,'tm'),(125,164,'tm'),(126,164,'tm'),(127,164,'tm'),(129,164,'tm'),(131,164,'tm'),(133,164,'tm'),(139,112,'level'),(139,141,'level'),(139,18,'level'),(139,114,'level'),(139,141,'tm'),(139,169,'tm'),(139,164,'tm'),(142,164,'tm'),(145,164,'tm'),(146,164,'tm'),(149,164,'tm'),(150,164,'tm'),(154,164,'tm'),(158,164,'tm'),(160,164,'tm'),(161,164,'tm'),(169,164,'tm'),(178,164,'tm'),(180,164,'tm'),(181,164,'tm'),(184,164,'tm'),(186,164,'tm'),(187,164,'tm'),(194,164,'tm'),(196,164,'tm'),(197,164,'tm'),(198,164,'tm'),(209,164,'tm'),(210,164,'tm'),(214,164,'tm'),(216,164,'tm'),(218,164,'tm'),(221,164,'tm'),(223,164,'tm'),(224,164,'tm'),(225,164,'tm'),(233,164,'tm'),(237,164,'tm'),(239,164,'tm'),(240,164,'tm'),(246,164,'tm'),(247,164,'tm'),(253,164,'tm'),(254,164,'tm'),(257,164,'tm'),(258,164,'tm'),(259,164,'tm'),(260,164,'tm'),(261,164,'tm'),(262,164,'tm'),(268,164,'tm'),(275,164,'tm'),(276,164,'tm'),(283,164,'tm'),(285,164,'tm'),(286,164,'tm'),(288,164,'tm'),(289,164,'tm'),(290,164,'tm'),(292,164,'tm'),(294,164,'tm'),(295,164,'tm'),(296,164,'tm'),(297,164,'tm'),(298,164,'tm'),(299,164,'tm'),(300,164,'tm'),(302,164,'tm'),(304,164,'tm'),(305,164,'tm'),(306,164,'tm'),(307,164,'tm'),(309,164,'tm'),(310,164,'tm'),(312,164,'tm'),(318,164,'tm'),(320,164,'tm'),(321,164,'tm'),(322,164,'tm'),(323,164,'tm'),(324,164,'tm'),(325,164,'tm'),(326,164,'tm'),(327,109,'level'),(328,164,'tm'),(330,164,'tm'),(332,164,'tm'),(333,164,'tm'),(334,164,'tm'),(335,164,'tm'),(337,164,'tm'),(338,164,'tm'),(339,164,'tm'),(340,164,'tm'),(344,164,'tm'),(345,164,'tm'),(348,164,'tm'),(355,164,'tm'),(357,114,'level'),(360,164,'tm'),(361,164,'tm'),(362,164,'tm'),(364,164,'tm'),(365,164,'tm'),(367,164,'tm'),(368,164,'tm'),(369,164,'tm'),(371,164,'tm'),(372,164,'tm'),(376,164,'tm'),(377,164,'tm'),(379,164,'tm'),(380,164,'tm'),(381,164,'tm'),(386,164,'tm'),(389,164,'tm'),(395,164,'tm'),(396,164,'tm'),(397,164,'tm'),(398,164,'tm'),(399,164,'tm'),(400,164,'tm'),(402,164,'tm'),(406,164,'tm'),(408,164,'tm'),(409,112,'level'),(409,182,'level'),(409,164,'tm'),(412,164,'tm'),(413,164,'tm'),(415,164,'tm'),(416,164,'tm'),(418,164,'tm'),(419,164,'tm'),(421,164,'tm'),(422,169,'tm'),(422,164,'tm'),(423,164,'tm'),(424,112,'level'),(424,114,'level'),(426,164,'tm'),(427,164,'tm'),(429,164,'tm'),(430,164,'tm'),(431,164,'tm'),(432,164,'tm'),(441,231,'level'),(1004,164,'tm'),(1006,114,'level'),(1006,242,'level'),(1007,164,'tm'),(1008,164,'tm'),(1013,164,'tm'),(1015,164,'tm'),(1017,164,'tm'),(1020,164,'tm'),(1022,164,'tm'),(1023,164,'tm'),(1032,164,'tm'),(1045,164,'tm'),(1049,164,'tm'),(1050,164,'tm'),(1051,164,'tm'),(1052,164,'tm'),(1053,164,'tm'),(1054,164,'tm'),(1055,164,'tm'),(1060,70,'level'),(1060,164,'tm'),(1061,164,'tm'),(1066,164,'tm'),(1067,208,'level'),(1068,112,'level'),(1069,164,'tm'),(1071,164,'tm'),(1073,16,'level'),(1073,18,'level'),(1073,112,'level'),(1073,114,'level'),(1073,141,'level'),(1073,141,'tm'),(1073,164,'tm'),(1073,169,'tm'),(1074,164,'tm'),(1075,164,'tm'),(1076,164,'tm'),(1253,164,'tm'),(2004,164,'tm'),(2006,164,'tm'),(437,169,'tm'),(437,164,'tm'),(438,164,'tm')) b(line_id, move_id, how)
  where ls.line_id = b.line_id and ls.move_id = b.move_id and ls.how = b.how;

-- 5. 기력의덩어리 + 기력의조각이 더 자주
insert into public.items (key, name, pocket, description, effect, drops, move_id, sort)
select 'maxrevive', '기력의덩어리', 'med', '배틀 중에 쓰면 기절한 포켓몬이 HP를 모두 회복하고 되살아난다.', '{"revive": 100}',
       '{"place": 1.5, "battle": 1.5, "practice": 1}', null, sort from public.items where key = 'firstaid'
on conflict (key) do nothing;
update public.items set drops = drops || '{"place": 5, "battle": 4, "practice": 3}' where key = 'firstaid';
