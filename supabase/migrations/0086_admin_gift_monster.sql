-- 0086: 운영자가 학생에게 포켓몬을 직접 줄 때 레벨 · 반짝이는 색 · 메시지를 정할 수 있게 (선물용).
--  · admin_gift_monster(student_id, line, stage, level, shiny, message): 예전 admin_grant_monster 와 같되
--    레벨 1~100 (비우면 5), shiny 면 반짝이는 색, message 가 있으면 학생 앱에 "선물이 도착했다!" 알림 (전체 화면) 으로 그 글이 뜸.
create or replace function public.admin_gift_monster(p_student_id text, p_line integer, p_stage integer default 1,
  p_level integer default null, p_shiny boolean default false, p_message text default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare uid uuid; top int; c public.collection; msg text := nullif(btrim(regexp_replace(coalesce(p_message, ''), '\s+', ' ', 'g')), '');
  lv int := least(100, greatest(1, coalesce(p_level, 5)));
begin
  perform public._assert_admin();
  if msg is not null and (char_length(msg) > 100 or msg ~ '[<>{}\\]') then raise exception 'BAD_TEXT'; end if;
  select user_id into uid from public.profiles where student_id = p_student_id for update;
  if uid is null then raise exception 'NO_STUDENT'; end if;
  select max_stage into top from public.lines where id = p_line;
  if top is null then raise exception 'NO_LINE'; end if;
  c := public._mon_new(uid, p_line, least(greatest(p_stage, 1), top), lv);
  if coalesce(p_shiny, false) then
    update public.collection set shiny = true, shiny_on = true, updated_at = now() where id = c.id returning * into c;
  end if;
  perform public._recompute(uid);
  if msg is not null then
    perform public._notice(uid, 'gift', c.species_id, '선물이 도착했다!', msg, jsonb_build_object('shiny', coalesce(p_shiny, false), 'from_admin', true));
  end if;
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin',
    jsonb_build_object('grant', p_student_id, 'line', p_line, 'stage', p_stage, 'mon', c.id, 'level', lv, 'shiny', coalesce(p_shiny, false), 'message', msg));
  return jsonb_build_object('ok', true, 'mon', c.id, 'species_id', c.species_id, 'level', c.level, 'shiny', c.shiny);
end $$;
revoke all on function public.admin_gift_monster(text, integer, integer, integer, boolean, text) from public, anon, authenticated;
grant execute on function public.admin_gift_monster(text, integer, integer, integer, boolean, text) to authenticated;
