-- 0060 교장 · 교감 표시 빼기 (2026-12-13)
--   교장 · 교감 선생님께 허락을 받지 못해, 계열 35 (기라티나) · 36 (아르세우스) 를
--   '교감/교장 선생님' 대신 학교 수호 전설로 보여 줌. 포켓몬 · 잡은 기록은 그대로.
--   함수를 만들지 않으므로 권한 블록 없음. 여러 번 돌려도 안전.

update public.lines set teacher = '학교 그림자 전설' where id = 35 and teacher = '교감 선생님';
update public.lines set teacher = '학교 수호 전설'   where id = 36 and teacher = '교장 선생님';

update public.quizzes
   set question = replace(replace(question, '교장 선생님', '학교 수호 전설'), '교감 선생님', '학교 그림자 전설')
 where question ~ '교장 선생님|교감 선생님';

update public.raids
   set title = replace(replace(title, '교장 선생님 레이드', '아르세우스 레이드'), '교감 선생님 레이드', '기라티나 레이드')
 where title ~ '교장 선생님|교감 선생님';
