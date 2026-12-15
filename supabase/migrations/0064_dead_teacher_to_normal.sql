-- 0064 선생님이 정해지지 않은 (꺼진) 선생님 폼으로 잡은 포켓몬 → 같은 포켓몬의 일반 폼으로 (2026-12-15, 운영자 요청)
--   도감 '학교' 칸에 이름 없는 선생님 폼 (캐터피 · 구구 …) 이 섞여 보이던 것을 없앰. 레벨 · 기술 · 물건 · 반짝임 · 박스 자리는 그대로.
--   짝: 선생님 폼 계열 L (1~999) ↔ 일반 폼 계열 1000+L, 종 S ↔ 20000+S (0052 가 만든 복사본).
--   되돌리기용: backup.collection_dead_teacher_20261215 (바꾸기 전 행 전체, API 로는 안 보이는 schema).
create schema if not exists backup;
revoke all on schema backup from anon, authenticated;
create table if not exists backup.collection_dead_teacher_20261215 as
  select c.* from public.collection c join public.lines l on l.id = c.line_id where l.form_kind = 'teacher' and not l.active;

update public.collection c
   set line_id = 1000 + c.line_id, species_id = 20000 + c.species_id
  from public.lines l
 where l.id = c.line_id and l.form_kind = 'teacher' and not l.active
   and exists (select 1 from public.species n join public.lines nl on nl.id = n.line_id
               where n.id = 20000 + c.species_id and nl.id = 1000 + c.line_id and nl.form_kind = 'normal');
