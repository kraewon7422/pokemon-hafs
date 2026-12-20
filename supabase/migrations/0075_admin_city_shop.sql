-- 0075 (2026-12-21) 운영자: 합스 시티 시장 값 보기 · 바꾸기 (성장·보상 탭의 "합스 시티 시장" 카드)
create or replace function public.admin_city_shop() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  return coalesce((select jsonb_agg(jsonb_build_object('npc', s.npc, 'item', s.item, 'name', i.name, 'price', s.price, 'sort', s.sort,
                                   'sold', (select coalesce(sum(b.qty), 0) from public.city_buys b where b.npc = s.npc and b.item = s.item))
                                   order by s.npc, s.sort, s.item)
                     from public.city_shop s join public.items i on i.key = s.item), '[]'::jsonb);
end $$;

create or replace function public.admin_set_city_price(p_npc text, p_item text, p_price int) returns int
language plpgsql security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  if p_price is null or p_price < 1 or p_price > 9999 then raise exception 'BAD_PRICE'; end if;
  update public.city_shop set price = p_price where npc = p_npc and item = p_item;
  if not found then raise exception 'BAD_ITEM'; end if;
  insert into public.events (user_id, kind, data) values (auth.uid(), 'admin', jsonb_build_object('city_price', p_npc || '/' || p_item, 'price', p_price));
  return p_price;
end $$;

revoke all on function public.admin_city_shop(), public.admin_set_city_price(text, text, int) from public, anon, authenticated;
grant execute on function public.admin_city_shop(), public.admin_set_city_price(text, text, int) to authenticated;
