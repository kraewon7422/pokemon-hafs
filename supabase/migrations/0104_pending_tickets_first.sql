-- 0104: 받기 전인 티켓 (전설 퀘스트 티켓 등) 이 주머니에서 사라져 보이던 문제.
--   _state_base 의 티켓 목록은 "받기 전 + 최근 24시간" 을 새것부터 60장만 내려줌 → 사파리에서 하루에 60마리 넘게 잡으면
--   (잡을 때마다 받은 티켓이 1장씩 생김) 어제 받은 퀘스트 티켓이 60장 밖으로 밀려나 앱에 안 보였음. 티켓 자체는 서버에 그대로 있었음.
--   → 받기 전 (pending) 티켓을 항상 먼저 넣음.
do $$
declare d text; a text; b text;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace where ns.nspname = 'public' and p.proname = '_state_base';
  a := $a$and (status = 'pending' or created_at > now() - interval '24 hours')
            order by created_at desc limit 60) t$a$;
  b := $b$and (status = 'pending' or created_at > now() - interval '24 hours')
            order by (status = 'pending') desc, created_at desc limit 60) t$b$;
  if position(b in d) > 0 then return; end if;
  if position(a in d) = 0 then raise exception '0104: _state_base ticket list line not found'; end if;
  execute replace(d, a, b);
end $$;
