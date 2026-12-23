// city v2 (2026-12-20, 0070) — v2: 시장 상인 (합스 코인으로 사기) · 체육관 순서 (1 항구 · 2 시가지 · 3~8 학교 앞 거리) · 상대 레벨 / v1: .work/old/city_v70.js
// city v1 (2026-12-20, 0068) — 합스 시티 (사파리존 남쪽 출구 너머 도시): 사람 · 문 · 표지판 · 트레이너/관장 배틀 · 롤콜 · 괴담 · 밤낮
//   지도 그림 · 칸 = tools/build_city.py 가 만든 img/city/*.png + safari-city.js (safari-maps.js 가 MAPS 에 넣음)
//   이 파일 = 누가 어디에 서서 무슨 말을 하는지 + 서버 함수 부르기. safari.js 가 api { talk, choose, ask, go } 를 넘겨 줌.
//   판정 (배틀 승패 · 보상 · 롤콜 시각 · 괴담 정답) 은 모두 서버 (0068). 여기엔 정답이 없음 — 창문 모스 부호도 서버 설정값을 받아서 깜빡임.
import { MAPS, ROOM_OF } from './safari-maps.js';
import { ROOMS } from './safari-rooms.js';
import { rpc, errorText } from './sb.js';
import { sfx, bgmPush, bgmPreload } from './sfx.js';
import { S, monById, monSp } from './state.js';
import { josa } from './ui.js';

const TS = 16;
const load = (n) => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = new URL(`../img/city/${n}`, import.meta.url).href; });

// ── 그림 (지도 2장 + 덮개 층 · 사람 19명) ──
const art = {};
export function cityArt(id) {
  const m = MAPS[id], a = m.art; let e = art[a];
  if (e?.retry && Date.now() > e.retry) e = null;
  if (!e) {
    e = art[a] = { maps: null, retry: 0 };
    Promise.all([load(`${a}-0.png`), load(`${a}-1.png`), m.kind === 'city' ? load(`${a}-over.png`) : null])
      .then((r) => { e.maps = r; }).catch(() => { e.retry = Date.now() + 5000; });
  }
  return e.maps;
}
let npcImg = null, npcAsked = false;
export function npcSheet() {
  if (!npcAsked) { npcAsked = true; load('npcs.png').then((i) => { npcImg = i; }).catch(() => { npcAsked = false; }); }
  return npcImg;
}
let roomImg = null, roomAsked = false;                         // 0109 건물 안 사람 (방 그림에서 오려 낸 7명)
export function roomSheet() {
  if (!roomAsked) { roomAsked = true; load('rooms-npcs.png').then((i) => { roomImg = i; }).catch(() => { roomAsked = false; }); }
  return roomImg;
}

// ── 한국 시각 (밤낮 · 금요일 특식 대사). 시험: 주소에 ?cityhour=22 (그림 · 대사만 바뀜 — 롤콜 판정은 서버 시각) ──
const DEV_HOUR = (() => { try { const v = new URLSearchParams(location.search).get('cityhour'); return v == null || v === '' || !Number.isFinite(Number(v)) ? null : Number(v); } catch { return null; } })();
export function kstNow() {
  const d = new Date(Date.now() + 9 * 3600e3);
  return { h: DEV_HOUR ?? d.getUTCHours() + d.getUTCMinutes() / 60, dow: d.getUTCDay() };
}
// 시각 → 하늘빛 [시, r, g, b, 짙기]
const SKY = [[0, 14, 22, 66, 0.5], [5, 14, 22, 66, 0.5], [6.2, 90, 70, 110, 0.26], [7.3, 255, 220, 180, 0], [16.8, 255, 200, 140, 0], [18.2, 200, 96, 48, 0.2], [19.4, 60, 40, 96, 0.38], [20.4, 14, 22, 66, 0.5], [24, 14, 22, 66, 0.5]];
export function cityLight() {
  const { h } = kstNow();
  let i = 0; while (i < SKY.length - 2 && h >= SKY[i + 1][0]) i++;
  const a = SKY[i], b = SKY[i + 1], k = Math.min(1, Math.max(0, (h - a[0]) / (b[0] - a[0] || 1)));
  const mix = (j) => a[j] + (b[j] - a[j]) * k;
  return { rgb: `${Math.round(mix(1))},${Math.round(mix(2))},${Math.round(mix(3))}`, a: mix(4), lit: h >= 18.6 || h < 6.4 };
}
// 모스 부호 문자열 ('.- ...') → 0.3초 단위 켜짐/꺼짐 표
let morseKey = null, morseLine = null;
function morseTimeline(code) {
  if (code === morseKey) return morseLine;
  morseKey = code; morseLine = null;
  if (typeof code !== 'string' || !/^[.\- ]+$/.test(code)) return null;
  const t = [];
  for (const letter of code.trim().split(/\s+/)) {
    for (const c of letter) { for (let i = 0; i < (c === '-' ? 3 : 1); i++) t.push(1); t.push(0); }
    t.push(0, 0, 0);
  }
  for (let i = 0; i < 12; i++) t.push(0);      // 한 바퀴 끝 — 길게 쉼
  return (morseLine = t);
}
const lampsOf = (m) => (m._lamps ||= m.rows.flatMap((r, y) => [...r].map((c, x) => (c === 'L' ? [x, y] : null)).filter(Boolean)));
// 도시 바깥 지도 위에: 하늘빛 + (밤) 가로등 불빛 + 깜빡이는 창문
export function drawCityLight(g, m, camX, camY, VW, VH, now) {
  if (m.kind !== 'city') return;
  drawShip(g, camX, camY, now); drawSparkles(g, m, camX, camY, now);
  const L = cityLight();
  if (L.a > 0.005) { g.fillStyle = `rgba(${L.rgb},${L.a.toFixed(3)})`; g.fillRect(0, 0, VW, VH); }
  if (m.morse) {            // 깜빡이는 창문: 낮에도 깜빡이고 (축제는 낮), 밤에는 더 환하게
    const tl = morseTimeline(cs?.morse);
    const on = tl ? tl[Math.floor(now / 340) % tl.length] === 1 : L.lit;
    if (on) {
      for (const [wx, wy, ww, wh] of m.morse.wins) {
        const X = m.morse.x + wx - camX, Y = m.morse.y + wy - camY;
        if (L.lit) { g.fillStyle = 'rgba(255,232,140,.20)'; g.fillRect(X - 2, Y - 2, ww + 4, wh + 4); }
        g.fillStyle = L.lit ? '#ffe890' : '#fff6c8'; g.fillRect(X + 1, Y + 1, ww - 2, wh - 2);
        g.fillStyle = L.lit ? '#fff8d8' : '#ffffff'; g.fillRect(X + 1, Y + 1, ww - 2, 1);
      }
    }
  }
  if (!L.lit) return;
  for (const [x, y] of lampsOf(m)) {
    const cx = x * TS + 8 - camX, cy = y * TS - 10 - camY;
    if (cx < -24 || cy < -24 || cx > VW + 24 || cy > VH + 24) continue;
    g.fillStyle = 'rgba(255,220,120,.10)'; g.fillRect(cx - 18, cy - 12, 36, 34);
    g.fillStyle = 'rgba(255,226,140,.14)'; g.fillRect(cx - 12, cy - 8, 24, 24);
    g.fillStyle = 'rgba(255,236,170,.22)'; g.fillRect(cx - 6, cy - 5, 12, 14);
    g.fillStyle = '#fff4c0'; g.fillRect(cx - 2, cy - 3, 4, 5);
  }
}

// ── 서버 상태 (이긴 사람 · 오늘 롤콜 · 모스 부호) ──
let cs = null; const wins = new Set(); let csAt = 0;
export async function refreshCity(force = false) {
  if (!S.online || (!force && Date.now() - csAt < 60000)) return;
  csAt = Date.now();
  try { cs = await rpc('city_state', {}); wins.clear(); for (const w of cs?.wins || []) wins.add(w); } catch { csAt = 0; }
}

// ── 0074 이스터에그: 이 기기에 남는 기억 (읽은 표지판 · 말 건 횟수) + 이번에 켠 동안의 횟수 ──
const EGG_KEY = 'hafs.city.eggs';
const egg = (() => { try { return JSON.parse(localStorage.getItem(EGG_KEY)) || {}; } catch { return {}; } })();
const eggSave = () => { try { localStorage.setItem(EGG_KEY, JSON.stringify(egg)); } catch { /* 저장 못 해도 놀이는 계속 */ } };
const seen = {};                                              // 이번에 켠 동안 사람마다 말 건 횟수
const bump = (k) => (seen[k] = (seen[k] || 0) + 1);
const SIGN5 = ['ja', 'zh', 'de', 'es', 'fr'];
const kstDate = () => { const d = new Date(Date.now() + 9 * 3600e3); return { mo: d.getUTCMonth() + 1, day: d.getUTCDate() }; };
const isNight = () => { const { h } = kstNow(); return h >= 19.4 || h < 6.2; };
// 실제 시각에 따라 앞에 붙는 한마디 (없으면 null)
function timeLine() {
  const { h } = kstNow(), { mo, day } = kstDate();
  if (h < 5) return '이 시간에 왜 밖에 있어? 약속의 글 받는다!';
  if (h >= 23.25 && h < 23.5) return '빨리 들어가, 사감쌤 오신다!';
  if (h >= 6 && h < 8) return '기상 음악 들었어? 아직도 귓가에 맴돌아…';
  if (h >= 21 && h < 23.25) return '야자 끝났어? 오늘도 고생했다!';
  if (mo === 12 && day === 22) return '오늘 축제래! 부스 다 돌았어?';
  return null;
}
const timed = (lines) => () => [timeLine(), ...lines].filter(Boolean);
const pick = (a) => a[Math.floor(Math.random() * a.length)];

// ── 체육관 8곳: 타입 · 관장 (모두 '아래 트레이너 스쿨' 졸업생) ──
const GYMS = {
  gym1: { type: '물', map: 'cityHarbor', lv: 44, n: 4, leader: '해나', spr: 11, tspr: [7, 8, 4],
    before: ['어서 와! 나는 항구 체육관 관장 해나.', '저 아래 트레이너 스쿨 다닐 때는 새벽마다 수영장에서 살았지. 그때 익힌 물살, 한번 받아 볼래?'],
    win: ['후아… 시원하게 졌다! 파도를 타는 법을 아는구나.', '스쿨 후배들이 요즘 이렇게 강하다니, 선배로서 뿌듯한걸.', '나 때는 롤콜이 11시였는데 말이야… 아, 선배 티 냈나?'],
    after: ['다음 체육관도 힘내! 바다는 언제나 네 편이야.'] },
  gym2: { type: '격투', map: 'cityDown', lv: 46, n: 4, leader: '무진', spr: 23, tspr: [10, 13, 16],
    before: ['도장에 들어올 땐 인사부터! …좋아, 자세가 됐군.', '스쿨 체육대회 줄다리기에서 3년 내내 맨 앞에 섰던 무진이다. 온 힘으로 와라!'],
    win: ['크윽… 깨끗한 한 판이었다!', '힘만으로는 안 된다는 걸, 스쿨 시절 선생님께 배웠는데… 오늘 네게 다시 배웠다.', '우리 기수 때는 체육대회가 끝나면 다 같이 급식실로 뛰었지. 요즘도 그러나?'],
    after: ['수련은 매일 조금씩이다. 급식도 남기지 말고!'] },
  gym3: { type: '고스트', map: 'citySchool', lv: 48, n: 4, leader: '새벽', spr: 14, tspr: [9, 15, 12],
    before: ['…쉿. 여긴 영혼의 탑이야. 발소리를 줄여 줘.', '스쿨 기숙사에서 롤콜 뒤에 몰래 괴담을 모으던 게 나야. 밤의 포켓몬을 보여 줄게.'],
    win: ['…사라지는 건 내 쪽이었네.', '밤에 깜빡이는 창문 얘기, 들어 봤어? 그 소문… 꽤 오래된 거야.', '내가 다닐 땐 괴담이 일곱 개였는데, 요즘은 몇 개야?'],
    after: ['어두운 곳일수록 천천히 걸어. 그게 요령이야.'] },
  gym4: { type: '불꽃', map: 'citySchool', lv: 50, n: 5, leader: '노을', spr: 10, tspr: [4, 7, 13],
    before: ['뜨겁지? 여기 바닥은 식을 날이 없어!', '스쿨 축제 때 무대 조명 담당이었던 노을이야. 제일 뜨거운 순간을 만들어 보자!'],
    win: ['와, 다 타 버렸다… 완패야!', '축제 마지막 밤 불꽃놀이 같았어. 이런 배틀, 오랜만이야.', '우리 때 축제는 운동장이 좁아 보일 정도였다니까. 라떼는 말이야… 미안, 미안.'],
    after: ['열정은 꺼지지 않게, 가끔은 쉬어 가면서!'] },
  gym5: { type: '풀', map: 'citySchool', lv: 52, n: 5, leader: '이든', spr: 12, tspr: [6, 16, 10],
    before: ['온실에 온 걸 환영해. 꽃은 밟지 말아 줘.', '스쿨 뒷산 산책로를 매일 걷던 이든이야. 느긋해 보여도 뿌리는 깊단다.'],
    win: ['후후, 훌륭하게 꺾였네.', '시험 기간에 지치면 스쿨 뒷산에 가 보렴. 바람이 답을 알려 줄 때가 있어.', '선배들이 심은 나무가 아직 뒷산에 있을 거야. 우리 기수 나무는 제일 왼쪽!'],
    after: ['천천히 자라는 나무가 오래 간단다.'] },
  gym6: { type: '전기', map: 'citySchool', lv: 54, n: 5, leader: '찬솔', spr: 13, tspr: [1, 5, 18],
    before: ['찌릿! 조심해, 울타리에 전기가 흘러.', '스쿨 과학 동아리에서 밤새 회로를 굽던 찬솔이야. 내 계산이 맞는지 볼까?'],
    win: ['계산 밖이야…! 완전히 감전됐어.', '동아리방에서 친구들이랑 뭔가 만들던 밤이 제일 재밌었지. 너도 그런 친구들 있지?', '내 기수 동아리방 비밀번호, 아직 그대로려나….'],
    after: ['실패한 실험도 기록해 둬. 그게 제일 큰 자산이야.'] },
  gym7: { type: '페어리', map: 'citySchool', lv: 57, n: 6, leader: '루나', spr: 15, tspr: [8, 9, 6],
    before: ['어서 와, 별빛 정원에 온 걸 환영해.', '스쿨에서 외국어를 다섯 개나 배웠더니, 포켓몬의 속삭임까지 들리더라. 요정들의 춤, 따라올 수 있겠니?'],
    win: ['어머, 내 요정들이 네 편을 들고 싶어 하네.', '말이 달라도 마음은 통해. 도시 곳곳의 외국어 표지판, 다 읽어 봤니?', '우리 기수는 전공어 시간마다 사전을 통째로 들고 다녔단다.'],
    after: ['반짝이는 건 별만이 아니야. 네가 방금 보여 줬잖아.'] },
  gym8: { type: '드래곤', map: 'citySchool', lv: 60, n: 6, leader: '용준', spr: 17, tspr: [3, 18, 11],
    before: ['마지막 체육관에 온 걸 환영한다.', '저 아래 스쿨의 1기 졸업생, 용준이다. 그 문을 나선 뒤로 진 적이 손에 꼽지.', '후배여, 네 모든 것을 보여 다오!'],
    win: ['…훌륭하다. 용의 포효도 네 앞에서는 잦아드는군.', '스쿨 정문 앞에 서 보았느냐? 지금도 안에서는 새 트레이너들이 자라고 있다. 너처럼 말이지.', '1기 때는 건물이 하나뿐이었다. 지금 후배들은 복 받은 줄 알아라.'],
    after: ['정상에 올라도 배움은 끝나지 않는다. 또 오너라.'] },
};
const TR_LINE = {
  물: [['수영 다음엔 배틀이지!'], ['앗, 물 먹었다…!'], ['관장님은 훨씬 깊은 물이야.']],
  격투: [['기합! 한 판 붙자!'], ['으악, 한 방에…!'], ['관장님의 정권은 이 정도가 아니야.']],
  고스트: [['…뒤에 누가 있는 것 같지 않아?'], ['히익, 내가 놀랐네!'], ['관장님은 탑 꼭대기에 계셔…']],
  불꽃: [['몸 좀 풀까? 뜨겁게!'], ['앗 뜨거, 내가 졌어!'], ['관장님의 불꽃은 진짜야. 조심해!']],
  풀: [['꽃 구경만 하고 갈 순 없지!'], ['시들었다…'], ['관장님은 온실 가장 안쪽에 계셔.']],
  전기: [['충전 완료! 간다!'], ['방전…'], ['울타리 사이 틈을 잘 찾아 봐.']],
  페어리: [['반짝반짝! 요정의 힘을 보여 줄게!'], ['어머, 별이 떨어졌네…'], ['관장님의 정원은 미로 맨 안쪽이야.']],
  드래곤: [['여기까지 온 실력, 보여 줘!'], ['크으, 강하다!'], ['관장님은 스쿨의 전설이셔.']],
};
// 배지: 체육관 1~8 (img/city/badges.png 한 칸 48px — 직접 준비한 배지 그림에서 뽑음)
export const BADGE_NAMES = ['물결 배지', '주먹 배지', '혼불 배지', '불꽃 배지', '새잎 배지', '번개 배지', '별빛 배지', '용의 배지'];
export const cityBadges = () => Object.keys(GYMS).map((g) => wins.has(g));
const TEAM_NEED = '배틀하려면 먼저 포켓몬을 모아야 해요!';

// ── 사람들: 지도 → [{ id, pt (자리 이름), spr (그림 번호), role, … }] ──
const lunchLines = (i) => () => {
  const { h, dow } = kstNow(), special = dow === 5 && h >= 17 && h < 20;
  if (special) return [
    ['금요일 저녁이라 다들 집에 갔잖아. 이런 날은 특식이 나온대!', '오늘은 피자래, 피자! 한 판을 둘이서 먹을 수도 있어.'],
    ['치킨 냄새 나지 않아? 금요일 저녁 급식은 남은 사람들만의 특권이야.'],
    ['사람이 적으니까 줄도 짧고… 피자에 치킨까지. 잔류하길 잘했다!'],
    ['조리사 선생님이 "오늘은 많이 먹어라" 하시면서 치킨을 한 조각 더 주셨대.'],
    ['금요일 저녁 급식실은 조용해서 좋아. 피자는 식기 전에 먹어야지!'],
  ][i];
  return [
    ['급식 줄이야. 새치기는 안 돼!', '오늘 메뉴는 제육볶음이래. 벌써 배고프다…'],
    ['점심 종 치자마자 뛰어왔는데 벌써 줄이 이만큼이야.'],
    ['금요일 저녁에는 애들이 많이 나가서, 가끔 피자나 치킨 같은 특식이 나온대. 그날만 기다려.'],
    ['급식실 아주머니 손이 크셔서 좋아. "더 주세요" 하면 진짜 더 주셔.'],
    ['줄 서서 친구랑 떠드는 시간이 은근히 제일 재밌어.'],
  ][i];
};
const NPCS = {
  cityHarbor: [
    { id: 'rollcall', pt: 'rollcall', spr: 19, role: 'rollcall' },
    ...[7, 8, 10, 4, 13].map((spr, i) => ({ id: `lunch${i}`, pt: `lunch${i}`, spr, role: 'say', lines: lunchLines(i) })),
    { id: 'booth', pt: 'booth', spr: 12, role: 'say', lines: ['어서 와! 여긴 축제의 왓슨과 덱피 부스를 본떠 만든 미니어처 부스야.', '파란 천막, 판매대, 바구니까지 똑같이 줄여 놨지. 진짜 부스는 축제장에 있으니 꼭 들러 줘!'] },
    { id: 'shop1', pt: 'shop1', spr: 2, role: 'shop', name: '약 상인', lines: ['어서 와! 상처약부터 회복약까지, 여행길에 필요한 약은 다 있어.', '쉬는 시간 10분 안에 매점을 다녀가는 게 기술이지. 줄은 종 치기 전에 서는 거야!'] },
    { id: 'shop2', pt: 'shop2', spr: 8, role: 'shop', name: '열매 상인', lines: ['싱싱한 나무열매 있어요! 포켓몬에게 지니게 하면 배틀에서 든든하답니다.'] },
    { id: 'shop3', pt: 'shop3', spr: 16, role: 'shop', name: '도구 상인', lines: ['귀한 물건만 골라 놨지. 값은 좀 나가도 제값을 한다고!', '손님, 특별히 500코인에 잉어킹을…', '…농담이야, 농담! 그런 건 안 팔아.'] },
    { id: 'granny', pt: 'granny', spr: 20, role: 'say', lines: ['이 시장은 항구가 생길 때부터 있었단다.', '밤에 배가 조용히 나가는 걸 보고 "항구의 그림자"라고들 하지. 호호.'] },
    { id: 'fisher', pt: 'fisher', spr: 1, role: 'say', lines: ['낚싯대를 드리우고 있으면 시간 가는 줄 몰라.', '사파리존 연못도 좋지만, 바다 냄새는 여기가 최고야.'] },
    { id: 'sailor', pt: 'sailor', spr: 5, role: 'say', lines: ['배는 해 지고 나서 떠나. 밤바다가 잔잔하거든.', '어두울 때 등대 광장 북쪽 끝에서 보면 그림자만 스르륵 움직이는 것 같대.'] },
    { id: 'kid', pt: 'kid', spr: 7, role: 'say', lines: timed(['빨간 줄무늬 둥근 지붕 건물은 전부 체육관이야! 이 도시에 여덟 개나 있대.', '항구에 하나, 시가지에 하나, 학교 앞 거리에 여섯 개. 뒤로 갈수록 관장님이 강해진대.', '다 이기면… 음, 엄청 대단한 사람이 되는 거야!']) },
    { id: 'club', pt: 'club', spr: 12, role: 'say', lines: ['축제 부스는 다 돌아봤어? 나는 왓슨이랑 덱피 부스가 제일 재밌더라.', '이 도시도 그 동아리 부원들이 한 땀 한 땀 찍어서 만들었대. 지나가다 보이면 꼭 들러 봐!'] },
    // 0071: 트레이너는 도시 길 위에 없음 — 모래사장에만 (자리 = tools/build_city.py 의 trainer1 · trainer2 · tbeach3)
    { id: 'trainer1', pt: 'trainer1', spr: 11, role: 'trainer', title: '물놀이 소년', name: '하준',
      before: ['모래사장에서 눈이 마주쳤다? 그럼 배틀이지!'], win: ['으아, 파도처럼 밀렸네. 좋은 승부였어!'], after: ['모래사장에선 맨발이 최고야! 신발은 가방에 넣어 두라고.', '항구 체육관은 마을 맨 위쪽이야. 물 타입 조심해!'] },
    { id: 'trainer2', pt: 'trainer2', spr: 21, role: 'trainer', title: '낚시꾼', name: '동해',
      before: ['입질이 없어 심심하던 참이야. 한 판 어때?'], win: ['허허, 대어를 낚은 건 자네 쪽이구먼.'], after: ['모래사장을 지나 남쪽 돌계단으로 올라가면 시가지란다.'] },
    { id: 'tbeach3', pt: 'tbeach3', spr: 4, role: 'trainer', title: '모래성 장인', name: '소라',
      before: ['내 모래성 밟지 마! …어, 트레이너네? 그럼 승부야!'], win: ['모래성도 배틀도 무너졌다…'], after: ['밤에 등대 광장 북쪽 끝, 바다 바로 앞에 서 있어 봐. 배 그림자가 스르륵 지나가는 게 보여.'] },
    { id: 'giver1', pt: 'giver1', spr: 6, role: 'gift', lines: ['처음 보는 얼굴이네! 합스 시티는 처음이지?', '이거 가져가. 체육관에 도전하려면 필요할 거야.'], again: ['상처약은 아껴 쓰지 말고, 필요할 때 바로 써!'] },
  ],
  cityDown: [
    { id: 'lore', pt: 'lore', spr: 14, role: 'lore' },
    { id: 'oldman', pt: 'oldman', spr: 0, role: 'say', lines: ['이 분수는 도시가 생길 때 세운 거라네.', '밤이 되면 가로등이 켜져서 더 근사하지. 한번 와서 보게.'] },
    { id: 'girl', pt: 'girl', spr: 6, role: 'say', lines: timed(['시청 앞 표지판 봤어? 프랑스어로 쓰여 있더라.', '이 도시엔 일본어, 중국어, 독일어, 스페인어 표지판도 있대. 다 찾아볼 거야!']) },
    { id: 'giver2', pt: 'giver2', spr: 8, role: 'gift', lines: ['공원에서 쉬는 중이야. 너도 좀 쉬어 가.', '이거, 포켓몬 기술이 바닥났을 때 써.'], again: ['공원 꽃이 예쁘지? 밤에는 가로등 아래가 명당이야.'] },
    { id: 'clerk', pt: 'clerk', spr: 1, role: 'say', lines: ['시청 직원입니다. 오늘 시청은 쉬는 날이에요.', '시청 문 옆 액자는 보셨나요? 옛날 등대지기들이 쓰던 모스 부호표랍니다.', '합스 시티 관광이라면 항구 시장, 분수 광장, 그리고 남쪽 체육관 거리를 추천합니다.'] },
    { id: 'walker', pt: 'walker', spr: 13, role: 'say', lines: timed(['시가지 체육관 관장님은 격투 타입을 쓴대. 도장에서 기합 소리가 들려!']) },
    { id: 'exam', pt: 'exam', spr: 9, role: 'say', lines: ['말 걸지 마… 내일 수학 시험이야.'] },
    { id: 'tip', pt: 'tip', spr: 0, role: 'say', lines: () => [pick(['기술은 네 개까지 배울 수 있대!', '포켓몬이 쓰러지면 싸울 수 없대! 놀랍지?', '풀숲에 들어가면 야생 포켓몬이 나온대!', '가방에 든 물건은 꺼내서 쓸 수 있대!', '체육관 관장을 이기면 배지를 준대!']), '…다들 아는 얘기라고? 그래도 중요한 거란다.'] },
    { id: 'lingo', pt: 'lingo', spr: 15, role: 'say', lines: () => [[
      'こんにちは！ (일본어) 안녕하세요!', '你好！ (중국어) 안녕하세요!', 'Guten Tag! (독일어) 안녕하세요!', '¡Hola! (스페인어) 안녕!', 'Bonjour ! (프랑스어) 안녕하세요!',
    ][(bump('lingoN') - 1) % 5], '말을 걸 때마다 다른 전공어로 인사하는 게 내 취미야.'] },
  ],
  citySchool: [
    { id: 'grad', pt: 'grad', spr: 9, role: 'say', lines: () => [...(cs?.gen ? [`오, ${cs.gen}기구나! 나는 한참 위 기수야. 반갑다, 후배!`] : []), '오랜만에 모교에 와 봤어. 정문은 하나도 안 변했네.', '저기 왼쪽 표지판 옆에 내가 후배들한테 쓴 편지를 붙여 뒀어. 시간 나면 읽어 봐.'] },
    { id: 'freshman', pt: 'freshman', spr: 7, role: 'say', lines: ['나, 내년에 이 스쿨에 들어가는 게 꿈이야!', '체육관 관장님들이 전부 여기 졸업생이래. 멋지지 않아?'] },
    { id: 'guard', pt: 'guard', spr: 0, role: 'say', lines: () => (SIGN5.every((k) => egg.signs?.[k])
      ? ['도시의 외국어 표지판을 전부 읽고 왔다고?', '5개 국어를 다 읽었다고? 역시 이 스쿨 학생답네!']
      : ['여기는 트레이너 스쿨 정문이란다.', '지금은 안에서 신입생을 뽑는 중이라 외부인은 못 들어가. 미안하구나.']) },
    { id: 'giver3', pt: 'giver3', spr: 15, role: 'gift', lines: ['체육관 여섯 곳이 한 거리에! 여긴 도전자들의 거리야.', '이거 받아. 연달아 도전하려면 든든해야지.'], again: ['맨 위 줄이 고스트 · 불꽃, 가운데 줄이 풀 · 전기, 아랫줄이 페어리 · 드래곤 체육관이야. 아래로 갈수록 강해져!', '마지막 두 체육관은 만만치 않대. 약은 항구 시장에서 살 수 있어!'] },
    { id: 'jogger', pt: 'jogger', spr: 10, role: 'say', lines: timed(['헉, 헉… 스쿨 담장을 따라 한 바퀴 도는 중이야.', '정문은 남쪽이야. 이 길을 따라 쭉 내려가면 돼.']) },
    { id: 'parcel', pt: 'parcel', spr: 7, role: 'say', lines: ['택배 왔다는 문자 받았어? 나는 벌써 세 번째 확인하러 가는 중이야.', '세탁실 건조기는 지금 가면 자리 없을걸. 밤늦게 가는 게 요령이야.'] },
    { id: 'artist', pt: 'artist', spr: 14, role: 'say', lines: ['스쿨 건물을 그리는 중이야. 주황빛 벽이 노을이랑 잘 어울리거든.', '해 질 무렵에 와 봐. 도시 전체가 물들어.'] },
  ],
};
// 0071 사파리존 트레이너: 풀숲이 아닌 넓은 빈터에 서 있음 (길을 막지 않음)
Object.assign(NPCS, {
  safari: [
    { id: 'trainer3', at: [40, 7], spr: 7, role: 'trainer', title: '곤충채집 소년', name: '준서',
      before: ['풀숲에서 벌레 포켓몬을 잔뜩 잡았어! 구경할래?'], win: ['내 벌레들이… 더 키워서 올게!'], after: ['북동쪽 풀숲은 벌레 포켓몬 천국이야.'] },
    { id: 'trainer4', at: [24, 12], spr: 9, role: 'trainer', title: '소풍 온 소녀', name: '서연',
      before: ['도시락 먹기 전에 가볍게 한 판 할까?'], win: ['졌지만 재밌었어! 도시락 같이 먹을래?'], after: ['연못가는 바람이 시원해서 소풍 오기 딱 좋아.'] },
    { id: 'trainer5', at: [32, 22], spr: 18, role: 'trainer', title: '엘리트 트레이너', name: '도윤',
      before: ['사파리존 한복판을 지나가려면 나부터 이겨야지.', '실력을 보여 줘!'], win: ['훌륭해. 합스 시티 체육관에도 도전해 볼 만하겠어.'], after: ['맨 아래 출구로 나가면 합스 시티야. 체육관이 여덟 곳이나 있지.'] },
    { id: 'yadon', at: [60, 35], spr: 6, role: 'trainer', title: '야돈 애호가', name: '분홍',
      before: ['야돈... 정말 사랑스럽지 않니?', '이 멍한 얼굴, 느긋한 꼬리… 우리 야돈들 좀 볼래?'], win: ['야돈들이… 지고도 눈치를 못 챘어. 그래서 더 사랑스러워!'], after: ['야돈은 연못가에서 꼬리로 낚시를 한대. 하루 종일 봐도 안 질려…'] },
    { id: 'ditto', at: [3, 27], spr: 24, role: 'trainer', title: '메타몽 마니아', name: '보라',
      before: ['메타몽… 뭐든지 될 수 있다는 거, 멋지지 않니?', '말랑말랑 보랏빛… 우리 메타몽 여섯 마리를 소개할게!'], win: ['내 메타몽들이 네 포켓몬으로 변신했는데도 졌어… 진짜가 더 세구나!'], after: ['메타몽은 웃는 얼굴까지는 못 바꾼대. 점 두 개랑 선 하나… 그게 제일 귀여워.'] },
  ],
  beach: [
    { id: 'trainer6', at: [18, 6], spr: 22, role: 'trainer', title: '수영 선수', name: '바다',
      before: ['준비 운동은 끝났어? 그럼 승부다!'], win: ['어푸푸… 완전히 물 먹었네!'], after: ['바닷길 끝에는 신기한 섬들이 있대.'] },
    // 0079 추가 (길 가장자리 — 막아도 길이 모두 이어지는 칸)
    { id: 'tbeach4', at: [39, 2], spr: 22, role: 'trainer', title: '튜브 소년', name: '물결',
      before: ['튜브만 있으면 어디든 갈 수 있어! 승부도 둥둥!'], win: ['어어, 튜브에 바람이 빠졌어…'], after: ['파도가 높은 날엔 모래사장에서만 놀아야 해.'] },
  ],
  beach2: [
    { id: 'trainer7', at: [21, 6], spr: 5, role: 'trainer', title: '뱃사람', name: '선우',
      before: ['바다 사나이는 승부를 피하지 않는다!'], win: ['크하하, 시원하게 졌다!'], after: ['항구 마을에 가면 내 배도 구경해 봐.'] },
    // 0079 추가 (길 가장자리 — 막아도 길이 모두 이어지는 칸)
    { id: 'tbeach5', at: [52, 6], spr: 0, role: 'trainer', title: '낚시꾼', name: '강태',
      before: ['오늘은 대어를 낚았지! …잉어킹이긴 하지만.'], win: ['튀어오르기만 하다 끝났구먼.'], after: ['잉어킹도 끈기 있게 키우면 무시무시해진다네.'] },
    { id: 'tbeach6', at: [39, 2], spr: 16, role: 'trainer', title: '서퍼', name: '파랑',
      before: ['큰 파도가 오기 전에 한 판 타 볼까!'], win: ['완전히 휩쓸렸어. 좋은 파도였다!'], after: ['바닷길 끝 섬들은 파도가 잔잔한 날에만 보여.'] },
  ],
  flowerIsle: [
    { id: 'tflower', at: [7, 10], spr: 15, role: 'trainer', title: '꽃집 아가씨', name: '다인',
      before: ['꽃은 밟지 않기! 대신 배틀은 환영이야.'], win: ['꽃잎처럼 흩날렸네…'], after: ['이 섬의 꽃밭에는 수줍은 포켓몬이 숨어 있대.'] },
  ],
  desert: [
    { id: 'tdesert', at: [47, 12], spr: 1, role: 'trainer', title: '유적 탐험가', name: '지후',
      before: ['모래바람 속에서 만나다니 인연이군. 한 판 하세!'], win: ['허허, 유적보다 놀라운 실력이야.'], after: ['모래 밑 어딘가에 고대 유적 입구가 있다네.'] },
    // 0079 추가 (길 가장자리 — 막아도 길이 모두 이어지는 칸)
    { id: 'tdesert2', at: [2, 14], spr: 21, role: 'trainer', title: '사막 여행자', name: '모래',
      before: ['물통은 비었지만 승부욕은 가득이야!'], win: ['으, 목마른 데다 지기까지…'], after: ['선인장 그늘에서 쉬면 조금은 시원해.'] },
    { id: 'tdesert3', at: [24, 3], spr: 19, role: 'trainer', title: '고고학자', name: '유물',
      before: ['쉿, 화석이 깨어나는 소리가 들리나? 한 수 보여 주지.'], win: ['내 화석들이 다시 잠들어 버렸군.'], after: ['이 모래 밑에는 아주 오래된 포켓몬의 흔적이 묻혀 있다네.'] },
    { id: 'tdesert4', at: [30, 19], spr: 18, role: 'trainer', title: '오아시스 지킴이', name: '샘',
      before: ['오아시스 물은 이긴 사람만 마실 수 있어. 농담이야, 그래도 한 판!'], win: ['졌으니 물은 네가 먼저 마셔.'], after: ['모래바람이 심한 날엔 고글이 필수야.'] },
  ],
  snow: [
    { id: 'tsnow', at: [20, 22], spr: 13, role: 'trainer', title: '스키 선수', name: '하얀',
      before: ['추울 땐 움직여야지! 배틀로 몸 좀 녹이자!'], win: ['으으, 졌더니 더 춥다…'], after: ['저 얼음판 위에서는 미끄러지니까 조심해!'] },
    // 0079 추가 (길 가장자리 — 막아도 길이 모두 이어지는 칸)
    { id: 'tsnow2', at: [32, 17], spr: 11, role: 'trainer', title: '눈사람 장인', name: '송이',
      before: ['눈사람 만들다 손이 꽁꽁… 배틀로 녹이자!'], win: ['내 눈사람처럼 와르르 무너졌네.'], after: ['눈사람 코는 당근이 최고야. 포켓몬이 자꾸 먹어서 문제지만.'] },
    { id: 'tsnow3', at: [5, 10], spr: 14, role: 'trainer', title: '스노보더', name: '겨울',
      before: ['이 슬로프는 내 구역이야. 내려가려면 한 판 붙자!'], win: ['완전히 미끄러졌네… 멋진 승부였어.'], after: ['얼음판에서는 멈추고 싶은 곳 앞에 바위가 있는지 먼저 봐.'] },
  ],
  lava: [
    { id: 'tlava', at: [16, 20], spr: 10, role: 'trainer', title: '불꽃 곡예사', name: '태양',
      before: ['뜨거운 무대에 온 걸 환영해! 쇼 타임!'], win: ['앗 뜨거, 오늘 주인공은 너였네!'], after: ['용암 가까이는 가지 마. 신발 밑창이 녹아!'] },
    // 0079 추가 (길 가장자리 — 막아도 길이 모두 이어지는 칸)
    { id: 'tlava2', at: [36, 10], spr: 23, role: 'trainer', title: '대장장이', name: '무쇠',
      before: ['쇠는 뜨거울 때 두드려라! 승부도 마찬가지!'], win: ['크으, 내가 두드려 맞았군.'], after: ['여기 돌은 열을 오래 품어서 대장간에 딱이야.'] },
    { id: 'tlava3', at: [37, 26], spr: 2, role: 'trainer', title: '화산 연구원', name: '마그',
      before: ['용암 온도를 재던 중인데… 네 실력도 재 볼까?'], win: ['측정 불가! 기록해 둬야겠어.'], after: ['굳은 지 얼마 안 된 돌은 밟으면 가라앉으니 조심해.'] },
  ],
  maze1: [
    { id: 'tcave', at: [9, 24], spr: 1, role: 'trainer', title: '등산가', name: '바위',
      before: ['동굴에서 사람을 만나다니 반갑구먼! 인사 대신 한 판 어때?'], win: ['허허, 바위처럼 단단한 실력이야.'], after: ['이 동굴은 길이 헷갈리니 벽을 따라 걷게나.'] },
  ],
  dragon: [
    { id: 'tden', at: [10, 5], spr: 17, role: 'trainer', title: '용 조련사', name: '가온',
      before: ['용의 굴에 들어온 이상, 용의 시험을 받아야지!'], win: ['용들도 너를 인정한 모양이군.'], after: ['굴 깊은 곳에는 아주 오래된 용이 잠들어 있다고 해.'] },
  ],
  skyHill: [
    { id: 'tsky', at: [16, 7], spr: 16, role: 'trainer', title: '새 조련사', name: '하늘',
      before: ['여기까지 올라오다니! 하늘의 승부를 받아 줘!'], win: ['내 새들보다 높이 나는구나…'], after: ['맑은 날엔 여기서 합스 시티 등대까지 보여.'] },
  ],
});
// 체육관 안 트레이너 이름 (체육관마다 3명)
const GYM_TR_NAMES = { gym1: ['민지', '수호', '유나'], gym2: ['강산', '태권', '다솜'], gym3: ['미루', '은별', '그림'], gym4: ['열음', '불새', '단비'],
  gym5: ['새싹', '잎새', '가람'], gym6: ['번개', '전율', '빛나'], gym7: ['별이', '꽃님', '달래'], gym8: ['비룡', '여의', '승천'] };
for (const [gid, G] of Object.entries(GYMS)) {
  const L = TR_LINE[G.type], TN = GYM_TR_NAMES[gid];
  NPCS[`${gid}In`] = [
    { id: gid, pt: 'leader', spr: G.spr, role: 'leader', title: '체육관 관장', name: G.leader, before: G.before, win: G.win, after: G.after },
    { id: `${gid}t`, pt: 'trainer', spr: G.tspr[0], role: 'trainer', title: '체육관 트레이너', name: TN[0], before: L[0], win: L[1], after: L[2] },
    { id: `${gid}u`, pt: 'trainer2', spr: G.tspr[1], role: 'trainer', title: '체육관 트레이너', name: TN[1], before: ['미로 한가운데까지 왔네. 여기서부터는 내가 상대야!'], win: ['길을 비켜 줄게. 잘 싸웠어!'], after: ['막다른 길도 있으니까 벽을 잘 보고 걸어.'] },
    { id: `${gid}v`, pt: 'trainer3', spr: G.tspr[2], role: 'trainer', title: '체육관 트레이너', name: TN[2], before: ['관장님께 가려면 나부터 넘어야 해!'], win: ['졌다… 관장님은 바로 저 안쪽이야.'], after: [`${G.leader} 관장님은 스쿨 시절부터 유명했대. 마음 단단히 먹어!`] },
    { id: `${gid}g`, pt: 'guide', spr: 1, role: 'say', lines: () => (wins.has(gid)
      ? [`관장 ${G.leader}님을 이겼구나! 정말 대단해.`]
      : [`여기는 ${G.type} 체육관! 관장 ${G.leader}님은 가장 안쪽에 계셔.`, `${G.type} 타입에 강한 포켓몬을 데려오면 한결 쉬울 거야.`, `관장님 포켓몬은 Lv.${G.lv}에 ${G.n}마리야. 네 포켓몬은 지금 레벨 그대로 싸우니까 준비 단단히 해!`]) },
  ];
}

// ── 0100 포켓몬 리그 (트레이너 스쿨 안): 체육관 8곳을 모두 이긴 사람에게 정문이 열림 → 사천왕 4명 (비행 · 땅 · 독 · 강철) → 챔피언 (이름은 표기하지 않음) ──
//   순서 · 승패 · 보상 = 서버 (league_state / league_start / league_claim). 사천왕에게 지면 처음부터, 챔피언 방까지 오면 져도 챔피언부터.
//   챔피언을 이기면 스쿨 정문 앞으로 돌아오고, 다시 들어가면 처음부터 재도전 (대사가 재도전용으로 바뀜).
const ELITE = [
  { id: 'e41', k: 0, spr: 25, title: '사천왕', name: '하늬', type: '비행',
    first: ['어서 와, 후배. 여덟 배지를 다 모았다며?', '나는 사천왕 하늬. 스쿨 옥상에서 바람만 읽다가 여기까지 온 사람이야.', '첫 관문은 하늘이야. 떨어지지 않게 꽉 잡아!'],
    again: ['또 왔구나, 챔피언을 넘은 후배!', '바람은 매번 다르게 불어. 오늘의 하늘도 넘을 수 있을까?'],
    win: ['…바람이 네 편을 들었네.', '좋아, 다음 방 문을 열어 줄게. 땅은 하늘보다 훨씬 단단하니까 조심해.'],
    done: ['다음 방 문은 열려 있어. 왼쪽 위 계단으로 올라가.', '여기서부터는 돌아보지 마. 바람은 앞으로만 부니까.'] },
  { id: 'e42', k: 1, spr: 26, title: '사천왕', name: '마루', type: '땅',
    first: ['허허, 하늬를 넘고 왔구먼.', '나는 사천왕 마루. 스쿨 운동장 흙을 제일 많이 밟은 사람이지.', '발밑이 흔들려도 버틸 수 있는지, 어디 한번 보자!'],
    again: ['다시 왔구먼! 흙은 밟을수록 단단해지는 법이야.', '지난번보다 더 세게 흔들어 주마!'],
    win: ['…단단하구먼. 내 땅이 먼저 갈라졌어.', '다음은 자운이야. 그 친구 방에서는 숨을 크게 쉬지 말게.'],
    done: ['왼쪽 위 계단이야. 자운의 방은 공기부터 다르니 마음 단단히 먹게.'] },
  { id: 'e43', k: 2, spr: 27, title: '사천왕', name: '자운', type: '독',
    first: ['후후… 여기까지 온 후배는 오랜만이네.', '나는 사천왕 자운. 과학실에서 밤새 약을 섞던 버릇이 아직 남았지.', '천천히, 아주 천천히 무너뜨려 줄게.'],
    again: ['후후, 또 왔네. 독에도 내성이 생기는 법이지.', '그래서 오늘은 배합을 조금 바꿔 봤어.'],
    win: ['…해독제를 들고 온 건 너였구나.', '마지막 사천왕은 은강이야. 그 사람 앞에서는 잔꾀가 안 통해.'],
    done: ['왼쪽 위 계단. 은강은 말수가 적으니, 인사는 배틀로 하면 돼.'] },
  { id: 'e44', k: 3, spr: 28, title: '사천왕', name: '은강', type: '강철',
    first: ['…왔나.', '사천왕 은강. 스쿨에서 배운 건 하나다. 꺾이지 않는 것.', '네 의지가 강철보다 단단한지, 직접 두드려 보겠다.'],
    again: ['…다시 왔나.', '강철은 두드릴수록 강해진다. 너도, 나도.'],
    win: ['…좋은 울림이었다.', '저 문 너머에 챔피언이 있다. 가라. 여기까지 온 기록은 져도 사라지지 않는다.'],
    done: ['챔피언은 저 문 너머다. …물러서지 마라.'] },
  { id: 'champ', k: 4, spr: 29, title: '챔피언', name: '', type: '챔피언',
    first: ['드디어 왔구나. 기다리고 있었어.', '나는 이 스쿨의 챔피언. 너처럼 사파리존에서 첫 포켓몬을 만났고, 저 정문으로 스쿨에 들어왔지.', '입학 시험도, 졸업 시험도 결국 하나야. 포켓몬과 얼마나 서로를 믿느냐.', '내 여섯 마리는 둘씩 짝을 지어 싸워. 네 전부를 보여 줘!'],
    again: ['다시 올 줄 알았어. 한 번 이긴 걸로 만족할 얼굴이 아니었거든.', '챔피언 자리는 지키는 쪽이 더 어려운 법이야.', '이번에는 내가 도전자의 마음으로 간다. 준비됐지?'],
    win: ['…졌다. 완벽하게.', '축하해. 오늘부터 네가 이 스쿨의 챔피언이야.', '네 이름은 명예의 전당에 새겨 둘게. 그리고… 언제든 다시 도전하러 와. 나도 더 강해져 있을 테니까.'],
    rewin: ['…또 졌네. 역시 너는 진짜야.', '명예의 전당에 승리를 하나 더 새겨 둘게. 다음에는 꼭 내가 이긴다!'],
    done: [] },
];
for (const e of ELITE) e.role = 'elite';
ELITE.forEach((e, i) => { NPCS[`lg${i + 1}In`] = [{ ...e, pt: 'boss' }]; });
NPCS.lg1In.push({ id: 'lgguide', at: [10, 14], spr: 1, role: 'say', lines: () => [
  '여기는 트레이너 스쿨 안, 포켓몬 리그야.', '사천왕 네 명을 차례로 이기면 챔피언의 방이 열려. 리그 승부에서는 도망칠 수 없어.',
  '사천왕에게 지면 첫 방부터 다시야. 하지만 챔피언의 방까지 가면, 져도 챔피언부터 다시 도전할 수 있어.', '사천왕도 챔피언도 회복약을 한 번씩 쓰니까 방심하지 마!'] });
let lg = null;                                                // 서버가 알려 준 리그 진행 { open, stage (이긴 사천왕 수 0~4), clears }
async function leagueState() { lg = await rpc('league_state', {}, { retries: 1 }); return lg; }
async function schoolGate(api) {
  let st; try { st = await leagueState(); } catch (e) { await api.talk([errorText(e.message)]); return true; }
  if (!st?.open) return false;
  sfx.select();
  if (st.stage >= 4) await api.talk(['정문이 조용히 열렸다.', '사천왕들이 길을 비켜 준다. 챔피언의 방이 기다리고 있다.']);
  else if (st.clears > 0) await api.talk(['정문이 열렸다. 안에서 익숙한 목소리가 들린다.', '"챔피언이 돌아왔다! 사천왕, 전원 제자리로!"', '(재도전은 첫 번째 사천왕부터 다시 시작한다.)']);
  else if (st.stage > 0) await api.talk(['정문이 열렸다.', `(사천왕 ${st.stage}명을 이긴 기록이 남아 있다. 다음 방부터 이어서 도전한다.)`]);
  else await api.talk(['Hankuk Academy of Foreign Studies라고 써있다.', '…여덟 개의 배지가 빛나자, 굳게 닫혀 있던 정문이 천천히 열렸다!', '안에서 목소리가 들린다. "신입생 선발은 끝났다. 이제는 졸업 시험… 포켓몬 리그다."', '(사천왕 네 명과 챔피언이 기다린다. 사천왕에게 지면 처음부터 다시 시작한다.)']);
  const i = await api.choose('트레이너 스쿨에 들어갈까?', [{ name: '들어간다' }, { name: '아직 준비가 덜 됐다' }]);
  if (i !== 0) return true;
  const room = `lg${Math.min(st.stage, 4) + 1}In`;
  await api.go([room, ...MAPS[room].pts.entry, 'up']);
  return true;
}
async function leagueDoor(mapId, api) {
  const n = MAPS[mapId].league;
  if (!S.online) return api.talk(['(인터넷이 연결되어야 문이 열린다.)']);
  let st; try { st = await leagueState(); } catch (e) { return api.talk([errorText(e.message)]); }
  if ((st?.stage || 0) < n) return api.talk(['문이 굳게 닫혀 있다.', '이 방의 사천왕을 이겨야 열릴 것 같다.']);
  sfx.select();
  const room = `lg${n + 1}In`;
  await api.go([room, ...MAPS[room].pts.entry, 'up']);
}
async function league(d, api, n) {
  if (!S.online) return api.talk(['리그 승부는 인터넷이 필요해요. 와이파이나 데이터를 켜 주세요.']);
  let st; try { st = await leagueState(); } catch (e) { return api.talk([errorText(e.message)]); }
  if (!st?.open) return api.talk(['(체육관 배지 8개가 있어야 도전할 수 있다.)']);
  if (st.stage > d.k) return api.talk(d.done);
  if (st.stage < d.k) {                                                // 앞 사천왕에게 져서 처음부터가 된 채로 남아 있던 경우
    await api.talk(['"순서가 틀렸어. 첫 번째 방부터 다시 올라와."', '(사천왕 도전이 처음부터 다시 시작되었다.)']);
    return api.go(['lg1In', ...MAPS.lg1In.pts.entry, 'up']);
  }
  bgmPreload('battle');
  if (n) await api.bang(n);
  await api.talk(st.clears > 0 ? d.again : d.first);
  const { openBattle, myTeam, ensureTeam } = await import('./battle.js');
  await ensureTeam();
  const team = myTeam();
  if (!team.length) return api.talk([TEAM_NEED]);
  const music = bgmPush('battle');
  let b; const out = {};
  try {
    try { b = await rpc('league_start', { p_npc: d.id, p_mons: team }, { retries: 0 }); }
    catch (e) { sfx.error(); music.pop(); return api.talk([errorText(e.message)]); }
    await openBattle(b, { foeName: fullName(d), bg: `lg${d.k + 1}`, out, noRun: true });
  } finally { music.pop(); }
  let r = null;
  try { r = await rpc('league_claim', { p_npc: d.id }, { retries: 2 }); } catch (e) { if (!out.wiped) return api.talk([errorText(e.message)]); }
  if (!r?.won) {
    lg = null;
    if (!out.wiped) return api.talk(['승부가 끝까지 가지 못했다. 준비되면 다시 말을 걸자.']);   // 화면만 닫힌 경우: 쓰러진 것이 아니므로 센터로 보내지 않음
    return api.whiteout(d.id === 'champ'
      ? ['눈앞이 캄캄해졌다...', '(챔피언의 방까지 온 기록은 남아 있다. 정문으로 들어가면 바로 챔피언에게 다시 도전할 수 있다.)']
      : ['눈앞이 캄캄해졌다...', '(사천왕 도전은 첫 번째 방부터 다시 시작된다.)']);
  }
  wins.add(d.id); lg = { ...st, stage: r.stage, clears: r.clears };
  const lines = [...(d.id === 'champ' && !r.first ? d.rewin : d.win)];
  if (r.first && r.item_name) { sfx.select(); lines.push(`${fullName(d)}에게서 ${r.item_name} ${r.qty}개를 받았다!`); }
  if (r.first && r.coin > 0) lines.push(`합스 코인 ${r.coin}개를 받았다! (가진 코인 ${r.coins}개)`);
  if (d.id !== 'champ') { lines.push('왼쪽 위의 문이 열리는 소리가 났다!'); return api.talk(lines); }
  if (r.first) lines.push("'챔피언' 칭호를 얻었다! 명예의 전당에 이름이 올라갔다!");
  await api.talk(lines);
  await api.go(['citySchool', 19, 46, 'down']);
  await api.talk(['…정신을 차려 보니 스쿨 정문 앞이다.', `챔피언을 ${r.clears}번 이겼다. 정문으로 다시 들어가면 언제든 재도전할 수 있다.`]);
}
// ── 0109 건물 안: 주인공 집 (엄마 · 동생) · 포켓몬센터 (간호사 · 손님 4명). 서 있는 칸 · 그림 자리 = tools/build_rooms.py ──
const ROOM_TALK = {
  mom: { role: 'say', lines: () => (bump('t:momx') % 2
    ? ['밥은 잘 챙겨 먹고 다니니? 급식 남기지 말고!', '…용돈? 그건 체육관에서 이겨서 벌어 오렴. 호호.']
    : ['어머, 왔니? 기숙사 생활은 할 만하니?', '포켓몬도 너처럼 쉬어야 기운이 나는 법이야.', '바로 옆이 포켓몬센터니까, 지치면 간호사 선생님께 들러 보렴.']) },
  sister: { role: 'say', lines: () => (bump('t:sisx') % 2
    ? ['2층 네 방 게임기, 아까 몰래 좀 했어. …비밀이야!']
    : ['어, 왔다! 나도 얼른 커서 합스 시티 체육관에 도전할 거야!', '체육관 여덟 곳을 다 이기면 트레이너 스쿨 문이 열린대. 진짜야?']) },
  nurse: { role: 'nurse' },
  cgramps: { role: 'say', lines: ['허허, 젊을 때는 나도 사파리존을 누볐지.', '간호사 선생님께 말을 걸면 여행에 쓸 약을 챙겨 준다네.', '한 번 받으면 5분쯤 지나야 또 준다는구먼.'] },
  cbald: { role: 'say', lines: ['(벽에 걸린 지도를 뚫어지게 보고 있다.)', '…사파리존 너머에 바다, 사막, 설원, 용암 지대까지 있다니. 갈 곳이 참 많구먼.'] },
  cgreen: { role: 'say', lines: ['왼쪽 에스컬레이터 말이야, 위층에 새 코너가 생긴대.', '근데 공사가 언제 끝날지는 아무도 몰라. 축제 끝나고 나서려나?'] },
  cgirl: { role: 'say', lines: ['내 포켓몬이 지쳐서 잠깐 쉬는 중이야.', '여기 방석 폭신해서 좋아. 조금만 더 앉아 있다 갈래.'] },
};
for (const [mid, src] of [['home1In', 'home1In'], ['center1In', 'centerIn'], ['center2In', 'centerIn']]) {
  NPCS[mid] = ROOMS[src].npcs.map((r) => ({ id: r.id, at: r.tile, spr: 0, pic: r, ...ROOM_TALK[r.id] }));
}

for (const [id, list] of Object.entries(NPCS)) {
  const m = MAPS[id]; if (!m) continue;
  const at = (d) => d.at || m.pts?.[d.pt];
  for (const d of list) d.map = id;                                    // 0072: 어느 지도에 서 있는지 (배틀 배경 고르기)
  m.npcs = [...(m.npcs || []).filter((n) => !n.city), ...list.filter(at).map((d) => ({ id: d.id, x: at(d)[0], y: at(d)[1], dir: 'down', city: d, spr: d.spr }))];
}

// ── 표지판 · 문 ──
const gymSign = (gid) => { const G = GYMS[gid]; return [`합스 시티 ${G.type} 체육관`, `관장 ${G.leader} — "${{ 물: '파도를 타는 수영부 선배', 격투: '기합 넘치는 도장 사범', 고스트: '괴담을 모으는 밤의 길잡이', 불꽃: '축제의 무대를 달구던 사람', 풀: '뒷산을 걷는 느긋한 정원사', 전기: '밤샘 회로의 발명가', 페어리: '다섯 언어로 속삭이는 별빛 정원사', 드래곤: '스쿨의 첫 졸업생' }[G.type]}"`]; };
const SIGNS = {
  town: ['합스 시티 · 항구 마을', '↑ 사파리존   ← 시장   → 급식실 · 부두   ↓ 시가지 · 트레이너 스쿨'],
  market: ['항구 시장 — 왓슨과 덱피 부스 미니어처가 있는 곳', '파란 천막의 상인들에게 말을 걸면 합스 코인으로 물건을 살 수 있습니다.'],
  hall: ['합스 시티 회관 — 공연 · 전시 안내는 문 앞 게시판에'],
  cafeteria: ['급식실 — 식사 시간에는 한 줄로 서 주세요.', '금요일 저녁에는 가끔 특식이 나옵니다.'],
  morse: ['오래된 건물이다. 벽에 작은 글씨가 있다.', '"창문을 보시오. 짧은 빛과 긴 빛이 말을 건다."', '(시청 앞 액자에 빛을 읽는 방법이 적혀 있다고 한다.)'],
  park: ['시민 공원 — 꽃을 꺾지 마세요.   ↓ 체육관 거리 · 트레이너 스쿨'],
  school: ['트레이너 스쿨 정문', '"이 문을 나서는 모든 트레이너에게 좋은 여행이 있기를."'],
  ja: ['「ようこそ、ハフスシティへ！ ゆっくりしていってね。」', '(일본어) 합스 시티에 어서 오세요! 천천히 쉬다 가세요.'],
  zh: ['「市场往南走。新鲜的树果，便宜卖！」', '(중국어) 시장은 남쪽으로. 신선한 나무열매, 싸게 팝니다!'],
  de: ['„Achtung! Hafenlager – Zutritt nur für Mitarbeiter."', '(독일어) 주의! 항구 창고 — 관계자 외 출입 금지.'],
  es: ['«El faro guía a los barcos que vuelven a casa.»', '(스페인어) 등대는 집으로 돌아오는 배들을 이끈다.'],
  fr: ['« Hôtel de ville — Bienvenue aux dresseurs du monde entier. »', '(프랑스어) 시청 — 전 세계의 트레이너를 환영합니다.'],
};
const LETTER = ['표지판 옆에 편지가 붙어 있다. 「후배들에게」라고 쓰여 있다.',
  '『처음 이 문을 들어서던 날, 나는 풀숲의 작은 포켓몬 한 마리도 무서워하던 신입생이었어.』',
  '『밤 11시 30분 롤콜에 맞춰 뛰던 복도, 금요일 저녁 조용한 급식실의 피자 냄새… 지나고 보니 그런 것들이 제일 오래 남더라.』',
  '『지치면 쉬어도 괜찮아. 다만 곁에 있는 친구와 포켓몬은 꼭 챙기렴.』',
  '『— 먼저 졸업한 선배가.』'];
const DOORS = {
  school: ['Hankuk Academy of Foreign Studies라고 써있다. 지금은 안에서 신입생을 뽑고 있는 듯하다... 들어가지 말자.'],
  center: ['포켓몬 센터다. 문에 쪽지가 붙어 있다.', '"점검 중입니다. 회복은 가방의 회복약을 써 주세요."'],
  mart: ['프렌들리숍이다. "재고 정리 중 — 물건은 아래 항구 시장에서 팝니다"라고 쓰여 있다.'],
  hall: ['합스 시티 회관이다. 문에 "오늘 공연 없음"이라고 붙어 있다.', '안에서 누군가 악기 연습을 하는 소리가 들린다.'],
  lighthouse: ['돌로 만든 작은 등대다. 밤이 되면 창에 불이 켜진다.', '"돌아오는 배들이 길을 잃지 않기를." 이라고 새겨져 있다.'],
  cafeteria: ['급식실 문이다. 줄을 서서 차례를 기다리자.'],
  warehouse: ['항구 창고다. 굳게 잠겨 있다.'],
  cityhall: ['합스 시티 시청이다. 오늘은 쉬는 날인 것 같다.', '문 옆에 액자가 걸려 있다. 「빛으로 말하는 법 — 모스 부호표」',
    '짧은 빛은 점(·), 긴 빛은 선(―). 글자 하나가 끝나면 잠깐 쉰다.',
    'A ·―    B ―···    C ―·―·    D ―··    E ·',
    'F ··―·    G ――·    H ····    I ··    J ·―――',
    'K ―·―    L ·―··    M ――    N ―·    O ―――',
    'P ·――·    Q ――·―    R ·―·    S ···    T ―',
    'U ··―    V ···―    W ·――    X ―··―    Y ―·――    Z ――··',
    '액자 아래에 작은 글씨: "깜빡이는 창문을 만나면 이 표를 떠올리시오."'],
  morse: ['문이 잠겨 있다. 아무도 살지 않는 것 같은데… 밤에는 창문에 불이 켜진다고 한다.'],
  apart: ['문이 잠겨 있다. 안에서 텔레비전 소리가 들린다.'],
  house: ['문이 잠겨 있다. 맛있는 냄새가 솔솔 난다.'],
};
const GYM_OF = Object.fromEntries(Object.keys(GYMS).map((g) => [g, [`${g}In`, ...MAPS[`${g}In`].pts.entry, 'up']]));

let knocks = 0;                                              // 학교 문을 연달아 두드린 횟수
export async function cityDoor(mapId, key, api) {
  const name = MAPS[mapId].doors?.[key]; if (!name) return;
  if (GYM_OF[name]) { sfx.select(); await api.go(GYM_OF[name]); return; }
  if (ROOM_OF[name]) { const r = MAPS[ROOM_OF[name]]; await api.go([ROOM_OF[name], ...r.start]); return; }   // 0109 주인공 집 · 포켓몬센터
  if (name === 'escalator') return api.talk(['공사중이다... 올라가지 말자.']);
  if (name === 'nurse') return nurse(api);
  if (name === 'lgnext') return leagueDoor(mapId, api);
  const kind = name.replace(/\d+$/, '');
  knocks = kind === 'school' ? knocks + 1 : 0;
  if (kind === 'school') {
    if (S.online && Object.keys(GYMS).every((g) => wins.has(g)) && await schoolGate(api)) return;   // 0100: 배지 8개 → 포켓몬 리그
    const all8 = Object.keys(GYMS).every((g) => wins.has(g));
    return api.talk([...DOORS.school, ...(all8 ? ['…문틈으로 누군가 박수를 치는 소리가 들린다.'] : knocks % 3 === 0 ? ["…안에서 '면접 중입니다' 하는 소리가 들린다."] : [])]);
  }
  if (kind === 'lighthouse') return api.talk([DOORS.lighthouse[0], isNight() ? '창의 불빛이 H… A… 처럼 깜빡이는 것 같다.' : '지금은 불이 꺼져 있다.', DOORS.lighthouse[1]]);
  await api.talk(DOORS[kind] || DOORS.house);
}
export async function citySign(mapId, key, api) {
  const name = MAPS[mapId].citySigns?.[key]; if (!name) return;
  if (name === 'letter') {
    await api.talk(LETTER);
    const r = await gift('letter');
    if (r?.first && r.item_name) { sfx.select(); await api.talk([`편지 봉투 안에 ${josa(r.item_name, '이', '가')} 들어 있었다!`, `${josa(r.item_name, '을', '를')} 받았다!`]); }
    return;
  }
  if (SIGN5.includes(name)) { (egg.signs ||= {})[name] = 1; eggSave(); }       // 외국어 표지판 5개를 다 읽으면 정문 수위 아저씨가 알아봄
  await api.talk(GYMS[name] ? gymSign(name) : SIGNS[name] || ROOM_SIGNS[name] || ['아무것도 쓰여 있지 않다.']);
}
// 0109 건물 안에서 A 로 살펴보는 것
const ROOM_SIGNS = {
  fridge: ['냉장고다. 엄마가 만든 반찬이 가득하다.', '맨 위 칸에 「기숙사 갈 때 챙겨 가기」라는 쪽지가 붙어 있다.'],
  sink: ['설거지가 깨끗하게 끝나 있다.'], stove: ['가스레인지다. 냄비에서 된장찌개 냄새가 난다.'],
  cupboard: ['그릇장이다. 가족 수대로 컵이 놓여 있다.'], shelf: ['하얀 장이다. 위에 가족사진이 놓여 있다.'],
  tv1: ['텔레비전에서 포켓몬 리그 소식이 나온다.', '"트레이너 스쿨의 챔피언에게 도전할 사람은 누구일까요?"'],
  table: ['식탁이다. 엄마가 차려 둔 간식이 있다.'],
  clock: ['벽시계다. …롤콜 시간을 확인하자.'], tv2: ['텔레비전이다. 지금은 꺼져 있다.'],
  console: ['게임기다. 누가 켜 놓고 간 것 같다…'], picture: ['액자다. 처음 잡은 포켓몬과 찍은 사진이 들어 있다.'],
  pc: ['PC다. 바탕화면에 「탐구보고서_최종_진짜최종」 파일이 있다…', '…보지 않은 걸로 하자.'], chair: ['책상 의자다. 바퀴가 하나 덜컹거린다.'],
  bed: ['푹신한 침대다. 이불에서 햇볕 냄새가 난다.', '…지금은 잘 시간이 아니다.'],
  plant: ['커다란 화분이다. 잎이 반짝반짝 윤이 난다.'], books: ['책장이다. 「포켓몬 돌보기 첫걸음」, 「타입 상성 완전 정복」…'],
  pcbox: ['포켓몬 보관 PC다. 「점검 중」이라는 글자가 떠 있다.'], map: ['합스 지방 지도다.', '사파리존 · 해변 · 사막 · 설원 · 용암 지대 · 합스 시티가 그려져 있다.'],
  cushion: ['폭신한 방석이다.'], glass: ['유리 탁자다. 손님용 잡지가 놓여 있다.'], counter: ['회복 카운터다. 가운데의 간호사에게 말을 걸어 보자.'],
};
// 0109 간호사: 5분에 한 번 상처약 50% · 고급상처약 30% · 기력의조각 20% (뽑기 · 시간 판정 = 서버 city_nurse)
async function nurse(api) {
  const hi = ['포켓몬센터에 어서 오세요!', '회복 기계는 지금 점검 중이라, 대신 여행에 쓸 약을 챙겨 드리고 있어요.'];
  if (!S.online) return api.talk([...hi, '(인터넷이 연결되면 다시 말을 걸어 보자.)']);
  let r = null;
  try { r = await rpc('city_nurse', {}, { retries: 0 }); } catch (e) { return api.talk([...hi, errorText(e.message)]); }
  if (r?.ok) { sfx.select(); return api.talk([...hi, `${josa(r.item_name || '약', '을', '를')} 받았다!`, '또 들러 주세요. 5분이 지나면 다시 챙겨 드릴게요!']); }
  const w = Math.max(1, Number(r?.wait_s) || 0), mm = Math.floor(w / 60), ss = w % 60;   // 기다리는 중이면 인사는 짧게
  return api.talk(['아까 챙겨 드렸죠? 약은 5분에 한 번 드려요.', `${mm ? `${mm}분 ` : ''}${ss}초 뒤에 다시 와 주세요!`]);
}
async function gift(id) {
  if (!S.online) return null;
  try { const r = await rpc('city_gift', { p_npc: id }, { retries: 0 }); wins.add(id); return r; } catch { return null; }
}

// ── 말 걸기 ──
export async function cityTalk(n, api) {
  const d = n.city;
  knocks = 0;
  if (d.role === 'say') {
    if (bump(`t:${d.id}`) === 20) return api.talk(['…할 말 다 했어.']);
    await api.talk(typeof d.lines === 'function' ? d.lines() : d.lines);
    if (d.id === 'lunch0') { await api.talk(['"야, 줄 서!"', '맨 뒤로 보내졌다…']); await api.go(['cityHarbor', 36, 27, 'left']); }   // 급식 줄 맨 앞 사람 = 새치기 금지
    return;
  }
  if (d.role === 'gift') {
    if (wins.has(d.id)) return api.talk(d.again);
    await api.talk(d.lines);
    const r = await gift(d.id);
    if (r?.first && r.item_name) { sfx.select(); return api.talk([`${r.item_name} ${r.qty}개를 받았다!`]); }
    return api.talk(r ? d.again : ['(인터넷이 연결되면 다시 말을 걸어 보자.)']);
  }
  if (d.role === 'rollcall') return rollcall(api);
  if (d.role === 'shop') return shop(d, api);
  if (d.role === 'lore') return lore(api);
  if (d.role === 'nurse') return nurse(api);
  if (d.role === 'elite') return league(d, api, n);
  return battle(d, api, n);
}

// 직책 + 이름 ("체육관 관장 해나") · 배틀 배경 (체육관 = 타입별 그림, 야외 = 흙 운동장)
const fullName = (d) => `${d.title || '포켓몬 트레이너'} ${d.name || ''}`.trim();
const FIELD_OF = { 물: 'water', 격투: 'fighting', 고스트: 'ghost', 불꽃: 'fire', 풀: 'grass', 전기: 'electric', 페어리: 'fairy', 드래곤: 'dragon' };
// 0072 야외 트레이너: 서 있는 곳의 배경 (초원은 실제 밤 시간에 밤의 초원)
const FIELD_AT = { beach: 'beach', beach2: 'beach', cityHarbor: 'beach', desert: 'desert', snow: 'snow', lava: 'lava', maze1: 'cave', dragon: 'den' };
const fieldOf = (d) => { const g = GYMS[d.id.slice(0, 4)]; if (g) return FIELD_OF[g.type];
  const { h } = kstNow(); return FIELD_AT[d.map] || (h >= 19.4 || h < 6.2 ? 'night' : 'meadow'); };
async function battle(d, api, n) {
  if (!cs && S.online) await refreshCity();                           // 도시에 들르기 전 (사파리존 트레이너) 에도 이긴 기록을 알고 있게
  bgmPreload('battle');                                                // 대화하는 동안 배틀 곡을 미리 풀어 둠 (화면이 바뀌자마자 나오게)
  if (wins.has(d.id)) {
    const extra = d.role === 'leader' ? ['…후배한테 졌다고 소문내지는 마.'] : [];
    if (d.id === 'yadon') { egg.yadon = (egg.yadon || 0) + 1; eggSave(); if (egg.yadon % 10 === 0) extra.push('…사실 야도란은 무서워.'); }
    await api.talk([...d.after, ...extra]);
    const i = await api.choose('한 번 더 배틀할까?', [{ name: '다시 배틀' }, { name: '그만두기' }]);
    if (i !== 0) return;
  } else {
    if (n) await api.bang(n);                                          // 0071: 머리 위 '!' → 대화 → 배틀
    await api.talk(d.before);
  }
  if (!S.online) return api.talk(['배틀은 인터넷이 필요해요. 와이파이나 데이터를 켜 주세요.']);
  const { openBattle, myTeam, ensureTeam } = await import('./battle.js');
  await ensureTeam();                                          // 0080: 저장한 배틀 팀을 먼저 불러옴 (안 그러면 자동 팀)
  const team = myTeam();
  if (!team.length) return api.talk([TEAM_NEED]);
  if (d.id === 'yadon' && team.every((id) => monSp(monById(id))?.name === '야돈')) await api.talk(['어머, 네 포켓몬도 전부 야돈이잖아…!', '…너, 내 사람이구나.']);
  if (d.id === 'ditto' && team.every((id) => monSp(monById(id))?.name === '메타몽')) await api.talk(['어…? 네 포켓몬도 전부 메타몽이야…?', '…누가 누구로 변신해야 하는 거지?']);
  const music = bgmPush('battle');                                     // 0071: 대화가 끝나는 순간 (서버 답을 기다리지 않고) 배틀 음악부터
  let b; const out = {};
  try {
    try { b = await rpc('city_battle_start', { p_npc: d.id, p_mons: team }, { retries: 0 }); }
    catch (e) { sfx.error(); music.pop(); return api.talk([errorText(e.message)]); }
    await openBattle(b, { foeName: fullName(d), bg: fieldOf(d), out, noRun: !!GYMS[d.id.slice(0, 4)] });   // 체육관 승부는 도망 불가   // 배틀 화면 — 닫으면 돌아옴
  } finally { music.pop(); }
  if (out.wiped) {                                                     // 남은 포켓몬이 없음 → 눈앞이 캄캄 → 포켓몬센터 앞
    return api.whiteout(['눈앞이 캄캄해졌다...']);                     // 진 판은 받을 보상이 없음 (서버는 다음 배틀을 시작할 때 정리)
  }
  let r = null;
  try { r = await rpc('city_battle_claim', { p_npc: d.id }, { retries: 1 }); } catch (e) { return api.talk([errorText(e.message)]); }
  if (!r?.won) return api.talk([d.role === 'leader' ? '아직은 이르구나. 포켓몬을 더 단련해서 다시 오렴!' : '좋은 승부였어! 준비되면 또 도전해 줘.']);
  wins.add(d.id);
  const lines = [...d.win];
  if (d.role === 'leader') { const i = Object.keys(GYMS).indexOf(d.id); lines.push(`${fullName(d)}에게 이긴 증표로 ${josa(BADGE_NAMES[i], '을', '를')} 받았다!`); api.badges(); }
  if (r.first && r.item_name) {
    sfx.select();
    lines.push(d.role === 'leader'
      ? `${fullName(d)}에게서 ${r.item_name}${r.move ? ` 「${r.move}」` : ''}${josa(r.move || r.item_name, '을', '를').slice(-1)} 받았다!`
      : `${r.item_name} ${r.qty}개를 받았다!`);
  }
  if (r.first && r.coin > 0) lines.push(`합스 코인 ${r.coin}개를 받았다! (가진 코인 ${r.coins}개 — 항구 시장에서 쓸 수 있다)`);
  await api.talk(lines);
}

// 시장 상인: 합스 코인 (도시 승부에서 처음 이길 때 · 롤콜 출석으로 얻음) 으로 물건을 삼. 값 · 코인 셈 = 서버 (0070)
async function shop(d, api) {
  await api.talk(d.lines);
  if (!S.online) return api.talk(['(인터넷이 연결되면 물건을 살 수 있다.)']);
  let st = null;
  try { st = await rpc('city_shop', { p_npc: d.id }, { retries: 1 }); } catch (e) { return api.talk([errorText(e.message)]); }
  if (!st?.items?.length) return api.talk(['오늘은 물건이 다 떨어졌네. 다음에 또 와 줘!']);
  for (;;) {
    const items = [...st.items.map((it) => ({ name: it.name, sub: it.desc || '', mark: `${it.price}코인` })), { name: '그만두기' }];
    const i = await api.choose('무엇을 살까?', items, `가진 합스 코인  ${st.coins}개`);
    if (i == null || i < 0 || i >= st.items.length) return api.talk(['또 와 줘!']);
    const it = st.items[i];
    if (st.coins < it.price) { sfx.error(); await api.talk([`코인이 모자라네. ${it.name}${josa(it.name, '은', '는').slice(-1)} ${it.price}코인이야.`, '트레이너나 관장과의 승부에서 처음 이기면 합스 코인을 받을 수 있어.']); continue; }
    try {
      const r = await rpc('city_buy', { p_npc: d.id, p_item: it.key, p_qty: 1 }, { retries: 0 });
      st.coins = r.coins; sfx.select();
      await api.talk([`${josa(r.item_name, '을', '를')} 샀다! (남은 코인 ${r.coins}개)`]);
    } catch (e) {
      sfx.error();
      if (e.message === 'NO_COINS') { await api.talk(['코인이 모자라네. 승부에서 이기고 다시 와 줘!']); try { st = await rpc('city_shop', { p_npc: d.id }, { retries: 0 }); } catch { return; } }
      else return api.talk([errorText(e.message)]);
    }
  }
}

// 롤콜: 사감 선생님 (도시 → 사파리존 입구). 밤 11:30~11:50 에만 출석 — 시각 판정은 서버
async function rollcall(api) {
  if (!S.online) return api.talk(['나는 사감이란다. (인터넷이 연결되면 다시 말을 걸어 보자.)']);
  let r = null;
  try { r = await rpc('city_rollcall', {}, { retries: 0 }); } catch (e) { return api.talk([errorText(e.message)]); }
  const k = r?.streak || 0;
  const streak = k >= 3 ? [`${k}일 연속 출석이구나! 사감 생활 중에 이런 학생은 드물단다.`] : k === 2 ? ['이틀 연속으로 제시간에 왔구나. 내일도 기대하마.'] : [];
  if (r?.ok) { sfx.select(); return api.talk(['롤콜 시간이다! …응, 왔구나. 출석 확인!', ...streak, '늦지 않고 와서 기특하구나. 이건 상이란다.', `${r.item_name} ${r.qty}개를 받았다!`, '자, 이제 방에 들어가서 푹 자렴.']); }
  if (r?.why === 'done') return api.talk(['오늘 롤콜은 이미 했단다. 어서 들어가서 자렴!', ...streak]);
  if (bump('rollcallNag') % 5 === 0) return api.talk(['…자꾸 말 걸면 약속의 글이다.']);
  return api.talk(['나는 사감이란다. 밤이 되면 여기서 롤콜을 하지.', `롤콜은 밤 11시 30분부터 11시 50분까지란다. 지금은 ${r?.kst || '아직 이른 시간'}이구나.`, '시간 맞춰 오면 작은 상을 주마. 늦으면 안 된다!']);
}

// 도시괴담 수집가 (적어 준 대사 그대로)
async function lore(api) {
  await api.talk(['안녕! 난 이 도시에서 괴담을 수집하며 행복하게 살고있는 사람이란다!', '혹시 이 도시의 괴담... 너희도 들어보았니? 나에게 몇 개 알려주지 않을래?']);
  const i = await api.choose('어떤 괴담을 알려 줄까?', [{ name: '깜빡이는 밤의 창문' }, { name: '항구의 그림자' }, { name: '딱히 없음' }]);
  if (i === 1) {
    let r = null;
    if (S.online && wins.has('eggshadow')) { try { r = await rpc('city_lore_shadow', {}, { retries: 0 }); } catch { /* 아래 평소 대사 */ } }
    if (r?.ok) { sfx.select(); return api.talk(['항구의 그림자? 음... 그건 아마 밤에 출항하는 선박이지 않았을까?', '…뭐? 밤에 등대 광장에서 그 그림자를 직접 봤다고?!', '소문이 아니라 진짜였구나! 이건 대단한 수집이야!', '축하합니다! 왓슨과 덱피 부스로 와서 두 번째 선물을 받으세요!']); }
    return api.talk(['항구의 그림자? 음... 그건 아마 밤에 출항하는 선박이지 않았을까?', '직접 본 사람이 있다면 꼭 만나 보고 싶은데 말이야.']);
  }
  if (i !== 0) return api.talk(['그렇구나. 재미있는 이야기를 들으면 꼭 알려 주렴!']);
  await api.talk(['밤에 창문이 깜빡인다고?? 흥미로운데, 귀신이 뭔가 메세지라도 보내는 걸까? 더 알려줘!']);
  const text = await api.ask('창문이 보낸 메세지는?', { max: 30 });
  if (text == null || !text.trim()) return api.talk(['흠, 뭔가 느낌이 부족한데... 더 알아내면 나에게 알려줘!']);
  if (!S.online) return api.talk(['(인터넷이 연결되면 다시 알려 주자.)']);
  let r = null;
  try { r = await rpc('city_lore_tell', { p_text: text.trim() }, { retries: 0 }); }
  catch (e) { return api.talk([e.message === 'TOO_MANY' ? '오늘은 이야기를 너무 많이 들었구나. 내일 다시 알려 주렴!' : e.message === 'BAD_TEXT' ? '음? 조금만 짧게 말해 주겠니?' : errorText(e.message)]); }
  if (r?.ok) { sfx.select(); if (cs) cs.lore_ok = true; return api.talk(['축하합니다! 왓슨과 덱피 부스로 와서 선물을 받으세요!']); }
  return api.talk(['흠, 뭔가 느낌이 부족한데... 더 알아내면 나에게 알려줘!']);
}

// ── 0074 숨은 곳: A 로 살펴보기 (숨은 물건 4곳 · 분수 동전 · 낙서 · 야돈 연못) ──
const HIDDEN = {                                              // 숨은 물건: 계정당 한 번 (서버 city_gift) · 안 받았으면 가끔 반짝임
  cityHarbor: [{ id: 'hid1', x: 33, y: 51, where: '등대 뒤 풀숲' }, { id: 'hid4', x: 38, y: 57, where: '바위 틈' }],
  cityDown: [{ id: 'hid2', x: 21, y: 26, where: '덤불 속' }],
  citySchool: [{ id: 'hid3', x: 6, y: 52, where: '울타리 끝' }],
  // 0076 사파리존 39곳 (걸어서 밟을 수 있는 막다른 칸). 동굴은 깊을수록 좋은 물건 · 더 많은 개수 — 무엇을 주는지는 서버 (city_npcs sh01~sh39) 만 앎
  safari: [{ id: 'sh01', x: 44, y: 47 }, { id: 'sh02', x: 60, y: 22 }, { id: 'sh03', x: 20, y: 10 }],
  beach: [{ id: 'sh04', x: 61, y: 8 }],
  beach2: [{ id: 'sh05', x: 55, y: 6 }],
  flowerIsle: [{ id: 'sh06', x: 24, y: 8 }],
  desert: [{ id: 'sh07', x: 6, y: 19 }],
  snow: [{ id: 'sh08', x: 41, y: 25 }],
  lava: [{ id: 'sh09', x: 20, y: 29 }],
  shoal1: [{ id: 'sh10', x: 17, y: 5 }],
  maze1: [{ id: 'sh11', x: 19, y: 4 }],
  deep1: [{ id: 'sh12', x: 6, y: 8 }],
  dragon: [{ id: 'sh13', x: 32, y: 17 }],
  plant1: [{ id: 'sh14', x: 13, y: 6 }],
  shoal2: [{ id: 'sh15', x: 4, y: 17 }, { id: 'sh16', x: 23, y: 14 }],
  maze2: [{ id: 'sh17', x: 31, y: 7 }, { id: 'sh18', x: 16, y: 1 }],
  deep2: [{ id: 'sh19', x: 27, y: 17 }, { id: 'sh20', x: 22, y: 4 }],
  dragon2: [{ id: 'sh21', x: 6, y: 4 }, { id: 'sh22', x: 10, y: 10 }],
  plant2: [{ id: 'sh23', x: 20, y: 5 }, { id: 'sh24', x: 5, y: 8 }],
  shoal3: [{ id: 'sh25', x: 31, y: 23 }, { id: 'sh26', x: 4, y: 13 }],
  maze3: [{ id: 'sh27', x: 20, y: 19 }, { id: 'sh28', x: 19, y: 11 }],
  deep3: [{ id: 'sh29', x: 29, y: 23 }, { id: 'sh30', x: 31, y: 1 }],
  plant3: [{ id: 'sh31', x: 8, y: 19 }],
  dragonDeep: [{ id: 'sh32', x: 12, y: 3 }, { id: 'sh33', x: 3, y: 6 }],
  shoal4: [{ id: 'sh34', x: 16, y: 13 }, { id: 'sh35', x: 26, y: 1 }, { id: 'sh36', x: 20, y: 20 }],
  maze4: [{ id: 'sh37', x: 22, y: 14 }, { id: 'sh38', x: 17, y: 20 }, { id: 'sh39', x: 35, y: 4 }],
};
const WISHES = ['동전을 던졌다. 소원: 내신 1등급.', '동전을 던졌다. 소원: 오늘 급식에 치킨.', '동전을 던졌다. 소원: 롤콜 지각하지 않기.', '동전을 던졌다. 소원: 전설의 포켓몬을 만나게 해 주세요.', '동전을 던졌다. …퐁당. 물결만 조용히 퍼진다.'];
export function cityPoke(mapId, x, y, tile) {
  const hid = HIDDEN[mapId]?.find((p) => p.x === x && p.y === y);
  if (hid && !hid.where && wins.has(hid.id)) return null;      // 사파리존: 이미 주운 칸은 그냥 바닥
  if (hid) return async (api) => {
    if (wins.has(hid.id)) return api.talk(['이제 아무것도 없다.']);
    const r = await gift(hid.id);
    if (r?.first && r.item_name) {
      sfx.select();
      const what = r.qty > 1 ? `${r.item_name} ${r.qty}개를` : josa(r.item_name, '을', '를');
      return api.talk([hid.where ? `${hid.where}에서 무언가 반짝인다…` : '발밑에서 무언가 반짝인다…', `${what} 찾았다!`]);
    }
    return api.talk([r ? '이제 아무것도 없다.' : '(인터넷이 연결되면 다시 살펴보자.)']);
  };
  if (mapId === 'cityDown') {
    const f = MAPS.cityDown.pts?.fountain;                    // 분수 = 그 자리 위쪽 3×3 칸
    if (f && x >= f[0] && x <= f[0] + 2 && y >= f[1] - 2 && y <= f[1]) return (api) => api.talk([pick(WISHES)]);
    if (x === 3 && y === 28) return (api) => api.talk(['벽 구석에 작은 낙서가 있다.', '「왓덱이 한 땀 한 땀 찍음」']);
  }
  if (mapId === 'safari' && tile === '~' && x >= 52 && x <= 60 && y >= 29 && y <= 34) return (api) => api.talk(['연못에 낚싯줄을 드리워 보았다…', '…아무 일도 일어나지 않았다. 야돈이 하품을 했다.']);
  return null;
}
// 걸음마다: 밤에 등대 광장 북쪽 끝 (바다 앞) 에 서면 배 그림자가 지나감 → 본 기록은 서버가 밤일 때만 남김
let ship = 0;                                                 // 그림자가 지나가기 시작한 시각 (performance.now)
const SHIP_MS = 9000;
export function cityStep(mapId, x, y) {
  if (mapId !== 'cityHarbor' || y < 49 || y > 50 || x < 28 || x > 37 || !isNight()) return;
  if (ship && performance.now() - ship < SHIP_MS + 20000) return;         // 한 번 지나가면 잠깐 쉼
  ship = performance.now();
  if (S.online && !wins.has('eggshadow')) rpc('city_egg', { p_key: 'shadow' }, { retries: 0 }).then((r) => { if (r?.ok) wins.add('eggshadow'); }, () => {});
}
// 배 그림자 (어두운 실루엣: 선체 · 돛대 · 돛) — 바다 47~48줄을 동쪽에서 서쪽으로
function drawShip(g, camX, camY, now) {
  if (!ship) return;
  const k = (now - ship) / SHIP_MS;
  if (k < 0 || k > 1) return;
  const X = Math.round((41 - 22 * k) * TS - camX), Y = 47 * TS + 4 - camY + Math.round(Math.sin(now / 600));
  g.fillStyle = 'rgba(6,10,28,.62)';
  g.fillRect(X + 2, Y + 16, 28, 5); g.fillRect(X + 4, Y + 21, 24, 2); g.fillRect(X, Y + 14, 32, 2);        // 선체
  g.fillRect(X + 15, Y, 2, 14);                                                                            // 돛대
  for (let i = 0; i < 10; i++) g.fillRect(X + 17, Y + 2 + i, 2 + i, 1);                                    // 앞 돛
  for (let i = 0; i < 8; i++) g.fillRect(X + 14 - i, Y + 4 + i, 1 + i, 1);                                 // 뒤 돛
  g.fillStyle = 'rgba(6,10,28,.25)'; g.fillRect(X + 4, Y + 24, 24, 1); g.fillRect(X + 8, Y + 26, 16, 1);   // 물에 비친 그림자
}
// 숨은 물건 반짝임: 2.8초마다 0.5초
// 사파리존 (도시가 아닌 지도): 아직 안 주운 숨은 물건 칸을 밟으면 줍기
export function cityFind(mapId, x, y) {
  const hid = HIDDEN[mapId]?.find((p) => p.x === x && p.y === y);
  return hid && !hid.where && !wins.has(hid.id) && S.online ? cityPoke(mapId, x, y, '') : null;
}
export function drawSparkles(g, m, camX, camY, now) {
  const list = m._hid; if (!list) return;
  const t = now % 2800; if (t > 520) return;
  const f = Math.floor(t / 130);                               // 0..3
  for (const p of list) {
    if (wins.has(p.id)) continue;
    const cx = p.x * TS + 8 - camX, cy = p.y * TS + 6 - camY;
    g.fillStyle = '#fffbe0';
    const r = f === 0 || f === 3 ? 1 : 2;
    g.fillRect(cx, cy - r, 1, r * 2 + 1); g.fillRect(cx - r, cy, r * 2 + 1, 1);
    if (f === 1 || f === 2) { g.fillStyle = '#ffffff'; g.fillRect(cx, cy, 1, 1); }
  }
}
for (const [id, list] of Object.entries(HIDDEN)) if (MAPS[id]) MAPS[id]._hid = list;

export const ROOM_HINT = '사람들에게 말을 걸어 보세요. 주황 발판을 밟으면 밖으로 나가요.';
export const CITY_HINT = '합스 시티예요. 사람들에게 말을 걸고, 둥근 지붕 체육관에 도전해 보세요!';
export const LEAGUE_HINT = '트레이너 스쿨 안의 포켓몬 리그예요. 방 가운데의 사천왕을 이기면 왼쪽 위 문이 열려요!';
export const GYM_HINT = '체육관이에요. 트레이너를 지나 가장 안쪽의 관장에게 도전하세요!';
export const cityForTest = { state: () => cs, wins: () => [...wins], light: cityLight, NPCS, GYMS };
