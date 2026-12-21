-- 0095: 사파리존 서쪽 구석의 메타몽 마니아 (메타몽 6마리 · 보라색 옷). 야돈 애호가와 짝.
insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('ditto', 'trainer', '{132,132,132,132,132,132}', 45, 'candy', 1)
on conflict (id) do update set kind = excluded.kind, team = excluded.team, lv = excluded.lv, reward = excluded.reward, qty = excluded.qty;
