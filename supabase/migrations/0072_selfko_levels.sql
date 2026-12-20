-- 0072 합스 시티 4차 + 기술 점검 (2026-12-21)
--   1. 대폭발: 쓰면 (맞든 · 빗나가든 · 막히든) 쓴 포켓몬의 HP 가 0 이 되어 쓰러짐. 기술 표에 효과가 비어 있었음 → effect.self_ko.
--      · _bt_crash (빗나감 · 막힘 · 효과 없음 때 불리는 함수) 에 self_ko 처리 추가
--      · _bt_move (맞았을 때) · _bt_ai (CPU 가 아무 때나 터지지 않게 점수 낮춤) 는 지금 서버에 있는 함수 글에 한 줄씩만 끼워 넣음 —
--        끼워 넣을 자리가 정확히 한 군데가 아니면 멈춤 (다른 부분은 그대로)
--   2. 트레이너 · 관장 배틀: 내 포켓몬은 원래 레벨 그대로 (Lv.50 고정 없앰). 상대는 그대로 city_npcs.lv.
--   3. 동굴 · 용의 굴 트레이너 2명.

-- ── 1. 대폭발 ─────────────────────────────────────────────────────────────────────────────────
create or replace function public._bt_crash(inout a jsonb, inout lg jsonb, e jsonb, u int, aw text)
language plpgsql immutable set search_path = '' as $$
begin
  if coalesce(e, '{}') ? 'self_ko' and (a ->> 'hp')::int > 0 then                 -- 0072 대폭발: 빗나가도 · 막혀도 쓰러짐
    a := jsonb_set(a, '{hp}', '0');
    lg := lg || jsonb_build_object('m', aw || ' 폭발의 반동으로 쓰러졌다!', 'hp', jsonb_build_array(u, 0), 'faint', u);
    return;
  end if;
  if not coalesce(e, '{}') ? 'crash' or (a ->> 'hp')::int <= 0 or coalesce(a ->> 'ab', '') = 'magic-guard' then return; end if;
  a := jsonb_set(a, '{hp}', to_jsonb(greatest(0, (a ->> 'hp')::int - greatest(1, (a ->> 'max')::int * (e ->> 'crash')::int / 100))));
  lg := lg || jsonb_build_object('m', aw || ' 의욕이 넘쳐서 땅에 부딪쳤다!', 'hp', jsonb_build_array(u, (a ->> 'hp')::int));
  if (a ->> 'hp')::int <= 0 then lg := lg || jsonb_build_object('m', aw || ' 쓰러졌다!', 'faint', u); end if;
end $$;

do $$
declare src text; anchor text; ins text; n int; nl text := chr(10);
begin
  -- _bt_move: 맞았을 때 — 반동 처리 바로 앞에 (쓰러졌다는 글은 함수 끝의 원래 코드가 적음)
  select pg_get_functiondef(p.oid) into src from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_move';
  if position('self_ko' in src) = 0 then
    anchor := '    -- 반동: 돌머리 · 매직가드는 받지 않음 (발버둥은 받음)';
    n := (length(src) - length(replace(src, anchor, ''))) / length(anchor);
    if n <> 1 then raise exception '0072: _bt_move anchor count %', n; end if;
    ins := '    if e ? ''self_ko'' and (a ->> ''hp'')::int > 0 then   -- 0072 대폭발: 쓴 포켓몬은 쓰러짐' || nl
        || '      a := jsonb_set(a, ''{hp}'', ''0'');' || nl
        || '      lg := lg || jsonb_build_object(''m'', aw || '' 폭발의 반동으로 힘이 다했다!'', ''hp'', jsonb_build_array(u, 0));' || nl
        || '    end if;' || nl;
    execute replace(src, anchor, ins || anchor);
  end if;
  -- _bt_ai: CPU 는 대폭발을 좀처럼 고르지 않음
  select pg_get_functiondef(p.oid) into src from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_ai';
  if position('self_ko' in src) = 0 then
    anchor := 'if e ? ''recoil'' or e ? ''self_damage'' then sc := sc * 0.85; end if;';
    n := (length(src) - length(replace(src, anchor, ''))) / length(anchor);
    if n <> 1 then raise exception '0072: _bt_ai anchor count %', n; end if;
    execute replace(src, anchor, anchor || ' if e ? ''self_ko'' then sc := sc * 0.2; end if;');
  end if;
end $$;

update public.moves set effect = '{"self_ko": true}'::jsonb, description = '큰 폭발로 주위를 공격한다. 쓰고 나면 자신은 쓰러진다.' where name = '대폭발';
update public.moves set description = '무릎으로 올려 찬다. 빗나가면 자신이 최대 HP의 절반만큼 다친다.' where name = '무릎차기';

-- ── 2. 트레이너 · 관장 배틀: 내 포켓몬은 원래 레벨 ────────────────────────────────────────────────
create or replace function public.city_battle_start(p_npc text, p_mons bigint[])
returns jsonb language plpgsql security definer set search_path = '' as $$
declare uid uuid := auth.uid(); n public.city_npcs; mine int[]; foe int[]; b public.battles;
begin
  if uid is null or not exists (select 1 from public.profiles where user_id = uid) then raise exception 'NOT_AUTHENTICATED'; end if;
  select * into n from public.city_npcs where id = p_npc and kind in ('trainer', 'leader');
  if not found then raise exception 'BAD_NPC'; end if;
  perform public._assert_open();
  perform public._bt_no_pvp(uid);
  mine := public._bt_team(uid, p_mons, 6);
  if coalesce(cardinality(mine), 0) < 1 then raise exception 'BAD_TEAM'; end if;
  foe := array(select (select s.id from public.species s where s.dex = u.d and s.form_of is null order by s.id limit 1)
                 from unnest(n.team) with ordinality u(d, o) order by u.o);
  if coalesce(cardinality(foe), 0) < 1 or array_position(foe, null) is not null then raise exception 'BAD_NPC'; end if;
  perform public._bt_close_mine(uid);
  -- 0072: 내 쪽 = 내 포켓몬의 원래 레벨 (공정 규칙 끔 — 가방 약도 보통 배틀처럼) · 상대 쪽 = n.lv
  insert into public.battles (mode, format, p1, p2, state, deadline)
  values ('cpu', 'single', uid, null,
          jsonb_build_object('turn', 0, 'fmt', 'single', 'fair', false, 'field', public._bt_field(),
            'sides', jsonb_build_array(public._bt_side(mine, 'single', uid, null, false, p_mons),
                                       public._bt_side(foe, 'single', null, n.lv, false, null))),
          null)
  returning * into b;
  insert into public.city_battles (battle_id, user_id, npc) values (b.id, uid, p_npc);
  return public._bt_json(b, uid);
end $$;

-- ── 3. 동굴 · 용의 굴 트레이너 ──────────────────────────────────────────────────────────────────
insert into public.city_npcs (id, kind, team, lv, reward, qty) values
  ('tcave', 'trainer', '{95,42,75}'::int[],        48, 'bandage',  2),   -- 미혹의 동굴 · 등산가
  ('tden',  'trainer', '{148,117,330,149}'::int[], 55, 'firstaid', 1)    -- 용의 굴 · 용 조련사
on conflict (id) do update set kind = excluded.kind, team = excluded.team, lv = excluded.lv, reward = excluded.reward, qty = excluded.qty;

do $$
begin
  if exists (select 1 from public.city_npcs n, unnest(n.team) d where n.id in ('tcave', 'tden')
             and not exists (select 1 from public.species s where s.dex = d and s.form_of is null)) then raise exception '0072: unknown dex'; end if;
  if (select effect ->> 'self_ko' from public.moves where name = '대폭발') is distinct from 'true' then raise exception '0072: move'; end if;
  if position('self_ko' in (select pg_get_functiondef(p.oid) from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_bt_move')) = 0 then raise exception '0072: _bt_move'; end if;
end $$;

revoke all on function public._bt_crash(jsonb, jsonb, jsonb, int, text), public._bt_move(jsonb, jsonb, jsonb, int, int, int), public._bt_ai(jsonb, int), public.city_battle_start(text, bigint[]) from public, anon, authenticated;
grant execute on function public.city_battle_start(text, bigint[]) to authenticated;
