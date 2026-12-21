-- 0084: 이미 만든 소포의 제한 고치기 (최대 받는 사람 수 · 시작 · 끝). null / 0 = 제한 없음. 세 값을 한꺼번에 저장.
create or replace function public.admin_edit_gift(p_id bigint, p_max integer, p_starts timestamptz, p_ends timestamptz) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public._assert_admin();
  if p_starts is not null and p_ends is not null and p_ends <= p_starts then raise exception 'BAD_RANGE'; end if;
  update public.gift_codes set max_claims = nullif(greatest(coalesce(p_max, 0), 0), 0), starts_at = p_starts, ends_at = p_ends where id = p_id;
  if not found then raise exception 'NOT_FOUND'; end if;
  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.admin_edit_gift(bigint, integer, timestamptz, timestamptz) from public, anon, authenticated;
grant execute on function public.admin_edit_gift(bigint, integer, timestamptz, timestamptz) to authenticated;
