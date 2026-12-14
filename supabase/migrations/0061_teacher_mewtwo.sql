-- 0061: 선생님 뮤츠 — 과제연구 전설 뮤츠 (계열 41, 특별) 는 그대로 두고, 같은 가족에 선생님 폼을 하나 따로 만듦.
--   admin_create_teacher_form 은 일반 가족만 받으므로 (특별 가족 = NOT_FAMILY) 여기서 같은 일을 직접 함.
--   능력치는 다른 선생님 최종 진화와 비슷하게 너프: 뮤츠 비율은 그대로, 합계 680 → 530 (선생님 최고 535 · 평균 475). 희귀도 rare.
--   선생님 이름 · 과목은 실명이라 저장소에 두지 않음: 여기선 '선생님' 으로 만들고, 운영자가 admin_rename_teacher 로 바꿈.
--   얻는 곳: 운영자 [장소·QR] 에서 qr_rewards 로 넣음 (다른 선생님 폼과 같음). 여러 번 돌려도 하나만 생김.
do $$
declare f public.lines; nid int; sid int;
begin
  select * into f from public.lines where id = 41;
  if not found then return; end if;
  if exists (select 1 from public.lines where family_id = 41 and form_kind = 'teacher') then return; end if;
  perform pg_advisory_xact_lock(hashtext('forms:new'));
  nid := greatest(2000, (select coalesce(max(id), 0) from public.lines) + 1);
  sid := greatest(40000, (select coalesce(max(id), 0) from public.species where id >= 40000)) + 1;
  insert into public.lines (id, teacher, subject, rarity, active, max_stage, withdrawn, btype, base_hp, base_atk, base_def, base_spd,
                            secret, bonus, mythic, ultra, legend_src, form_kind, family_id)
  values (nid, '선생님', '수학', 'rare', true, f.max_stage, false, f.btype, f.base_hp, f.base_atk, f.base_def, f.base_spd,
          false, false, false, false, null, 'teacher', f.id);
  insert into public.species (id, line_id, stage, name, category, flavor, height, weight, hp, atk, def, spa, spd, spe, sprite, btype, dex,
                              evo_lv, sprite_shiny, evo_item, abilities, hidden_ability, form_of)
  select sid, nid, s.stage, s.name, s.category, s.flavor, s.height, s.weight,
         round(s.hp * 530.0 / 680), round(s.atk * 530.0 / 680), round(s.def * 530.0 / 680),
         round(s.spa * 530.0 / 680), round(s.spd * 530.0 / 680), round(s.spe * 530.0 / 680),
         null, s.btype, s.dex, s.evo_lv, null, s.evo_item, s.abilities, s.hidden_ability, s.id
    from public.species s where s.line_id = f.id order by s.stage, s.id limit 1;
  perform public._forms_copy_children(nid);
end $$;
