-- 0077 (2026-12-21) QR: 선생님 포켓몬을 다 모을 때까지는 장소 QR 에서 야생 포켓몬이 나오지 않음
--  전: 2단계 해금 (지금은 unlock_all = true 라 모두) 이면 QR 의 wild_chance (40%) 가 야생 포켓몬.
--  후: 해금 + "QR 에서 나올 수 있는 선생님 포켓몬 가족을 모두 한 번씩 받음" 이어야 야생이 섞임. 그 전에는 그 QR 의 선생님 (없으면 아무 선생님).
--  사파리존 · 합스 시티 · 걸어서 만나는 야생은 그대로. 끄려면 settings.qr_teacher_first = false (운영자 → 축제 운영 → 해금 단계).
insert into public.settings (key, value) values ('qr_teacher_first', 'true'::jsonb) on conflict (key) do nothing;

create or replace function public._has_all_school(uid uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select not exists (
    select 1 from public.lines l
     where l.subject <> '야생' and l.active and not l.withdrawn and not l.secret and not l.mythic and not l.bonus and not l.ultra
       and l.rarity <> 'legendary' and l.legend_src is null
       and exists (select 1 from public.species s where s.line_id = l.id and s.stage = 1)
       and l.id not in (select v::int from jsonb_each_text(case when jsonb_typeof(public._setting('dex_rewards')) = 'object'
                                                                then public._setting('dex_rewards') else '{}'::jsonb end) x(k, v)
                         where v ~ '^[0-9]+$')
       and not exists (select 1 from public.collection c where c.user_id = uid and c.line_id = l.id))
$$;

create or replace function public._draw_line(q text, uid uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare v int;
begin
  if uid is null or (public._unlocked(uid)
       and (coalesce((public._setting('qr_teacher_first') #>> '{}')::boolean, true) is false or public._has_all_school(uid))) then
    return public._draw_line(q);
  end if;
  select r.line_id into v from public.qr_rewards r join public.lines l on l.id = r.line_id
   where r.qr_id = q and l.active and not l.withdrawn and not l.ultra
   order by -ln(1 - random()) / r.weight limit 1;
  if v is null then v := public._school_line(); end if;
  return v;
end $$;

revoke all on function public._has_all_school(uuid), public._draw_line(text, uuid) from public, anon, authenticated;
