-- 0109: 포켓몬센터 안 간호사 — 말을 걸면 5분에 한 번 약 하나 (상처약 50% · 고급상처약 30% · 기력의조각 20%).
--   뽑기 · 시간 판정 = 모두 서버. 한 사람 한 줄 (마지막으로 받은 시각) 을 잠근 채 판정 → 빠르게 여러 번 눌러도 한 번만.
create table if not exists public.city_nurse (
  user_id uuid primary key references public.profiles(user_id) on delete cascade,
  last_at timestamptz not null,
  n int not null default 1
);
alter table public.city_nurse enable row level security;       -- 정책 없음 = 함수로만

create or replace function public.city_nurse()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); last timestamptz; r float8; k text; wait int;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  perform public._assert_open();
  insert into public.city_nurse (user_id, last_at, n) values (uid, '-infinity', 0) on conflict do nothing;
  select last_at into last from public.city_nurse where user_id = uid for update;
  if now() < last + interval '5 minutes' then
    wait := ceil(extract(epoch from (last + interval '5 minutes' - now())))::int;
    return jsonb_build_object('ok', false, 'wait_s', greatest(1, wait));
  end if;
  r := random();
  k := case when r < 0.5 then 'bandage' when r < 0.8 then 'ointment' else 'firstaid' end;
  update public.city_nurse set last_at = now(), n = n + 1 where user_id = uid;
  perform public._give_item(uid, k, 1, 'city:nurse');
  return jsonb_build_object('ok', true, 'item', k, 'qty', 1, 'item_name', (select name from public.items where key = k), 'wait_s', 300);
end $$;

revoke all on function public.city_nurse() from public, anon, authenticated;
grant execute on function public.city_nurse() to authenticated;
