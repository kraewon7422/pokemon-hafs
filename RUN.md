# RUN.md — 실행 · 테스트 · 배포 가이드

## 폴더 구조
```
web/                 ← 배포되는 정적 사이트 (빌드 없음)
  index.html         학생 앱 (홈·지도·[QR 찍기]·도감·랭킹, ⚙ 설정)
  booth.html         메인 부스 (가방 QR → 포켓몬 지급)
  screen.html        대형 TV (TOP 10 · 획득 피드 · 전설 QR)
  admin.html         운영자 (현황판 · QR 관리/인쇄 · 포켓몬/퀴즈 · 학생 · 로그인 코드 · 설정)
  s/index.html       장소 QR 주소(/s#ID.TOKEN) → 앱으로 넘김
  js/  css/  vendor/  fonts/  sprites/ (pk-*.webp 포켓몬 그림판 + pk-index.js, atlas.png)  img/  icons/  sw.js  manifest.webmanifest
supabase/
  migrations/0001~0059       DB 구조 + 보안 규칙 + 서버 함수 (번호 순서대로 실행)
  seed_pokemon.sql           진짜 포켓몬 자료 (종 · 기술 · 특성 · 도구) — `python tools/gen_pokemon.py` 로 만듦. 순서는 아래 체크리스트
  seed.sql                   예전 데모 데이터 (임시 몬스터 시절, QR) — 실전에는 쓰지 않음
  seed_battle.sql            배틀 데이터 (상성·기술·능력치·배틀 타입) — 0020 바로 다음에 실행. 손으로 고치지 말고 `python tools/gen_battle_data.py` 로 다시 만들기
  (계열 목록 = tools/roster.py. 43~76 계열 SQL = `python tools/gen_roster_sql.py` → seed.sql 의 '명단에 맞춰 늘린 계열' 블록)
tests/rpc_test.mjs           서버 규칙 자동 테스트 (2026-11-10 마지막 전체 실행 1287개)
tools/build_pokemon_sheets.py  포켓몬 그림 → web/sprites/pk-*.webp 그림판 + pk-index.js
tools/pixelize.py            그림 → 64x64 도트 (운영자 '그림 올리기' 전에 쓸 때)
tools/make_app_icon.py       원본 그림 → 앱 아이콘 web/icons/hafs-flame2-* (python tools/make_app_icon.py 원본.png)
tools/ko_rename.py           글의 '몬스터' → '포켓몬' (조사까지, '몬스터볼'·'HAFS 몬스터'는 그대로). python tools/ko_rename.py 파일…
tools/build_atlas.py         옛 임시 몬스터 도트 → web/sprites/atlas.png (그림판에 없는 번호일 때만 쓰임, --count 244). 축제 중 그림 교체는 운영자 페이지 '그림 올리기' (0031)
web/img/map.webp             학교 지도 (숲속 캠퍼스 항공 지도 그림, 90° 회전). 건물 이름표는 dex.js MAP_LABELS, 핀은 운영자 페이지 QR 관리
tools/draw_map.py            예전 도트 지도(v1) → tools/map_v1.png
docs/DESIGN.md               설계 (먼저 읽기)
```

## 내 컴퓨터에서 실행
```bash
cd web
python -m http.server 8124
# 브라우저: http://localhost:8124/          (학생)
#           http://localhost:8124/booth.html (부스)
#           http://localhost:8124/screen.html (TV)
#           http://localhost:8124/admin.html (운영자)
```
개발용 테스트 로그인 (테스트 서버 전용 — `CONFIG.DEV_LOGIN = true`일 때만): **운영자 화면(admin.html)**의 로그인 칸 아래 "테스트용 로그인 (스테이징 전용)" 에 테스트 계정 이메일과 비밀번호(`tests/.env` 의 `TEST_PASSWORD`)를 넣는다 (계정 `admin@staff.test`). 부스 화면에는 테스트 칸이 없고, 운영진 아이디 + 비밀번호 (운영자 페이지 → 운영진 탭에서 만듦) 또는 구글로 로그인한다.
학생 앱은 진짜와 같게 **고유번호 + 비밀번호**로 로그인한다. 테스트 학생은 각 기수 900번대 (`022901@test.local` ~, 실제 학생 001~400 과 안 겹치게 — 서버 테스트가 만듦) 또는 임시 번호 020500~020999 (브라우저 확인용, 확인 뒤 지우기).

## 서버 테스트
```bash
node tests/rpc_test.mjs        # → "… passed, 0 failed" (failed 0 이어야 함, 2026-11-10 기준 1287 passed) (tests/.env 필요: PROGRESS.md §4)
```
테스트용 학생 4명(022901~022903, 021904)의 기록을 지우고 다시 만든다. 실전 프로젝트에 절대 돌리지 말 것.

## 포켓몬 그림 바꾸기
- 포켓몬 그림은 `web/sprites/pk-*.webp` 그림판 (보통 색 · 반짝 색) 에 들어 있음. 다시 만들 때: `python tools/build_pokemon_sheets.py` (위치표 `pk-index.js` 도 같이).
- 축제 중에 한 마리 그림만 바꿀 때: 운영자 페이지 → 포켓몬 → '그림 올리기' (0031, Storage `sprites`). 그림판을 다시 만들 필요 없음. 원본이 크면 먼저 `python tools/pixelize.py 원본.png 결과.png --preview` 로 도트로.
- `web/sprites/atlas.png` (`tools/build_atlas.py`) 는 옛 임시 몬스터 그림 — 그림판에 없는 번호일 때만 쓰임.
- 그림 파일을 바꾸면 `web/sw.js`의 `VERSION`을 올려야 학생 폰에 반영된다.

## 선생님 얼굴 합성 그림 (v3 '왕머리 스티커', 2026-12-15)
사진은 **저장소 밖** `C:/dev/projects/pokemon-hafs-private/teachers/` 에만 둠 (저장소가 공개라서 커밋 금지). 모델은 `C:/dev/projects/pokemon-hafs-private/models/` (Google MediaPipe `selfie_multiclass_256x256.tflite` · `face_landmarker.task`).
선생님 얼굴은 **학생 앱 도감에서만** 보임 (도감 칸 · 자세히 · 진화 · 폼 단추 · 크게 보기, `species.portrait`, 0063). 배틀 · 미니게임 · 카드 · 잡기 장면 · 박스 · 부스 · 대형 화면은 원래 포켓몬 그림 (`species.sprite`).
1. 사진: 선생님마다 폴더 하나 (`이름 - 과목 - 포켓몬`). 고른 사진 · 얼굴 상자 · 옆얼굴 방향은 `faces.json`, 종 목록은 `teacher_lines.json` (형식은 `tools/teacher_face_v2.py` 맨 위 설명).
2. `python tools/teacher_portrait.py` → `out_hd/<종>.webp` (512, 도감) · `<종>-z.webp` (1400, 크게 보기) · 반짝이는 `-s` + `out_hd/sheet_hd.jpg` (원래 + 빨간 얼굴 상자 | 새 그림). 머리만: `--heads`. 몇 종만: `--sp 63,121`. 한 선생님: `--only 이름`. 종마다 얼굴 크기 · 덮음 % · 몸 보임 % 가 출력됨 (자동 크기는 몸이 절반 이상 보이게 멈춤 — 원래 얼굴이 살짝 보이면 아래 조정 도구로).
3. 위치 · 크기: `tools/teacher_face_anchors.json` — `box` (96칸에서 포켓몬 눈 · 입 자리), `view` (front · left · right), `use`, `k`, `dx` `dy` + v3 값 `hk` (왕머리 배율, 기본 1.3), `cap` (몸 대비 최대 크기, 기본 0.36), `fw` (얼굴 폭 고정), `hx` `hy`, `rot`. 크기는 cap 안에서 시작해 원래 얼굴을 다 가릴 때까지 자동으로 키움.
4. 올리기: `ADMIN_EMAIL=<운영진 아이디>@id.local ADMIN_PASSWORD=<비밀번호> node tools/upload_teacher_faces.mjs --hd` (몇 종만: 뒤에 `35,36`). ⚠️ `out_hd/` 의 숫자 이름 그림을 **모두** 올리므로 옛 그림은 다른 폴더로 치울 것. 빼기: `... --hd-reset <종들|all>`. 운영자 화면 [포켓몬] → 선생님 폼 → '도감 얼굴 그림 올리기' 로 한 종씩도 됨.
5. **직접 조정 (얼굴 옮기기 · 크기 · 돌리기)**: `python tools/face_adjust.py` (또는 private 폴더의 `얼굴조정.bat` 더블클릭) → 브라우저 http://127.0.0.1:8150 (이 PC 에서만 열림).
   왼쪽에서 포켓몬 고르기 → 얼굴을 끌어 옮기기 · 휠/슬라이더로 크기 · 돌리기 슬라이더 · 정면/측면 · 좌우 뒤집기 → **[저장하고 그림 만들기]** (20초쯤, `tools/teacher_face_anchors.json` 에 cx · cy · fw · rot · use · flip 저장) → 아래 **[저장한 것 모두 올리기]** 에 운영자 아이디 · 비밀번호.
   [처음 자동 값으로] = private 폴더 `teacher_face_anchors.orig.json` 의 값으로 되돌림. ⚠️ 조정 도구를 쓰는 동안 `teacher_portrait.py` 전체 다시 만들기를 돌리지 말 것 (도구에서 저장한 그림을 덮어씀).
(v2 도트 얼굴 `tools/teacher_face_v2.py` + `upload_teacher_faces.mjs` (옵션 없음) 은 기록용 — 얼굴이 모든 화면에 나와서 쓰지 않음.)
5. 선생님이 동의를 철회하면 운영자 [포켓몬] → 그 선생님 폼 → '선생님 동의 철회' (그림 · 이름 숨김). 축제 뒤에는 `--hd-reset all` 로 도감 얼굴 그림을 지움.
6. 퀴즈는 없음 (0062): 선생님 포켓몬을 잡으면 25% 로 이상한사탕 보상 (0065 이후, 하루 30번까지) · 25% 로 물건. 확률은 운영자 [고급 설정] 의 catch_stone_chance · catch_item_chance · catch_stone_daily_cap.
7. 선생님 뮤츠 (0061): 과제연구 전설 뮤츠 (계열 41) 와 따로, 같은 가족의 선생님 폼 (능력치 합계 530). 이름 · 과목은 운영자 화면에서 넣음.

## 실전(축제) 프로젝트 만들 때 체크리스트
1. Supabase 새 프로젝트 (서울) → 데이터베이스 순서 (지금 파일 기준, README '실전 서버 만들기' 와 같음): `0001`→`0020` → 바로 `seed_battle.sql` → `0021`→`0039` → `seed_pokemon.sql` (0038 의 열 · 0039 의 특성 표를 쓰므로 0039 다음에만 됨) → `select count(*) from lines where ultra;` 가 0 이면 0038 의 울트라 · 전설 표시 update 두 줄을 다시 실행 → `0040`→`0059` → `seed_pokemon.sql` 한 번 더 (끝에서 `_forms_build()` 로 선생님 폼 · 일반 폼을 만듦, 여러 번 돌려도 안전) → `node tools/upload_pokemon_sprites.mjs` (실제 서버는 SUPA_URL · SUPA_KEY · ADMIN_EMAIL · ADMIN_PASSWORD, 103·106·1321·1324 포함) — 모두 사람이 없을 때. ⚠️ 이 순서는 파일 내용으로 맞춘 것이고 빈 데이터베이스에서 처음부터 돌려 본 적은 아직 없음 → 실전 전에 빈 프로젝트에서 한 번 돌려 볼 것. 실제 몬스터/퀴즈/QR은 운영자 페이지에서 입력 (seed.sql은 쓰지 않음).
2. **첫 운영자 아이디 만들기** (0018): Supabase → SQL Editor 에서 `select public.bootstrap_staff('admin1', 'admin');` → 나온 `password` 로 운영자 페이지의 "아이디로 로그인". 나머지 운영진·부스 아이디는 운영자 페이지 → 운영진 탭에서 만들기 (비밀번호는 한 번만 보임). 이 함수는 앱·웹에서는 실행할 수 없음
   - 구글 계정이 있는 운영진은 `settings`의 `admin_emails`, `booth_emails` 에 이메일을 넣어도 됨. **`dev_login`은 false 그대로** (0008 기본값)
3. Authentication → Providers → Google 켜기 (Google Cloud OAuth 클라이언트 ID/Secret), Site URL/Redirect URL에 배포 주소
4. Authentication → Rate Limits 올리기 (학교 와이파이 = IP 하나). JWT 만료 시간 늘리기
5. `web/js/config.js`: `SUPABASE_URL/KEY`를 실전 값으로, `GOOGLE_CLIENT_ID` 입력, **`DEV_LOGIN: false`**
6. 학교 전산 담당: Google Workspace 관리 콘솔에서 이 OAuth 앱 허용 (18세 미만 계정 차단 해제)
7. `web/sw.js` `VERSION` 올리고 배포 (Cloudflare Pages, 아래)
8. 축제 전날: 프로젝트가 잠자기 상태가 아닌지 확인, 백업(`supabase db dump`), 부스 기기 로그인 확인

## 배포 (Cloudflare Pages — 무료, 비공개 저장소 OK)
1. dash.cloudflare.com 가입 → Workers & Pages → Create → Pages → Connect to Git → `pokemon-hafs` 선택
2. Build command: 비움 · Build output directory: `web` · Production branch: `main`
3. 배포 주소(예: `https://hafs-mon.pages.dev`)가 정해지면 **그 주소로 QR을 인쇄**한다 (나중에 바꾸면 QR 전부 재인쇄)
4. Supabase → Authentication → URL Configuration: Site URL / Redirect URLs에 그 주소 추가
5. 앱 파일을 바꿀 때마다 `web/sw.js`의 `VERSION`을 올려야 학생 폰이 새 버전을 받는다
   (오래된 폰에 "업데이트" 배너를 띄우려면 `web/js/config.js`의 `VERSION`과 설정 `min_client_version`을 함께 올림)

## 0038 전설 · 소포 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [45] (알림 · 퀘스트 · 방랑 · 소포 · 울트라비스트 · 메타몽 · 사파리 정리). 시험 동안 `ditto_disguise_chance` 는 0 (끝에서 되돌림).
- 화면: `cd web && python -m http.server 8138` → 임시 학생(0205xx)으로 로그인해 소포 코드 · 전설 · 메타몽 화면을 폰(375) · 320 · PC 크기에서 확인
  → 끝나면 `node .work/pokemon/ui_prep38.mjs --clean <sid>` (임시 학생 · ui38 소포 지움).
- 실전: 0038 을 넣은 뒤 운영자 '전설·소포' 탭에서 소포 코드를 만들고, 퀘스트 숫자 · 메타몽 (0.5%) · 방랑 전설 (30%) 을 확인.

## 0039 특성 · 변신 · 날씨 확인 (스테이징)
- 순서: `0039_abilities.sql` → `supabase/seed_pokemon.sql` 다시 (특성 · 기술 248~251 · 메타몽 변신 · 시간표 날씨가 seed 에 있음, 맨 끝 줄이 포켓몬마다 특성을 맞춤). 큰 파일은 임시 실행 함수로 (`.work/pokemon/exec.mjs`).
  0039 를 다시 만들 때: `python .work/abil/build_0039.py` (p1 + p2 + 가장 최근 migration 의 revoke/grant 블록).
- 서버: `node tests/rpc_test.mjs` → [46] (admin_bt_sim 으로 특성 하나하나 · 날씨 · 필드 · 변신 · 시간표 칸 · 잡을 때 특성). 시험 동안 `battle_fields` 는 빈 목록 (끝에서 되돌림).
- 화면: 배틀 (연습) 에서 HP 상자를 누르면 특성 설명, 날씨 띠는 오른쪽 위. 운영자 [성장·보상] → '배틀 시간표 (날씨 · 필드)'.

## 0041 별명 · 사진 공유 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [51] (별명 정하기 · 길이/글자/욕설 막기 · 10초 제한 · 랭킹 'nick' · 운영자 지우기). 테스트 학생 022901 · 022902 의 별명은 끝에서 지움.
- 욕설 목록 늘리기: 새 migration 에서 `public._nick_blocked` 를 다시 만듦 (띄어쓰기 · 기호를 뺀 소문자로 비교).
- 화면: 홈 트레이너 카드 → '카드 공유 · 저장', 가방 → 포켓몬 → '사진 만들기' (배경 고르기). 폰은 [공유] (인스타그램 등), PC 는 [저장] (PNG). 설정 → 별명.

## 0042 반짝이 · 빛나는 부적 · 알림 이유 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [52] (반짝 100% → 만남부터 반짝 · 잡으면 박스도 반짝 · 소포 길도 굴림 · 부적 × 배수 · 쓸 수 없음 · 도감 완성 → 부적 한 번 + 알림 · 퀘스트/깨어남/방랑 알림 첫 줄 = 이유). 시험 동안 `wild_shiny_chance` 는 0 (끝에서 되돌림).
- 확률 (운영자 [성장·보상] → '반짝이는 포켓몬'): 새로 잡는 포켓몬 1/512 · 알 1/256 · 1/128 · 1/64 · 빛나는 부적 ×3 (확률 칸은 "1 / N" 의 N).
- 화면: 임시 학생(0205xx)을 만들고 그 학생에게 반짝 만남 한 줄 (SQL `insert into raid_encounters (..., shiny) values (..., true)`) → `cd web && python -m http.server 8138` 에서 홈 배너 → 잡기 장면(반짝반짝) · 알림 이유 · 가방 부적을 폰(375) · 320 크기로 확인 → 끝나면 임시 학생 지우기.

## 0043 사막 · 모래바람 지대 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [53] (구역 desert · 땅/바위 (+ 선인왕 · 마라카치 · 데스마스 · 목도리키텔) 만, 물 · 얼음 없음 · Lv.15 → 45 · 자르기). 레벨 범위는 설정 `safari_level_bands` 의 "desert".
- 그림: `python tools/build_safari_tiles.py --preview` (사막 타일 desert_tiles · 기둥 선인장 · 사암 돌기둥 · 모래 언덕 48×32).
- 화면: 사파리존 서쪽 끝 모래길 (입구에서 왼쪽 아래) → 사막. 들어서면 "모래바람이 거세게 분다!" 글 상자 · 지도 위 모래바람 (움직임 줄이기 설정이면 멈춘 옅은 모래빛) · 마른 풀숲이 다리를 가림 · 사막에서 만난 포켓몬은 잡기 장면도 모래빛.

## 0047 기술 넓히기 · 이로치 레이드 확인 (스테이징)
- 만들기: `python tools/gen_pokemon.py` (PokeAPI CSV `.work/pokeapi/` + `move_meta.csv` · `move_meta_stat_changes.csv` · `move_effect_prose.csv`) → `supabase/seed_pokemon.sql`, 그다음 `python .work/moves/build_0047.py` → `supabase/migrations/0047_moves.sql`.
  새 기술 152개 = 번호 252~403 (앞 번호는 그대로). 기본 기술 4개 (species_moves) 는 예전 그대로 (이벤트 포켓몬 2마리만 물수리검 · 일렉트릭볼). 기술머신01~51 그대로, 52~60 새로.
  2턴 기술 (공중날기 · 솔라빔 · 구멍파기 …) · 일격필살 · 묶기 · 무게/날씨/물건 조건 기술은 넣지 않음.
- 실전 순서: `0047_moves.sql` → `supabase/seed_pokemon.sql` 다시 (같은 결과, 사람이 없을 때).
- 서버: `node tests/rpc_test.mjs` → [55] (새 기술 자료 · 물수리검 2~5번 / 지우개굴닌자 3번 · 선공 · 일렉트릭볼 · 고정 데미지 · 객기 · 레벨업으로 배움 · 기술머신52~), [56] (이로치 레이드 → 보상 반짝, 보통 레이드는 그대로).
- 화면: 운영자 [레이드] → '✦ 이로치 레이드' 체크 (미리보기가 반짝이는 색) → TV · 학생 레이드 탭 / 레이드 화면에 반짝이는 보스 + ✦.

## 0048 설원 · 용암 지대 · 발전소 · 용의 굴 · 사파리존 잠금 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [57] (구역 snow · lava · plant · dragon 의 타입 · 레벨 범위와 자르기 · 방문 기록 · 네 곳 다녀오기 전 용의 굴은 grass 로 · 600족 계열 · 잠금 SAFARI_CLOSED). 레벨 범위는 설정 `safari_level_bands` 의 snow · lava · plant1 · plant2 · dragon.
- 그림: `python tools/build_safari_tiles.py --preview` (0048 타일은 맨 뒤에 붙음 → 예전 타일 자리 그대로). 지도 점검: `node .work/s7/maps-check.mjs` (막는 칸 · 모든 칸 닿는지 · 얼음 미끄러짐 · warp).
- 화면: 사파리존 맨 위 모래길 → 설원 ("눈이 펑펑 내리고 있다!", 얼어붙은 연못은 미끄러짐) · 왼쪽 아래 모래길 → 용암 지대 ("후끈한 열기가 느껴진다!") · 왼쪽 위 발전소 문 → 1층 → 계단 → 2층. 네 곳 (해변 · 사막 · 설원 · 용암) 을 다녀오면 호수에 섬 + 다리 가운데 계단 → 용의 굴.
- **축제 시작할 때**: 학생들이 먼저 QR 을 찾게 하려면 운영자 [축제 운영] → 야생 포켓몬 → '사파리존 열기' 를 끔 (학생 앱 사파리존 = "아직 닫혀 있어요" 덮개, 현황판에 '사파리존 닫힘'). 스테이징 기본은 켜짐.

## 0049 핵심 고침 확인 (스테이징)
- 실전 순서: `0049_core_fixes.sql` (멜탄 계열 440 을 지움 — 가진 학생은 진화의 돌 1개씩, item_log 'meltan_removed') → `supabase/seed_pokemon.sql` 다시 (808 · 809 없음, 사람이 없을 때).
  MCP 로 넣을 때 DELETE 가 든 멜탄 부분은 확인 창이 뜨면 임시 실행 함수로 (`.work/pokemon/exec.mjs`, 끝나면 `_tmp_seed_exec` 를 다시 DISABLED).
- 서버: `node tests/rpc_test.mjs` → [58] (알 · 연습 배틀에 울트라비스트 없음 · 사파리 결과 두 번 보내도 같은 결과 · graded 티켓 · 갈래 진화 90번 고르게 · BRANCH_LINE · school_keys · 멜탄 없음).
- 화면: Playwright 화면 시험 `c8_safari.mjs <port> <tag>` (잡은 뒤 새로 고침 / 응답 끊김 → 다시 던지기 장면이 안 뜨는지), `c8_shiny.mjs <port>` (이로치 레이드 잡기 · 티켓 · 셀프 수령).
- 운영: 선생님 계열 2 · 18 · 33 · 46 · 50 · 69 는 지금 갈래 계열 (랄토스 · 발챙이 · 배루키 · 야돈 · 눈꼬마 · 뚜벅쵸) → 운영자 [몬스터] → 선생님 배정에서 다른 야생 포켓몬으로 옮기기를 권함 (자동으로 옮기지 않음).

## 0050 전설의 특별한 곳 확인 (스테이징)
- 서버: `node tests/rpc_test.mjs` → [59] (새 전설 33마리 = legend_src safari · 퀘스트 47개 · zone_catch 셈 · 코스모그 깨어남 → 잡기 → 네크로즈마).
- 그림: `python tools/build_safari_tiles.py --preview` (0050 타일은 맨 뒤 → 예전 타일 자리 그대로). 지도 점검: `node .work/d8/maps-check.mjs` (전설 자리마다 닿는지 · 힌트 · 묶음).
- 화면: 해변 동쪽 끝 나루 → 꿈의 섬 · 깊은 연못 동쪽 길 → 성검의 숲 · 용의 굴 위쪽 사다리 → 용의 굴 깊은 곳 · 울트라 스페이스 위쪽 워프홀 → 별의 제단 · 사막 서쪽 유적 계단 → 고대 유적. 사육사 → "어떤 포켓몬에 대한 이야기를 듣고 싶니?" → 곳 → 전설.

## 0055 전설 배틀 · 잡기 확률 (원 색깔별) · 반짝 소포 확인 (스테이징)
- 순서: `0055_legend_battle.sql` 하나 (설정 9개 추가 · admin_create_gift 를 지우고 다시 만듦 → 끝의 권한 블록 꼭 포함).
- 서버: `node tests/rpc_test.mjs` → [64] (배틀 없이 잡기 NEED_BATTLE · 보스 Lv · 체력 배수 · 랭크 · 이어 하기 · 지면 만남 끝 + 도전 1번 · 이기면 잡힘 · 설정 끄면 예전처럼 · catch_config 확률 · 범위 · 반짝 소포). 시험 동안 legend_battle_on 은 꺼 둠 (끝에서 되돌림).
- 보스 강하기: rpc `admin_legend_sim(p_dex, p_team [{sp, lv}…], p_n ≤ 20)` (AI 끼리, 운영자만) 또는 운영자 [전설·소포] → 전설 배틀 강하기 → "AI 끼리 10판 시험".
- 화면: Playwright 화면 시험 `b11_legend.mjs <c375|c320|pc> <win|lose>` (만남 → 배틀 → 지쳤다 → 잡기 / 도망 → 사라짐), `b11_ball.mjs <before|after> <phone|pc> [운]` (공 흔들림 프레임), `b11_admin.mjs <c375|c320|pc>` (운영자 카드). 화면 시험 스크립트는 저장소 밖(개발 PC)에 있습니다.

## 0057 sync 가볍게
- `0057_sync_light.sql`: 학생마다 전설 퀘스트가 보는 자료의 지문(`_quest_fp`)을 저장해, 바뀐 것이 없으면 퀘스트 47개 확인을 건너뛰고 sync 의 legends 목록도 저장해 둔 것을 씀 (sync 약 150~190ms → 27ms). raid_players(user_id) 인덱스.

## 0058 갈래 진화 · 코스모그 두 번 · 전설 보스 체력 확인 (스테이징)
- 순서: `0058_branch_evo.sql` 하나 (evolutions 에 weight 열 · 트리거 추가, 설정 legend_boss_hp_mult → 1.5, legend_quests 의 789 에 "max": 2 — 지우는 것 없음, 끝의 권한 블록 꼭 포함). MCP 로 넣을 때 한 번에 안 되면 나눠서 (스테이징은 5조각으로 넣음).
- 규칙: 갈래가 여럿이면 가장 낮은 레벨 조건에서 돌 없이 (모두 돌 진화 = 냄새꼬는 진화의 돌), 그 전에는 진화의 돌로, 결과는 **모든 갈래** 중에서 무게대로. 전설 · 환상 갈래 (코스모움) 는 박스에 있는 모습을 뺌. 퀘스트 'max' (기본 1) 만큼 그 전설을 만날 수 있음.
- 무게: 운영자 [성장 · 보상] → '진화 갈래' (rpc `admin_branch_tree()` · `admin_set_branch_weight(from 종, to 종, 0~100)`). 무게는 같은 진화 (전국도감 번호 쌍) 마다 하나 — 선생님 폼 · 일반 폼 복사본 줄을 한꺼번에 바꾸고, 새로 생기는 복사 줄은 트리거가 이어받음. ⚠️ `seed_pokemon.sql` 을 다시 돌리면 evolutions 를 모두 지우고 다시 넣으므로 무게가 모두 1 로 돌아감 → 운영자 화면에서 다시 넣기.
- 갈래 목록 확인 (2026-11): PokeAPI `pokemon_species.evolves_from_species_id` (1~1025, 갈래 19가족) 와 비교 — 우리 DB 에 종이 있는 12가족 (냄새꼬 · 슈륙챙이 · 야돈 · 이브이 · 배루키 · 개무소 · 킬리아 · 토중몬 · 눈꼬마 · 진주몽 · 도롱충이 · 코스모움) 은 갈래가 모두 있음. 빠진 갈래 (863 · 900 · 980 · 903 · 867, 841/842/1011, 936/937) 는 그 종이 DB 에 없어서 더하지 않음. 지역 폼 갈래 (알로라 라이츄 등) · 폼만 다른 진화 (루가루암 · 우라오스) 는 우리 DB 에 폼 종이 없음. 전설 · 환상 갈래 가족은 코스모움 하나.
- 서버: `node tests/rpc_test.mjs` → [65] (이브이 Lv.25 80번 = 8갈래 모두 · 진화의 돌 64번 = 8갈래 모두 · 무게 0 = 안 나옴 / 9 = 60% · 복사 줄도 같이 · 선생님 폼 슈륙챙이 Lv.40 = 두 갈래, 같은 폼 안 · 냄새꼬 NO_TICKET · 솔가레오를 가지면 루나아라 · 코스모그 두 번 (두 번째도 전설 배틀, 체력 ×1.5) · 세 번째 ALREADY_CAUGHT · 학생은 운영자 rpc 못 부름). [44] 2) · [59] 도 새 규칙에 맞춤 ([59] 는 코스모그 max 1 로 '한 번' 을 봄).
- 화면: 도감 → 포켓몬 → '진화' 는 갈래 단계를 화살표 뒤 한 칸에 위아래로 쌓음 (이브이 8갈래 = 그 칸 안 2열), 선생님 폼 이름은 띄어쓰기에서만 줄 바꿈. Playwright 로 320 · 375 · 412 (DPR 3) · 1280 에서 슈륙챙이 · 이브이 · 냄새꼬 · 코스모그 · 3단 계열 · 선생님 폼 갈래 + 운영자 카드 (넘침 0). 화면 시험 스크립트는 저장소 밖 (개발 PC) 에 있습니다.

## 0059 정리 (스테이징 · 실전)
- 순서: `0059_tidy.sql` 하나. QR A07 힌트의 옛 문구 '희귀 몬스터' → '희귀 포켓몬' (운영자가 이미 바꿨으면 그대로) + 꺼져 있던 임시 함수 `_tmp_seed_exec` 가 남아 있으면 지움. 함수를 만들지 않으므로 권한 블록 없음.
- 확인: `select hint from qr_points where id = 'A07';` 가 '…희귀 포켓몬?'

## 0056 포켓몬 교환 확인 (스테이징)
- 순서: `0056_trade.sql` 하나 (표 trades · trade_seen, collection 에 열 추가 — 지우는 것 없음, 끝의 권한 블록 꼭 포함).
- 서버: `node tests/rpc_test.mjs` → [63] (배틀 QR 로 교환방 · 둘 다 확인 · 바뀌면 확인 풀림 · 그만두기 · 못 바꾸는 포켓몬 코드 · 하루 횟수 · trade_open 끄기 · 바꾸기 직전 다시 확인 · 되돌려 받기 도감 · 두 번 눌러도 한 번 · 교환 진화 · 방 시간 끝 · 운영자 목록).
- 화면: 학생 둘로 로그인 → 한 명은 배틀 탭 "내 교환 QR 보여주기", 다른 한 명은 그 QR 을 찍고 "포켓몬 교환하기" → 고르기 → 둘 다 교환하기 → 근육몬은 받자마자 괴력몬으로 진화.

## 개발 중 주의
- 오프라인 캐시(service worker) 때문에 파일을 고쳐도 브라우저가 옛 파일을 보여줄 수 있다 → 개발자도구 Application → Service Workers → Unregister + Clear storage 후 새로고침.

## 축제 규모 부하 테스트 (스테이징)
`node tests/festival_load.mjs 60 1 24` — 학생 600명이 쓰는 요청 섞음(동기화·배틀 신청 확인·레이드 탭·배틀·랭킹)을 70 req/s 로 60초. 두 번째 숫자 2 = 두 배, 세 번째 = 임시 학생 수 (기본 24, 로그인 제한 때문에 25 이하). 임시 학생(020500~020999, 이름 '부하시험')은 끝에서 지움 — 중간에 멈추면 운영자 페이지에서 지우기. 게임 함수가 학생 줄(profiles)을 잠그므로 계정 몇 개에 몰면 실제보다 훨씬 느리게 나옴. 2026-11-10: 테스트 서버(가장 작은 공유 CPU)는 하루 종일 시험한 뒤 초당 21개에서도 30초 초과 → 실전 서버는 Small 이상으로 만들고 거기서 다시 시험. 2026-10-28: 70 req/s 오류 0 · p95 ≤ 170ms, 140 req/s 오류 0 · p99 약 2초.

## 0065 레벨 진화 · 진화의 돌 없앰 · 레이드 끔
- 진화: 선생님 포켓몬이 아닌 포켓몬만, 레벨이 되면 (1차 Lv.15 · 2차 Lv.30 이하, 원래 더 낮으면 그 레벨). 선생님 포켓몬은 진화하지 않고, QR 에서 진화형이 80 · 16 · 4% 로 직접 나옴 (Lv.5 · 20 · 35, 설정 `teacher_stage_weights` · `teacher_stage_levels`).
- 진화의 돌: 없음. 돌을 주던 곳 (배틀 · 잡기 · 도전과제 · 소포 · 알 · 중복 보너스 · 운영자) 은 서버 트리거가 이상한사탕으로 바꿔 줌 (돌 1개 = `stone_candy_mult` 개, 기본 3). 학생이 가진 돌은 0 으로 (백업 `backup.profiles_evo_tickets_20261216`).
- 룰렛: 끔 (`roulette_enabled=false`). 코드는 `web/js/off/roulette_v1.js` 에 보관 (앱이 불러오지 않음). 되돌리는 법은 그 파일 맨 위.
- 레이드: 끔 (`raid_enabled=false`). 학생 하단 바에서 빠짐 (5칸, 랭킹은 홈 버튼), 운영자 [레이드] 탭 회색, TV 가 시간대 레이드를 열지 않음, 레이드 RPC 는 RAID_OFF. 다시 켜기 = 설정 `raid_enabled` 를 true.
- 레이드 전설 (파이어 · 썬더 · 프리져 · 제르네아스 · 이벨타르): 장소 QR 한 번에 0.5% (`qr_legend_chance`), 안 가진 것만, Lv.30.
- 전설 퀘스트: 디아루가 = 배틀 10승, 후파 = 50마리 잡기 (레이드 조건 대신).
- 확인: 화면 시험 `C:/dev/tools/pw-webkit/_lv_ui.mjs <port> <임시학번> <비번>` (홈 · 랭킹 · 도감 진화 · 잡기 결과 · 배틀 · 사육사, 390/360/1440).

## 0066 기능 스위치 · 미리 공개 → 본 축제
- 운영자 [축제 운영] → **기능 스위치**: QR 받기 (`qr_open`) · 미니게임 (`minigame_enabled`) · 레이드 (`raid_enabled`). 학생 폰에는 다음 동기화 (1분 안) 에 반영.
  - QR 닫힘: 서버 `_admit` 가 `qr_closed` (티켓 안 생김). 학생 앱 QR 단추 = "QR은 곧 열려요!" + 사파리존 가기. 여는 때 글은 같은 카드의 `qr_open_text`.
  - 미니게임 끔: `submit_minigame_score` 가 `MINIGAME_OFF`, 홈 단추 잠김.
- 튜토리얼은 켜진 기능만 안내 (도전과제 단계 포함). 튜토리얼을 본 뒤에 켜진 기능은 다음에 앱을 열 때 "새로 열렸어요!" 로 한 번 (기기마다 `localStorage.tutFeat`).
- 이상한 소포: 도감 번호를 넣으면 그 번호의 **선생님 버전** 단추가 나옴 (예: 6 → ○○ 쌤의 리자몽). 반짝이 체크 가능. 선생님 폼 최종 진화는 Lv.35 로 옴.
- 미리 공개 (예: 금요일) 아침 순서: QR 받기 끄기 → 미니게임 끄기 → 레이드 끄기 → 사파리존 모두에게 열기 (`unlock_all`) → 셀프 지급 끄기 → 소포 (끝 시각) 만들기.
- 본 축제 아침 순서: (미리 공개에 사파리존을 쓴 학생 유지하려면) `update profiles set unlocked_at = now() where role='student' and unlocked_at is null and user_id in (select distinct user_id from collection)` → `unlock_all` 끄기 → QR 받기 켜기 → 미니게임 켜기 → 마감 시각.
- 확인: `C:/dev/tools/pw-webkit/_sw_ui.mjs <port> <임시학번> <비번파일> fri|tue <폭>` (튜토리얼 · QR 단추 · 미니게임 단추), `_sw_adm.mjs` (스위치 카드 · 소포 선생님 단추).

## 0067 다듬기
- QR 인쇄: [코드 없이 인쇄] 단추 (오른쪽 위) — 켜면 카드 · PNG 에서 수동 코드를 뺌 (이 기기에 기억). 다시 누르면 코드 포함.
- 잡기 배경: 순서대로 `python tools/draw_catch_zone_bg.py` (v2) → `python tools/draw_catch_zone_bg_v3.py` (동굴 덧그림) → `python tools/draw_catch_zone_bg_v4.py` (용의 굴 석상 · 용암 · 발전소 · 눈밭; 밤은 원래 그림 그대로 — 밤을 다시 만들려면 `python tools/draw_catch_bg.py`). 앞 단계를 다시 돌렸다면 뒤 단계도 다시.
- 공 그림: catch.js `ballArt` 하나로 (HUD 아이콘 · 놓인 공 · 날아가는 공 · 흔들리는 공 모두 같은 둥근 도트 원).
- 확인: `C:/dev/tools/pw-webkit/_bg67.mjs <port>` (구역 배경 360 · 390 · 1440 + 공 던지기 프레임), `_adm67.mjs` (스위치 카드 · 코드 없이 인쇄).

## 0068 합스 시티 (사파리존 남쪽 출구 너머의 도시)
- 가는 길: 사파리존 맨 아래 출구 → 항구 마을 → 시가지 → 학교 앞 거리. 체육관 8곳 (둥근 지붕) 만 들어갈 수 있고, 나머지 건물은 문 앞 글만 나옴.
- 지도 · 그림 다시 만들기 (순서대로): `python tools/build_city.py` (도시 3장) → `python tools/build_gyms.py` (체육관 안 8장) → `python tools/build_badges.py` (배지). 결과는 `web/img/city/` 와 `web/js/safari-city.js`.
  - `python tools/build_city.py --preview` 는 `.work/r70/` 에 전체 그림도 저장하고, 끝에 `ok []` 가 나와야 함 (길이 끊긴 곳 없음).
  - 건물 그림은 `tools/city_draw.py` (v2 — 원본을 재서 한 점씩 찍은 것), 사람 · 학교 · 센터 · 풀은 `tools/city_assets.py` 가 `art/city-src/` 의 원본 도트에서 잘라 옴.
- 항구 마을 소품 (등대 · 바다 바위 · 요트 · 파란 지붕 가게 · 시장 좌판) 은 `tools/city_draw3.py`. 고치기 전 판은 `.work/old/` (`build_city_v70/v71.py`, `city_v70.js`).
- 0070: 체육관은 항구 1 · 시가지 1 · 학교 앞 6곳 (둥근 지붕). 관장 레벨은 1번 Lv44 (4마리) → 8번 Lv60 (6마리), 내 포켓몬은 늘 Lv50. 값은 서버 표 `city_npcs` (`lv` · `team`).
- 0070 항구 시장: 상인 3명에게서 합스 코인으로 물건을 삼. 코인 = 트레이너 첫 승 40 · 관장 첫 승 150 · 롤콜 50 − 쓴 만큼 (따로 지갑 표 없이 계산). 물건 · 값은 서버 표 `city_shop`.
- 0071 트레이너: 도시 길 위에는 없음 — 체육관 안 · 항구 모래사장 (3명) · 사파리존 (11명, 야돈 애호가 포함). 말을 걸면 머리 위 `!` → 대화 → 배틀. 시작 글은 "체육관 관장 ○○가 싸움을 걸어왔다!" (친구 QR 배틀은 "포켓몬 트레이너 ○○가…"). 트레이너 · 관장 승부에는 '나중에 이어 하기' 가 없음. 남은 포켓몬 없이 지거나 사파리볼이 떨어지면 화면이 어두워지고 회복음 (`web/audio/recovery.mp3`) 뒤 가까운 포켓몬센터 앞에서 깨어남 (볼은 다시 채워지지 않음).
- 0071 그림: 배틀 배경 다시 만들기 `python tools/build_battle_fields.py --preview` (원본 `art/battle-src/` → `web/img/battle/fld-*.png` 9장, 미리 보기 `.work/r71/fields.png` 의 빨간 점 = 포켓몬 발 자리). 새 사람 5명 `python tools/city_npcs2.py` (미리 보기 `.work/r71/npcs2.png`) → `python tools/build_city.py` 가 `npcs.png` 20~24번째 칸에 붙임.
- 0072: 트레이너 · 관장 배틀은 **내 포켓몬 원래 레벨 그대로** (Lv.50 고정 없음, 가방 약도 보통 배틀처럼 사용). 야외 트레이너 배경은 서 있는 곳에 따라: 초원 (밤에는 밤의 초원) · 사막 · 설원 · 화산 · 해변 · 동굴 (미혹의 동굴 등산가) · 용의 굴 (용 조련사). 그림 원본 `art/battle-src/fields-c.webp` · `fields-d.webp`. 배틀 중 포켓몬을 눌러 띄운 정보 창은 화면 어디를 눌러도 닫힘. 대폭발은 쓰고 나면 (맞든 빗나가든) 쓴 포켓몬이 쓰러짐.
- 0074~0077 (6차): 체육관 안 배틀은 도망 불가 · 시장 창 위에 가진 합스 코인 · 이스터에그 (외국어 표지판 5개 → 수위 아저씨, 학교 문 3번, 밤의 등대 광장 북쪽 끝 = 배 그림자 → 괴담 수집가 "항구의 그림자", 급식 줄 맨 앞, 분수 · 낙서 · 야돈 연못) · 숨은 물건 (도시 4곳 + 사파리존 39곳, 가끔 반짝임, 계정당 한 번) · 장소 QR 은 선생님 포켓몬을 다 모을 때까지 선생님만 (운영자 → 축제 운영 → 해금 단계에서 끌 수 있음).
- 운영자 페이지 (6차): 기능 스위치에 사파리존 · 교환, 야생/잡기 확률/배틀 규칙 숫자는 [성장·보상], QR · 티켓 규칙은 [장소·QR], 기록 지우기 버튼 4개 ("지우기" 를 입력해야 지워짐 — 되돌릴 수 없음), 합스 시티 시장 값 카드.
- 도시 그림을 고친 뒤: `python tools/build_city.py` → `node .work/r70/maps-check.mjs` (학교 울타리 안 잔디 16칸 "unreachable" 은 정상).
- 0079 (7차): 사막 · 설원 · 화산 · 해변에 트레이너 10명 추가 (길 가장자리). 운영자 [장소·QR]: 지도 바로 위 [이 위치 저장] · [핀 지우기] 가 누르는 즉시 저장, [이 QR 삭제] 는 한 번도 안 찍힌 QR 만 (QR 번호를 입력해야 지워짐). 학생 앱 지도는 열 때마다 핀을 새로 받음.
- v90: 도감 [능력치 · 기술 보기] 창을 박스 상태창과 같은 배치로 (그림 위쪽 가운데) · 배틀 팀 고르기는 [저장] 없이 닫아도 저장 · 학생 지도는 팝업이 떠 있어도 새 핀으로 고쳐 그림.
- 0081 · v91: 운영자 [장소·QR] 에서 핀을 지워도 위치를 기억 → [예전 위치 되살리기]. "장소 QR 모두 찍기" (펄기아) 는 지도에 핀이 찍힌 (활성 · 지도에 표시) 장소만 세고, 그런 장소가 0곳이면 달성되지 않음. 잡기 · 배틀 · 레이드 직후의 새로 받기가 진행 중인 것과 합쳐지지 않고 한 번 더 돌아 전설 알림이 바로 뜸.
- v92: QR 찍기 카메라는 언제나 열림 — 장소 (선생님 포켓몬) QR 받기가 꺼져 있으면 장소 QR 만 "곧 열려요 · 사파리존 가기" 안내, 친구 배틀 · 교환 · 레이드 QR 은 그대로. 운영자 [학생]: 정렬 6가지 (기기에 기억) + 실제 인원 수 (한 번에 500명까지 표시).
- 0082 · v93: 운영자 [학생] → 학생을 누르면 [이름] 칸에서 이름을 고칠 수 있음 (`admin_set_name`, 1~20자, 가입 때와 같은 규칙, events 에 기록).
- 0083 · 0084 · v94: 운영자 [전설·소포] 만든 소포마다 — [받을 때마다 코드 바뀜] (한 명이 받으면 끝 4자리가 새로 바뀜, 새 코드가 5초 안에 화면에 뜸), [지금 새 코드로], ["받을 수 있는 소포" 수에 포함 / 뺌], [제한 고치기] (최대 인원 · 시작 · 끝).
- v95: 라이트 모드만 — `<meta name="color-scheme" content="only light">` + CSS `color-scheme: only light` (폰 브라우저의 강제 다크 모드가 색을 뒤집지 않게. 크롬은 공식 지원, 삼성 인터넷은 버전에 따라 무시할 수 있음 → 그 폰에서는 삼성 인터넷 설정 → 실험실 → "웹사이트 다크 테마 사용" 또는 다크 모드 끄기).
- 0085 · v96: 사파리존 전설 하루 도전 횟수 제한을 끌 수 있음 — 운영자 [전설·소포] → "사파리존 전설: 하루 도전 횟수 제한하기" (지금 꺼짐 = 제한 없음).
- 0086 · v97: 운영자 [학생] → 학생 → [포켓몬 직접 주기]: 이름으로 찾기 · 단계 · 레벨 (1~100) · ✦ 반짝이는 색 · 선물 메시지 (적으면 학생 앱에 "선물이 도착했다!" 알림). 학생 목록: 표 머리글 (학번 · 이름 · 점수 · 도감 · 접속) 을 눌러 정렬, 또 누르면 순서 뒤집기 · 체크 칸 줄 맞춤.
- v98: 학생 앱 [설정] → 화면 색 (밝게 · 어둡게, 기본 밝게, 이 폰에 기억). 어둡게 = 화면 색을 뒤집고 그림 · 지도 · 배틀 무대는 원래 색 (`pixel.css` 맨 아래). 항구 시장 길 한가운데 주황 바구니 2개를 한 칸씩에 맞춤 (`python tools/build_city.py`).
- v99: 홈 밖에서도 '받기 대기' 버튼 (새 버전 적용 · 티켓 N장 · 보상 N개 받기). 사파리존에서는 지도 오른쪽 위에 떠 있고 (지도 · 조이스틱을 밀지 않음), 다른 탭에서는 내용 맨 위 한 줄. 배틀 · 잡기 중에는 눌러도 적용 안 됨 (`renderTray` in `app.js`). 박스에서 연 포켓몬 요약 · 도감 창 · 진화 창을 닫거나 진화가 끝나면 홈이 아니라 박스 (또는 그 포켓몬 요약) 로 돌아감.
- 0087~0089 · v100: 실시간 배틀 — 상태 확인 1.2초마다 + 한쪽이 행동하면 상대 폰을 바로 깨우는 신호 (Supabase Realtime broadcast `bt-<배틀 id>`, 신호가 안 와도 확인은 그대로 돎), 고르던 메뉴가 처음으로 튕기지 않음, 배틀 QR 창에서는 신청을 2초마다 확인. 상대 화면에도 반짝이는 색 (0087). 반동 턴은 교체로 피할 수 없고 역린은 2~3턴 연속 뒤 혼란 (0088). 도전과제 알은 알 주머니가 꽉 차도 받음 (0089). 기술이 4개보다 적으면 [기술] 에 '＋ 빈 칸 · 기술 배우기'. 홈 밖 '받기 대기' 버튼은 8초 뒤 사라지고 숫자가 바뀌면 다시 뜸. 두 폰 시험: `node .work/r71/t-lag.mjs wifi,slow` (임시 학번 2개 필요).
- 0090 · v101: 사파리볼을 다 쓰면 덮개로 멈추지 않고 사육사가 돌려보냄 → 항구 마을 북쪽 입구로 나와 몇 걸음 걸어 내려옴 (`safari.js` `keeperOut`). 볼 없이 사파리존에 다시 올라가도 같음. 합스 시티는 볼이 없어도 다님. 컴퓨터 상대 (전설 · 관장 · 트레이너) 는 반동 기술을 두 턴 연속으로 고르지 않음 (0090). 시험: `node .work/r71/t-noballs.mjs`.
- 0091: 2 대 2 배틀의 광역 기술 — `moves.effect.spread` (`foes` / `all`) 가 있는 기술 44개는 상대 두 마리를 모두 맞힘 (PP 는 한 번, 기술 이름도 한 번). `all` (지진 · 파도타기 …) 도 지금은 상대 둘만 (엔진이 같은 편을 대상으로 삼지 못함). 위력 0.75배 규칙은 없음. 연습 배틀 경험치: 서버 설정 `practice_exp_daily` = 100000 (사실상 제한 없음, 운영자 [설정] 에서 바꿀 수 있음).
- 0092 · 0093: 타입 면역 — 불꽃 = 화상, 얼음 = 얼음, 전기 = 마비, 독 · 강철 = 독 · 맹독 (`_bt_status`). 가루 · 포자 기술 (`effect.powder`: 독가루 · 저리가루 · 수면가루 · 버섯포자 · 목화포자) 은 풀 타입 무효, 전기자석파는 땅 타입 무효 (`_bt_move`).
- 0094: 기술머신을 쓸 수 있는 포켓몬을 원작 (1~9세대 전체) 대로 — 파일 안의 표 (기술 → 도감 번호 비트맵, 검사값 포함) 로 `learnset` 에 추가만 함. 특별 기술머신 (sp01~13) 은 원작에서 그 기술을 쓰는 포켓몬만 (근원의파동 = 가이오가 …). 표를 다시 뽑으려면 `.work/pokeapi` 자료가 필요 (git 밖).
- 0095 (v102): 사파리존 서쪽 구석 (3,27) 메타몽 마니아 — 그림 24번 (`tools/city_npcs2.py` 의 `dittofan`), 메타몽 6마리.
- v103: 볼 던지기 손봄 (`catch.js`, 예전 판 `.work/old/catch_v102.js`) — 놓는 순간의 속도는 마지막 0.11초 손가락 움직임 전체로 계산, 옆으로 놓아도 포켓몬 쪽으로 모이는 조준 (`AIM_MAX` 24° · `AIM_HELP`), 커브는 날아가며 약해짐 (`SPIN_TAU`), 쥔 볼은 위쪽 한계에서 고무줄처럼 조금 따라옴 (`HOLD_GIVE`), 볼 그림 회전 = 손가락 도는 속도. 시험: `node .work/r73/t-throw.mjs` (로그인 없이 장면만, 손짓 8가지의 명중 여부).
- 0096: 선생님 포켓몬 도감은 실제로 가진 단계만 등록 (`_seen_species`). 일반 포켓몬은 예전처럼 앞 단계 포함.
- v103: 운영자 → QR 인쇄에 [부스 안내] 버튼 — QR 바로 아래 짙은 파란 글씨 `왓슨 x 덱피 C409` (카드 · PNG 모두, 글은 `admin.js` 의 `BOOTH_TEXT`). 인쇄할 때 안내 상자가 같이 찍혀 첫 장에 카드가 1장만 나오던 것도 고침.
- 0097 · v104: 점수를 날짜로 나눔 — `profiles.score` 는 전체 점수 그대로, 첫날 점수는 `profiles.score_d1`. 나누는 시각은 `settings.score_day2_from` (지금 2026-12-22 09:00 — 서버에서 바꿈, 마이그레이션 파일의 00:00 은 처음 넣은 값). 그 시각부터 랭킹 · 내 점수 · 반별 · 대형 화면 · 운영자 최종 순위는 `전체 − 첫날` 을 쓰고, 첫날 점수는 작은 회색 글씨 (`.sc-prev`) 로 같이 보임. 시각을 바꾸거나 값을 지우면 (지우면 나누지 않음) 바로 반영. 운영자 CSV 에는 점수 · 첫날 점수 · 전체 점수가 모두 들어감. 화면만 미리 보기: `node .work/r74/t-score.mjs` (응답에 첫날 점수를 끼워 넣음, 서버 값은 안 바꿈).
- 사람 · 대사 · 표지판은 `web/js/city.js` 맨 위 표 (`GYMS` · `NPCS` · `SIGNS` · `DOORS`). 배틀 팀 · 보상은 서버 표 `city_npcs` (대사에는 없음).
- 괴담 정답과 창문 모스 부호는 저장소에 없고 서버 설정에만 있음: `settings` 의 `city_lore_answer` · `city_lore_morse`. 바꾸려면 두 값을 같이 바꾸기. 모스 부호는 점 `.` · 줄 `-` · 글자 사이 빈칸 한 칸만 씀 (예: `.- -...`) — 다른 기호 (·, ―, /) 를 쓰면 창문이 깜빡이지 않고 켜져만 있음.
- 운영자 페이지 현황판 → **👻 합스 시티 괴담 답변**: 정답자가 맨 위에 초록 줄로 나오고, 새 정답자는 [새로] 표시 + 알림 (10초마다 갱신). 부스에서 학번을 확인하고 선물 지급.
- 롤콜: 한국 시각 밤 11:30~11:50 에 항구 마을 맨 위 사감쌤에게 말 걸면 하루 한 번 보상. 그 밖의 시간에는 안내만.
- 밤낮은 기기 시계 (한국 시각) 를 따름. 시험할 때는 주소 끝에 `?cityhour=22` 처럼 시각을 붙이면 그 시각의 하늘빛으로 보임 (보이는 것만 바뀌고 롤콜 판정은 서버 시각).
- 확인 (임시 학번 020500번대를 만들어 `.work/r70/acct.json` 에 적고, `cd web && python -m http.server 8170` 을 켠 뒤):
  `node .work/r70/maps-check.mjs` (모든 지도 길 이어짐) · `node .work/r70/t2.mjs` (표지판 · 문 · 사람 · 체육관 8곳 · 괴담) · `node .work/r70/t3.mjs gym1 gym1In` (배틀 한 판) · `node .work/r70/t5.mjs` (밤 화면 390 · 1440) · `node .work/r70/t6.mjs` (모스 창문).

## 0100 포켓몬 리그 · 공지사항 (2026-12-22, v106)
- 리그: 체육관 배지 8개를 모두 가진 학생이 도시3 (학교 앞 거리) 의 트레이너 스쿨 정문에 말을 걸면 문이 열림 → 사천왕 4명 (비행 하늬 · 땅 마루 · 독 자운 · 강철 은강) → 챔피언 민호 (2 대 2).
  - 사천왕을 이겨야 왼쪽 위 문이 열림 · 리그 승부는 도망 불가 · 사천왕에게 지면 첫 방부터 · 챔피언 방까지 가면 져도 챔피언부터 · 사천왕과 챔피언은 회복약 1번 사용.
  - 챔피언을 이기면 스쿨 정문 앞으로 돌아오고 '챔피언' 칭호 + 명예의 전당. 정문으로 다시 들어가면 첫 사천왕부터 재도전 (대사가 바뀜).
  - 순서 · 승패 · 보상은 모두 서버 (`league_state` / `league_start` / `league_claim`, 표 `city_league`). 팀 · 레벨은 `city_npcs` 의 e41~e44 · champ 줄.
  - 방 그림 · 배틀 배경: `python tools/build_league.py` (원본 `art/league-src/`, `--preview` 로 확인 그림). 사람 그림: `python tools/city_npcs2.py --append` (npcs.png 25~29번).
- 공지사항: 학생 앱 위쪽 확성기 단추 (소포 단추 왼쪽). 운영자 페이지 현황 탭 "📢 공지사항" 에서 쓰기 · 고치기 · 지우기. "폰 알림으로도" 를 켜면 모든 학생에게 전체 화면 알림 1번.
- 운영자 현황 탭 "🏆 포켓몬 리그 챔피언": 챔피언을 이긴 학생 목록 (새로 생기면 알림).
- 시험: 임시 학생 (0205xx~0209xx) 에게 `city_wins` gym1~gym8 을 넣고 `node .work/r76/t-league.mjs 390 elite` (로컬 서버 8170). 끝나면 임시 학생 삭제.

## 0098 · 0099 (2026-12-22, v105)
- 0098: 실제 선생님이 배정되지 않은 꺼진 선생님 폼 ("국어 선생님 1" 같은 자리) 61개를 지움. 학생이 가진 그 폼의 포켓몬 · 티켓 · 레이드 기록은 같은 포켓몬의 일반 폼으로 옮김. 지운 줄은 서버의 `_bak0098` 표에 남아 있음 (되살릴 때 씀).
- 0099: 운영자가 포켓몬을 직접 보내면 메시지를 안 적어도 학생 앱에 "선물이 도착했다!" 전체 화면 알림이 뜸.
- 앱: 켤 때 이미 와 있던 알림 (선물 · 전설 해금) 을 바로 틀어 줌 (전에는 길게는 1분 뒤).

