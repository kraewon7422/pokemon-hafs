-- 0103: 점수 표기를 누적으로. 랭킹 · 내 점수 = 전체 점수 (어제 + 오늘), 옆에 회색으로 '어제 N점' (score_prev).
--   _sc 는 이제 전체 점수를 그대로 돌려줌 (순위도 전체 점수 기준). _sc_prev (나눈 뒤의 첫날 점수) 는 그대로.
--   카드 점수 (운영자 화면 계산) = 어제 점수 ÷ 2 + (전체 − 어제) − 75 × 준 카드
create or replace function public._sc(score integer, d1 integer) returns integer
language sql stable security definer set search_path = '' as $$
  select coalesce(score, 0)
$$;
revoke all on function public._sc(integer, integer) from public, anon, authenticated;
