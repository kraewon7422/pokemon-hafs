-- 0098: 자리만 잡아 둔 선생님 폼 ("국어 선생님 1" 처럼 실제 선생님이 배정되지 않은, 꺼져 있는 선생님 폼) 을 모두 지움.
--   학생이 이미 가진 그 폼의 포켓몬 · 받은 티켓 · 레이드 기록 등은 지우지 않고 같은 포켓몬의 일반 폼으로 옮김 (species.form_of).
--   지우는 줄은 모두 public._bak0098 (표 이름 + 줄 내용) 에 남겨 둠 — 되살릴 때 씀. 켜져 있는 (실제 선생님) 폼은 건드리지 않음.
create table if not exists public._bak0098 (tbl text not null, row jsonb not null, at timestamptz not null default now());
alter table public._bak0098 enable row level security;
revoke all on public._bak0098 from public, anon, authenticated;

do $$
declare users uuid[]; u uuid;
begin
  create temp table _t on commit drop as
    select l.id as line_id, (select n.line_id from public.species s join public.species n on n.id = s.form_of where s.line_id = l.id order by s.stage, s.id limit 1) as to_line
      from public.lines l where l.form_kind = 'teacher' and not l.active and l.teacher ~ '선생님( [0-9]+)?$';
  create temp table _s on commit drop as
    select s.id as sp, s.form_of as to_sp from public.species s where s.line_id in (select line_id from _t);
  if exists (select 1 from _t where to_line is null) or exists (select 1 from _s where to_sp is null) then raise exception '0098: a form without a normal counterpart'; end if;

  select array_agg(distinct user_id) into users from public.collection where line_id in (select line_id from _t);

  -- 되살리기용 사본
  insert into public._bak0098 (tbl, row) select 'lines', to_jsonb(x) from public.lines x where x.id in (select line_id from _t);
  insert into public._bak0098 (tbl, row) select 'species', to_jsonb(x) from public.species x where x.id in (select sp from _s);
  insert into public._bak0098 (tbl, row) select 'evolutions', to_jsonb(x) from public.evolutions x where x.from_species in (select sp from _s) or x.to_species in (select sp from _s);
  insert into public._bak0098 (tbl, row) select 'species_moves', to_jsonb(x) from public.species_moves x where x.species_id in (select sp from _s);
  insert into public._bak0098 (tbl, row) select 'learnset', to_jsonb(x) from public.learnset x where x.line_id in (select line_id from _t);
  insert into public._bak0098 (tbl, row) select 'quizzes', to_jsonb(x) from public.quizzes x where x.line_id in (select line_id from _t);
  insert into public._bak0098 (tbl, row) select 'quiz_attempts', to_jsonb(x) from public.quiz_attempts x where x.quiz_id in (select id from public.quizzes where line_id in (select line_id from _t));
  insert into public._bak0098 (tbl, row) select 'qr_rewards', to_jsonb(x) from public.qr_rewards x where x.line_id in (select line_id from _t);
  insert into public._bak0098 (tbl, row) select 'collection_moved', jsonb_build_object('id', x.id, 'line_id', x.line_id, 'species_id', x.species_id) from public.collection x where x.line_id in (select line_id from _t);
  insert into public._bak0098 (tbl, row) select 'tickets_moved', jsonb_build_object('id', x.id, 'fixed_species', x.fixed_species, 'result_species', x.result_species, 'disguised_as', x.disguised_as) from public.tickets x
    where x.fixed_species in (select sp from _s) or x.result_species in (select sp from _s) or x.disguised_as in (select sp from _s);
  insert into public._bak0098 (tbl, row) select 'raids_moved', jsonb_build_object('id', x.id, 'species_id', x.species_id) from public.raids x where x.species_id in (select sp from _s);

  -- 옮기기 (일반 폼으로)
  update public.collection c set species_id = coalesce((select to_sp from _s where sp = c.species_id), c.species_id), line_id = (select to_line from _t where line_id = c.line_id)
   where c.line_id in (select line_id from _t);
  update public.tickets k set fixed_species = (select to_sp from _s where sp = k.fixed_species) where k.fixed_species in (select sp from _s);
  update public.tickets k set result_species = (select to_sp from _s where sp = k.result_species) where k.result_species in (select sp from _s);
  update public.tickets k set disguised_as = (select to_sp from _s where sp = k.disguised_as) where k.disguised_as in (select sp from _s);
  update public.notices x set species_id = (select to_sp from _s where sp = x.species_id) where x.species_id in (select sp from _s);
  update public.raids x set species_id = (select to_sp from _s where sp = x.species_id) where x.species_id in (select sp from _s);
  update public.raid_encounters x set species_id = (select to_sp from _s where sp = x.species_id) where x.species_id in (select sp from _s);
  update public.raid_players x set line_id = (select to_line from _t where line_id = x.line_id) where x.line_id in (select line_id from _t);
  update public.profiles x set partner_line = (select to_line from _t where line_id = x.partner_line) where x.partner_line in (select line_id from _t);
  update public.trades x set line1 = (select to_line from _t where line_id = x.line1) where x.line1 in (select line_id from _t);
  update public.trades x set line2 = (select to_line from _t where line_id = x.line2) where x.line2 in (select line_id from _t);
  update public.gift_codes x set species_id = (select to_sp from _s where sp = x.species_id) where x.species_id in (select sp from _s);
  delete from public.trade_seen x where x.species_id in (select sp from _s) and exists (select 1 from public.trade_seen y where y.user_id = x.user_id and y.species_id = (select to_sp from _s where sp = x.species_id));
  update public.trade_seen x set species_id = (select to_sp from _s where sp = x.species_id) where x.species_id in (select sp from _s);

  -- 지우기
  delete from public.quiz_attempts where quiz_id in (select id from public.quizzes where line_id in (select line_id from _t));
  delete from public.quizzes where line_id in (select line_id from _t);
  delete from public.qr_rewards where line_id in (select line_id from _t);
  delete from public.learnset where line_id in (select line_id from _t);
  delete from public.evolutions where from_species in (select sp from _s) or to_species in (select sp from _s);
  delete from public.species_moves where species_id in (select sp from _s);
  delete from public.species where id in (select sp from _s);
  delete from public.lines where id in (select line_id from _t);

  -- 포켓몬이 옮겨진 사람들의 점수 · 도감 다시 계산
  if users is not null then
    foreach u in array users loop
      perform public._recompute(u);
      update public.profiles set quest_rows_cache = null where user_id = u;
    end loop;
  end if;
end $$;
