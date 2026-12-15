-- 0063 도감 얼굴 그림 (선생님 폼): 사진 화질 선생님 얼굴 + 포켓몬 몸 (tools/teacher_portrait.py).
--   도감에서만 보임. 배틀 · 미니게임 · 트레이너 카드 · 잡기 장면 등은 원래 포켓몬 그림 (species.sprite).
--   portraits(): {종 번호: "그림|반짝이 그림"} — 동의 철회한 계열은 뺌 (sprite_overrides 와 같은 규칙).

alter table public.species add column if not exists portrait text;
alter table public.species add column if not exists portrait_shiny text;

create or replace function public.portraits() returns jsonb
language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_object_agg(s.id::text, s.portrait || coalesce('|' || s.portrait_shiny, '')), '{}'::jsonb)
  from public.species s join public.lines l on l.id = s.line_id
  where s.portrait is not null and not l.withdrawn
$$;
revoke all on function public.portraits() from public;
grant execute on function public.portraits() to anon, authenticated;

-- 선생님 폼 종의 '선생님 얼굴 도트 그림' (0060 무렵 올린 것, 경로 '<id>-t…png') → 원래 그림으로 (얼굴은 도감 그림에만)
update public.species s
   set sprite = case when s.id < 10000 then s.id || '-p.' || case when coalesce(s.dex, 0) <= 649 then 'gif' else 'png' end end,
       sprite_shiny = case when s.id < 10000 then s.id || '-ps.' || case when coalesce(s.dex, 0) <= 649 then 'gif' else 'png' end end
 where s.sprite ~ '^[0-9]+-t[0-9a-z]+\.png$';
