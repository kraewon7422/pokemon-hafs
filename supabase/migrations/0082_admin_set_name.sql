-- 0082: 운영자가 학생 이름을 고침 (오타 · 장난 이름). 별명 (nickname) 과는 다른 칸.
--  · admin_set_name(student_id, name) (운영자만): 앞뒤 공백 정리, 1~20자, 가입 때와 같은 규칙 (< > { } \ 금지) + 제어 문자 금지. events 에 기록.
create or replace function public.admin_set_name(p_student_id text, p_name text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.profiles; v text := btrim(regexp_replace(coalesce(p_name, ''), '\s+', ' ', 'g'));
begin
  perform public._assert_admin();
  if char_length(v) < 1 or char_length(v) > 20 or v ~ '[<>{}\\]' or v ~ '[[:cntrl:]]' then raise exception 'BAD_NAME'; end if;
  select * into p from public.profiles where student_id = p_student_id for update;
  if not found then raise exception 'NOT_FOUND'; end if;
  update public.profiles set name = v where user_id = p.user_id;
  insert into public.events (user_id, kind, data)
  values (auth.uid(), 'admin', jsonb_build_object('set_name', p_student_id, 'was', p.name, 'now', v));
  return jsonb_build_object('student_id', p_student_id, 'name', v, 'was', p.name);
end $$;

revoke all on function public.admin_set_name(text, text) from public, anon, authenticated;
grant execute on function public.admin_set_name(text, text) to authenticated;
