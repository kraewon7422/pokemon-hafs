-- 0061: 이름표 (form_label) 가 붙은 특별 계열도 "OO 쌤의 뮤츠" 처럼 보이게 (선생님 폼과 같은 꼴).
--   이름표는 운영자가 DB 에서 직접 넣음 (실명은 저장소에 두지 않음). 이름표 없는 특별 계열은 그대로 종 이름.
create or replace function public._sp_label(sp int) returns text
language sql stable security definer set search_path = '' as $$
  select case when l.form_kind in ('teacher', 'special') and coalesce(l.form_label, '') <> '' then l.form_label || '의 ' || s.name else s.name end
  from public.species s join public.lines l on l.id = s.line_id where s.id = sp
$$;
