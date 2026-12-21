-- 0081 (2026-12-21)
--  1) 핀을 지워도 예전 위치를 기억: qr_points.last_x / last_y (핀이 있는 동안에는 지금 위치와 같고, 지우면 지우기 직전 위치가 남음)
--  2) "장소 QR 모두 찍기" 전설 조건 (qr_all): 지도에 핀이 찍힌 장소가 0곳이면 0/0 = 달성으로 계산돼 티켓이 나가던 문제.
--     세는 장소 = 고정 QR · 활성 · 지도에 표시 · 핀 위치 있음. 0곳이면 달성 불가 (cur = -1).
alter table public.qr_points add column if not exists last_x real, add column if not exists last_y real;

create or replace function public._qr_keep_pin() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.map_x is not null and new.map_y is not null then
    new.last_x := new.map_x; new.last_y := new.map_y;
  elsif tg_op = 'UPDATE' and old.map_x is not null and old.map_y is not null then
    new.last_x := old.map_x; new.last_y := old.map_y;
  end if;
  return new;
end $$;
revoke all on function public._qr_keep_pin() from public, anon, authenticated;
drop trigger if exists qr_keep_pin on public.qr_points;
create trigger qr_keep_pin before insert or update of map_x, map_y on public.qr_points
  for each row execute function public._qr_keep_pin();

update public.qr_points set last_x = map_x, last_y = map_y where map_x is not null and map_y is not null and last_x is null;
-- 2026-12-21 에 한꺼번에 비운 24곳의 예전 위치 (그때 백업한 값). 그 뒤에 다시 찍은 곳은 건드리지 않음
update public.qr_points q set last_x = v.x, last_y = v.y
  from (values ('A01',0.572,0.489),('A02',0.572,0.538),('A03',0.676,0.33),('A04',0.624,0.379),('A05',0.764,0.374),('A06',0.795,0.538),
               ('A07',0.79,0.483),('A08',0.785,0.422),('A09',0.676,0.471),('A10',0.39,0.235),('A11',0.52,0.278),('A12',0.541,0.367),
               ('A13',0.457,0.373),('A14',0.088,0.183),('A15',0.255,0.153),('A16',0.296,0.263),('A17',0.658,0.823),('A18',0.79,0.722),
               ('A19',0.4,0.398),('A20',0.234,0.477),('A21',0.634,0.59),('A22',0.904,0.367),('A23',0.489,0.52),('A24',0.395,0.44)) v(id, x, y)
 where q.id = v.id and q.last_x is null;

-- 조건 계산 함수 4개: 지금 정의에서 해당 줄만 바꿈 (다른 조건은 그대로). 바꿀 줄이 없으면 멈춤
do $$
declare
  f text; r record; d text; n int;
begin
  create temp table _r0081 (o serial, fn text, a text, b text) on commit drop;
  insert into _r0081 (fn, a, b) values
    ('_quest_need', $a$where kind = 'static' and visible_on_map and active)$a$,
                    $b$where kind = 'static' and visible_on_map and active and map_x is not null and map_y is not null)$b$),
    ('_quest_cur',  $a$when 'qr_all' then (select count(distinct t.qr_id)::int from$a$,
                    $b$when 'qr_all' then case when public._quest_need(q) = 0 then -1 else (select count(distinct t.qr_id)::int from$b$),
    ('_quest_cur',  $a$and q2.kind = 'static' and q2.visible_on_map and q2.active)$a$,
                    $b$and q2.kind = 'static' and q2.visible_on_map and q2.active and q2.map_x is not null and q2.map_y is not null) end$b$),
    ('_quest_text', $a$'prog', '찍은 장소 ' || least(cur, need) || '/' || need)$a$,
                    $b$'prog', case when need = 0 then '아직 지도에 장소가 없어요' else '찍은 장소 ' || least(cur, need) || '/' || need end)$b$),
    ('_quest_fp',   $a$(select count(*) from public.trade_seen where user_id = uid))$a$,
                    $b$(select count(*) from public.trade_seen where user_id = uid),
    (select count(*) || ':' || coalesce(sum(hashtext(id)), 0) from public.qr_points where kind = 'static' and visible_on_map and active and map_x is not null and map_y is not null))$b$);
  for f in select distinct fn from _r0081 loop
    select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = f;
    n := 0;
    for r in select * from _r0081 where fn = f order by o loop
      if position(r.b in d) > 0 then continue; end if;             -- 이미 적용됨
      if position(r.a in d) = 0 then raise exception '0081: % 에서 바꿀 줄을 못 찾음', f; end if;
      d := replace(d, r.a, r.b); n := n + 1;
    end loop;
    if n > 0 then execute d; end if;                               -- 함수 하나의 바꿈을 다 한 뒤 한 번에
  end loop;
end $$;

-- 조건 표 캐시 비우기 (다음 동기화 때 새 계산으로 다시 만듦)
update public.profiles set quest_rows_cache = null where quest_rows_cache is not null;
