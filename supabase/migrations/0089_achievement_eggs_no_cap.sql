-- 0089: 도전과제 보상 알은 알 주머니가 꽉 차 있어도 받는다 (EGG_FULL 로 보상이 막히지 않게).
--   그 밖의 알 (QR · 걸음 등) 은 지금처럼 egg_hold_max 개까지만.
create or replace function public._egg_new(uid uuid, p_tier text, p_src text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare n int; e public.mon_eggs;
begin
  select count(*) into n from public.mon_eggs where user_id = uid and hatched_at is null;
  if p_src is distinct from 'achievement' and n >= coalesce((public._setting('egg_hold_max'))::int, 9) then return null; end if;
  insert into public.mon_eggs (user_id, tier, need, source) values (uid, p_tier, public._egg_need(p_tier), p_src) returning * into e;
  insert into public.item_log (user_id, item, qty, why) values (uid, '_egg_' || p_tier, 1, p_src);
  return jsonb_build_object('id', e.id, 'tier', e.tier);
end $$;
revoke all on function public._egg_new(uuid, text, text) from public, anon, authenticated;
