-- 0091: 2 대 2 배틀의 광역 기술 (원작의 대상 그대로)
--   effect.spread = 'foes' : 상대 두 마리 모두        (스톤샤워 · 열풍 · 눈보라 · 매지컬샤인 · 울음소리 …)
--   effect.spread = 'all'  : 원작에서는 내 옆 포켓몬도 맞는 기술 (지진 · 파도타기 · 방전 · 대폭발 …).
--                            지금 엔진 (_bt_move) 은 같은 편을 대상으로 삼지 못해서 이것도 상대 두 마리만 맞힘 (표시만 남겨 둠)
--   1 대 1 이거나 맞을 포켓몬이 하나뿐이면 지금과 같음. PP 는 한 번만 줄고, 기술 이름도 한 번만 나옴.
--   (원작의 '광역이면 위력 0.75배' 는 넣지 않음)
update public.moves set effect = effect || '{"spread": "foes"}'::jsonb where not effect ? 'spread' and name in (
  '근원의파동', '눈보라', '눈싸라기', '다이아스톰', '단애의칼', '매지컬샤인', '바크아웃', '벌레의저항', '스케일노이즈', '스톤샤워', '스피드스타',
  '얼어붙은바람', '얼어붙은세계', '에어커터', '열풍', '용해액', '일렉트릭네트', '잎날가르기', '차밍보이스', '탁류', '하이퍼보이스', '회오리', '거품', '그라운드포스',
  '꼬리흔들기', '울음소리', '째려보기', '달콤한향기', '실뿜기', '다크홀', '독가스', '목화포자');
update public.moves set effect = effect || '{"spread": "all"}'::jsonb where not effect ? 'spread' and name in (
  '지진', '파도타기', '방전', '대폭발', '땅고르기', '분연', '오물웨이브', '파라볼라차지', '폭음파', '꽃보라', '화염탄', '흔들흔들댄스');

do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = '_bt_turn';
  if position('spread' in d) > 0 then return; end if;
  a := $a$    select * into st, lg, fl from public._bt_move(st, lg, fl, u, (a ->> 'move')::int,
      case when a ? 'target' then (1 - u / 2) * 2 + least(1, greatest(0, (a ->> 'target')::int)) end);
  end loop;$a$;
  b := $b$    -- 0091 광역 기술: 상대가 둘 다 나와 있으면 한 마리씩 차례로 맞힘
    m := public._bt_m(st, u); dmg := (a ->> 'move')::int; s := 1 - u / 2;
    rows := '[]'; key := null;
    if m is not null and (m ->> 'hp')::int > 0 and coalesce((m -> 'moves' -> (dmg - 1) ->> 'pp')::int, 0) > 0
       and not coalesce((m ->> 'rch')::boolean, false) then
      select effect ->> 'spread' into key from public.moves where id = (m -> 'moves' -> (dmg - 1) ->> 'id')::int;
      if key is not null then
        select coalesce(jsonb_agg(t order by (t / 2 = u / 2), t), '[]') into rows
          from unnest(array[s * 2, s * 2 + 1]) t
         where t is not null and public._bt_live(st, t);
      end if;
    end if;
    if jsonb_array_length(rows) < 2 then
      select * into st, lg, fl from public._bt_move(st, lg, fl, u, (a ->> 'move')::int,
        case when a ? 'target' then (1 - u / 2) * 2 + least(1, greatest(0, (a ->> 'target')::int)) end);
    else
      for q in 0 .. jsonb_array_length(rows) - 1 loop
        mid := (rows ->> q)::int;
        if q = 0 then
          n := jsonb_array_length(lg);
          select * into st, lg, fl from public._bt_move(st, lg, fl, u, dmg, mid);
          -- 기술이 실제로 나갔을 때만 (잠듦 · 마비 · 풀죽음 등으로 못 썼으면 여기서 끝)
          exit when not exists (select 1 from jsonb_array_elements(lg) with ordinality y(x, o) where o > n and x ? 'use');
        else
          exit when not public._bt_live(st, u);
          continue when not public._bt_live(st, mid);
          m := public._bt_m(st, u);
          b := jsonb_build_object('st', m -> 'st', 'cnf', coalesce((m ->> 'cnf')::int, 0), 'loaf', coalesce((m ->> 'loaf')::boolean, false),
                                  'pp', (m -> 'moves' -> (dmg - 1) ->> 'pp')::int, 'rch', coalesce((m ->> 'rch')::boolean, false), 'prot', coalesce((m ->> 'prot')::int, 0));
          -- 두 번째부터는 '기술 쓰기 전 판정' (마비 · 혼란 · 게으름 · 반동 · PP) 을 다시 하지 않게 잠깐 비워 둠
          m := jsonb_set(m || '{"cnf": 0, "loaf": false, "rch": false}', array['moves', (dmg - 1)::text, 'pp'], to_jsonb(greatest(1, (b ->> 'pp')::int)));
          if b ->> 'st' = 'par' then m := m || '{"st": null}'; end if;
          st := public._bt_setm(st, u, m);
          n := jsonb_array_length(lg);
          fl := fl #- array['quick', u::text];
          select * into st, lg, fl from public._bt_move(st, lg, fl, u, dmg, mid);
          lg := coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(lg) with ordinality y(x, o) where o <= n or not x ? 'use'), '[]');
          m := public._bt_m(st, u);
          if m is not null then
            m := jsonb_set(m, array['moves', (dmg - 1)::text, 'pp'], b -> 'pp')
                 || jsonb_build_object('cnf', greatest((b ->> 'cnf')::int, coalesce((m ->> 'cnf')::int, 0)), 'loaf', b -> 'loaf',
                                       'rch', (b ->> 'rch')::boolean or coalesce((m ->> 'rch')::boolean, false));
            if b ->> 'st' = 'par' and m ->> 'st' is null then m := m || '{"st": "par"}'; end if;
            st := public._bt_setm(st, u, m);
          end if;
        end if;
      end loop;
    end if;
  end loop;$b$;
  if position(a in d) = 0 then raise exception '_bt_turn: move loop to patch not found'; end if;
  execute replace(d, a, b);
end $$;
