-- 0102: 부스에서 이미 준 포켓몬 카드 기록. 학생마다 profiles.cards_given (장).
--   카드용 계산 점수 = (첫날 점수 ÷ 2 + 오늘 점수) − 75 × cards_given. 원래 점수 · 랭킹은 건드리지 않음 (운영자 화면 계산에만 씀)
alter table public.profiles add column if not exists cards_given integer not null default 0;

create or replace function public.admin_card_state(p_student_id text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare p public.profiles;
begin
  perform public._assert_admin();
  select * into p from public.profiles where student_id = p_student_id;
  if not found then raise exception 'NOT_FOUND'; end if;
  return jsonb_build_object('student_id', p.student_id, 'score', public._sc(p.score, p.score_d1), 'score_prev', public._sc_prev(p.score_d1), 'cards_given', p.cards_given);
end $$;

create or replace function public.admin_add_cards(p_student_id text, p_delta integer) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare p public.profiles; n int;
begin
  perform public._assert_admin();
  if p_delta is null or p_delta = 0 or abs(p_delta) > 50 then raise exception 'BAD_AMOUNT'; end if;
  select * into p from public.profiles where student_id = p_student_id for update;
  if not found then raise exception 'NOT_FOUND'; end if;
  n := greatest(0, p.cards_given + p_delta);
  update public.profiles set cards_given = n where user_id = p.user_id;
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('cards_given', p_student_id, 'was', p.cards_given, 'now', n));
  return public.admin_card_state(p_student_id);
end $$;

revoke all on function public.admin_card_state(text) from public, anon, authenticated;
revoke all on function public.admin_add_cards(text, integer) from public, anon, authenticated;
grant execute on function public.admin_card_state(text) to authenticated;
grant execute on function public.admin_add_cards(text, integer) to authenticated;

do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = 'admin_export_ranking';
  a := $a$'dex', p.dex_count, 'in_ranking'$a$;
  b := $b$'cards_given', p.cards_given, 'dex', p.dex_count, 'in_ranking'$b$;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0102: admin_export_ranking line not found'; end if;
  execute replace(d, a, b);
end $$;
