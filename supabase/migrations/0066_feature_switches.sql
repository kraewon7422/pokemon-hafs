-- 0066: 기능 스위치 (축제 운영 탭에서 켜고 끔)
--   qr_open           : 장소 QR · 대형 화면 QR 받기 (false = 티켓이 안 생김, 학생 앱 QR 단추는 "곧 열려요" 안내)
--   qr_open_text      : QR 이 닫혀 있을 때 학생에게 보일 여는 때 (예: "화요일 아침 8시 30분")
--   minigame_enabled  : 미니게임 전체 (false = 기록 안 받음, 학생 앱 미니게임 단추 잠김)
--   레이드는 0065 의 raid_enabled 를 그대로 씀
-- 학생 앱은 snap.rules 로 받음 (qr_open · qr_open_text · minigame_enabled).

insert into public.settings (key, value) values
  ('qr_open', 'true'::jsonb),
  ('qr_open_text', '"화요일 아침"'::jsonb),
  ('minigame_enabled', 'true'::jsonb)
on conflict (key) do nothing;

create or replace function public._qr_on() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((public._setting('qr_open'))::boolean, true)
$$;
create or replace function public._minigame_on() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((public._setting('minigame_enabled'))::boolean, true)
$$;
revoke all on function public._qr_on() from public, anon, authenticated;
revoke all on function public._minigame_on() from public, anon, authenticated;

do $$
declare d text;
begin
  -- QR 받기: 이미 받은 티켓 (같은 nonce) 은 그대로 'ok', 새 티켓만 막음
  d := pg_get_functiondef('public._admit(uuid,text,text,text,timestamp with time zone)'::regprocedure);
  if position('qr_closed' in d) = 0 then
    d := replace(d, '    return ''ok'';
  end if;
', '    return ''ok'';
  end if;
  if not public._qr_on() then return ''qr_closed''; end if;   -- 0066: QR 닫힘 (금요일 미리 공개 등)
');
    if position('qr_closed' in d) = 0 then raise exception '0066: _admit patch did not match'; end if;
    execute d;
  end if;

  -- 미니게임 기록
  d := pg_get_functiondef('public.submit_minigame_score'::regproc);
  if position('MINIGAME_OFF' in d) = 0 then
    d := replace(d, 'if p_game not in (', 'if not public._minigame_on() then raise exception ''MINIGAME_OFF''; end if;   -- 0066
  if p_game not in (');
    if position('MINIGAME_OFF' in d) = 0 then raise exception '0066: submit_minigame_score patch did not match'; end if;
    execute d;
  end if;

  -- 학생 앱 규칙
  d := pg_get_functiondef('public._state_base'::regproc);
  if position('''qr_open''' in d) = 0 then
    d := replace(d, '''raid_enabled'', public._raid_on(),',
      '''raid_enabled'', public._raid_on(), ''qr_open'', public._qr_on(), ''minigame_enabled'', public._minigame_on(), ''qr_open_text'', public._setting(''qr_open_text''),');
    if position('''qr_open''' in d) = 0 then raise exception '0066: _state_base patch did not match'; end if;
    execute d;
  end if;
end $$;
