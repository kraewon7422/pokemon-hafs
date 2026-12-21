// 잡기 화면: 부스에서 포켓몬을 받기 직전, 공을 위로 휙 던져 잡는 짧은 장면 (Phaser 3, 270×480 세로 화면).
// 포켓몬은 이미 정해져 있다. 공을 다 써도 보통은 지쳐서 얌전해짐 (반드시 잡힘). 던지기 솜씨는 등급(약간의 EXP)만 정한다.
//   catchScene({ dex, name, rarity, level, time, balls = 3, ball = 'red'|'hafs'|'safari', fleeChance = 0, fleeAfterAll = false, remaining = 0,
//                fleeMiss = 0, canRun = false, onMiss = null })
//     → Promise<{ grade:'none'|'nice'|'great'|'excellent', curve, throws, skipped, skipAll, fled, ran }>
//   level: 야생 레벨 (1~100, 없어도 됨). 있으면 난이도 단계 tierOf(level, rarity) → 안쪽 고리 색 (초록·노랑·주황·빨강),
//          고리 최대 크기 (빨강일수록 작게), 기본 잡힘 확률. 없으면 예전처럼 희귀도로만 (색·확률·크기 모두).
//   등급 (나이스·그레이트·엑설런트) 은 공이 색 고리 '안' 에 맞을 때만 (포켓몬 GO 처럼). 고리 밖 = 그냥 맞음 (등급·배율 없음).
//   onMiss: async () => true(도망)/false — 공이 빗나갈 때마다 서버에 물어봄 (0037 사파리존: 도망은 서버가 정함). 있으면 fleeMiss 대신.
//   fleeMiss: 공이 빗나갈(튕겨 나올) 때마다 이 확률로 도망 (예전 서버의 사파리존). canRun: '도망가기' 버튼 (사파리존, 바로 잡기 대신) → fled·ran.
//   fleeAfterAll: 공을 다 쓰면 도망 (레이드 보스). 아니면 fleeChance 확률로 도망 (부스 5%), 아니면 지쳐서 잡힘.
//   confirm: async (caught, { throws, grade, curve }) → true(잡힘)/false(도망)/null(모름) — 끝나기 직전에 서버에 결과를 보내고 그 답대로 연출.
//            '잡았다!' 는 서버가 잡혔다고 할 때만, 서버가 도망이라 하면 튀어나와 도망, 모르면 (인터넷·박스 꽉 참) 어느 쪽도 말하지 않고 끝냄.
//            보낸 뒤엔 result.sent = true (앱은 결과를 다시 보내지 않음).
//   remaining > 0: '남은 포켓몬 모두 바로 잡기 (N)' 버튼도 보임 → 누르면 이번 것도 바로 잡고 skipAll:true.
//   레이드 (fleeAfterAll) 에서는 '바로 잡기' 버튼이 없음 (누르면 공 없이 잡히니까).
// 배경: img/catch/{day,sunset,night}.png (CC0, tools/draw_catch_bg.py). 공·별·반짝이는 이 파일에서 도트로 그림.
// 공은 3D 로 날아감: x 좌우 · y 높이 · z 깊이, 중력 + 약한 공기 저항 + 커브볼 회전(마그누스 힘), 원근으로 화면에 그림.
// Phaser 를 못 불러오거나 무엇이든 실패하면 바로 { grade:'none', skipped:true } 로 끝냄 → 축하 화면을 절대 막지 않음.
import { sfx, bgmPush, bgmBeat, bgmReady } from './sfx.js';
import { josa, reducedMotion } from './ui.js';
import { loadPhaser } from './games/common.js';
import { atlasURL } from './sprites.js';

const W = 270, H = 480;                 // 논리 화면 (배경 그림과 같음)
const SPOT_X = 135, FEET_Y = 356;       // 포켓몬이 서는 밝은 자리 (가운데 y=352, 발은 살짝 아래)
const HOME = { x: 135, y: 436 };        // 손에 든 공 자리
const MON_K = 2;                        // 포켓몬 배율 (64×64 → 128, 모든 포켓몬 같음)
const CYCLE = 1.6;                      // 안쪽 고리가 줄어드는 한 바퀴 (초)
const HIT_PAD = 8;                      // 고리 밖으로 공 반지름만큼은 봐 줌

// ─────── 3D 세계 → 화면 (원근 카메라, 배경 그림에 맞춤) ───────
// 세계 단위 ≈ 미터. x 오른쪽 · y 높이 (땅 0) · z 앞쪽 (던지는 곳 z=0 → 포켓몬 z=ZM).
// 카메라: z=-ZC, 높이 CAM_H 에서 수평으로 봄 → 지평선 화면 y=HY.  땅의 z=0 → 화면 y=HOME.y, 땅의 z=ZM → 자리 가운데 y=352.
const HY = 236, SPOT_Y = 352, ZC = 5;
const ZM = ZC * ((HOME.y - HY) / (SPOT_Y - HY) - 1);      // ≈ 3.62
const CAM_H = 0.22 * (ZC + ZM);                           // 자리 타원 (세로/가로 ≈ 0.22) 에서 나온 카메라 높이 ≈ 1.9
const FOC = (HOME.y - HY) * ZC / CAM_H;                   // 초점 거리 (도트) ≈ 527
const BALL_K = 2;                                         // z=0 에서 공 배율 (15 도트 → 30)
const BR = 7.5 * BALL_K * ZC / FOC;                       // 공 반지름 (세계) ≈ 0.14
const GRAV = 9.8, DRAG = 0.03;                            // 중력, 공기 저항 (a = -DRAG·|v|·v)
const LAUNCH = 38 * Math.PI / 180;                        // 던지는 각 (위로)
const CURVE_M = 0.75;                                     // 커브볼 옆 가속 = CURVE_M · 앞 속도 (≈ 4 m/s²)
const STEP = 1 / 240;                                     // 물리 한 걸음 (초)
const SPIN_TAU = 2.4;                                      // 공 회전이 공기 중에서 줄어드는 시간 (초) — 휘는 힘도 같이 줄어듦
const AIM_MAX = 24 * Math.PI / 180, AIM_REF = 45 * Math.PI / 180;   // 휙 방향 → 던지는 방향: 옆으로 크게 휙 해도 24° 까지만 (부드럽게 눌림)
const AIM_HELP = 0.3, AIM_HELP_CURVE = 0.6;               // 조준 도움: 가리킨 곳을 포켓몬 쪽으로 이만큼 당김 (커브볼은 돌리다 놓으면 옆으로 놓이기 쉬워서 더 많이)
const HOLD_TOP = 372, HOLD_GIVE = 0.3, HOLD_MIN = 330;     // 손에 든 공: 이 높이 위로는 고무줄처럼 덜 따라옴 (딱 걸려서 원이 납작해지지 않게)
const BOUNCE = 0.45, SKID = 0.78, ROLL = 4;             // 땅에 튈 때 위아래 반발 · 앞뒤 마찰 · 구르는 마찰 (m/s²)
// 휙 속도 (CSS px/초) → 힘. S_MID 로 던지면 딱 고리 가운데. 500~2500 은 늘 맞음 (힘 0.945~1.10배),
// 그 밖에서는 빨리 변해 약하면 앞에 떨어지고 (포켓몬 크기에 따라 ≈310~470 아래) 아주 세면 넘어감 (≈2700~4200 위).
const S_MID = 1118, S_SPAN = Math.sqrt(5);
const PW_LO = -Math.log(0.945), PW_HI = Math.log(1.10);

const BG_URL = (t) => new URL(`../img/catch/${t}.png`, import.meta.url).href;
// 배경 그림 맨 위 / 맨 아래 색 (화면이 그림보다 길 때 위아래를 채움)
const EDGE = { day: ['#19adf5', '#84c669'], sunset: ['#3a2868', '#9ca452'], night: ['#16102c', '#3f5c65'],
  shore: ['#5e92eb', '#f5d6af'], desert: ['#63b3e1', '#f5d6af'], cave: ['#28414b', '#366a84'],
  snow: ['#a9c3e0', '#eef4fa'], lava: ['#160c12', '#3a2a2a'], plant: ['#10161e', '#3e4a58'], dragon: ['#0e0a1a', '#2a2448'] };   // 0067: 발전소 · 용암 · 용의 굴 · 눈밭 = v4 그림 (tools/draw_catch_zone_bg_v4.py, 위아래 줄 색은 그대로)
// 구역 배경 (사파리존 만남의 enc.zone): 해변·연못 = 바닷가, 사막 = 모래, 동굴 = 동굴, 눈밭 · 용암 · 발전소 · 용의 굴 (img/catch/{shore,desert,cave,snow,lava,plant,dragon}.png — tools/draw_catch_zone_bg.py,
// 스크립트로 그린 도트 v2). 울트라 스페이스 = 밤 배경 + 보랏빛. 그 밖 (풀숲·깊은 곳·레이드·전설·QR) = 시간대 배경 (낮·노을·밤)
const ZONE_BG = { beach: 'shore', pond: 'shore', shore: 'shore', desert: 'desert', cave: 'cave', snow: 'snow', lava: 'lava', plant: 'plant', dragon: 'dragon' };
const INDOOR_BG = new Set(['cave', 'lava', 'plant', 'dragon']);   // 시간대 빛을 얹지 않는 배경 (동굴 · 실내 · 용암 하늘은 늘 같음)
// 바깥 구역 배경 위에 시간대 빛 (동굴은 늘 같음): [색, 진하기]
const TOD_TINT = { day: null, sunset: [0xf07848, 0.2], night: [0x16102c, 0.45] };
const RING = { common: 0x58d858, rare: 0xf8a830, legendary: 0xf04848, mythic: 0xf04848 };
// 레벨이 없을 때 (부스 · QR 야생 · 방랑 · 레이드): 희귀도 → 같은 색 단계 (흔함 초록 · 희귀 주황 · 전설 빨강) — 고리 색과 잡힘 확률이 늘 맞게
const RAR_TIER = { common: 0, rare: 2, legendary: 3, mythic: 3 };
// 난이도 단계 (level 이 있을 때): 0 초록 · 1 노랑 · 2 주황 · 3 빨강 (포켓몬 GO 색). 고리 최대 크기 (R 의 배)
const TIER_RING = [0x58d858, 0xf8e030, 0xf88830, 0xf04848];
const TIER_MAX = [1.0, 0.92, 0.84, 0.75];
// 0055: 원 색깔별 잡힘 확률 = 서버 설정 (catch_config.rates: base 기본 · max 나이스·커브를 곱해도 넘지 않는 최대). 튕겨냄 = 1 − 잡힘.
//   app.js catchConfig() 가 받을 때마다 setCatchRates → 기기에도 적어 둠 (오프라인 · 예전 서버 = 마지막 값, 처음이면 아래 기본값)
const RATES0 = { base: [0.70, 0.50, 0.33, 0.18], max: [0.95, 0.80, 0.60, 0.45] };
const okRates = (r) => !!r && [r.base, r.max].every((a) => Array.isArray(a) && a.length === 4 && a.every((x) => Number.isFinite(Number(x)) && x >= 0 && x <= 1));
let RATES = (() => { try { const r = JSON.parse(localStorage.getItem('catch_rates') || 'null'); return okRates(r) ? r : RATES0; } catch { return RATES0; } })();
export function setCatchRates(r) {
  if (!okRates(r)) return;
  RATES = { base: r.base.map(Number), max: r.max.map((x, i) => Math.max(Number(x), Number(r.base[i]))) };
  try { localStorage.setItem('catch_rates', JSON.stringify(RATES)); } catch { /* 저장 못 해도 이번엔 씀 */ }
}
export const catchRates = () => RATES;
// 한 번 맞혔을 때 잡힐 확률: 단계 t 의 기본 × 보너스 (전설 배틀 이김) × 등급 배수 × 커브 1.3, 그 단계의 최대를 넘지 않음
export function catchChance(t, grade = 'none', curve = false, bonus = 1) {
  const i = clamp(Math.round(Number(t) || 0), 0, 3);
  return Math.min(RATES.max[i], RATES.base[i] * (Number(bonus) || 1) * (GRADE_K[grade] || 1) * (curve ? 1.3 : 1));
}
// 야생 레벨 + 희귀도 → 단계 0~3. 레벨 ≤15 →0, ≤28 →1, ≤40 →2, 그 위 →3 · 희귀 +1 · 전설·환상은 언제나 3
export function tierOf(level, rarity = 'common') {
  if (rarity === 'legendary' || rarity === 'mythic') return 3;
  const lv = Number(level) || 1;
  const t = lv <= 15 ? 0 : lv <= 28 ? 1 : lv <= 40 ? 2 : 3;
  return clamp(t + (rarity === 'rare' ? 1 : 0), 0, 3);
}
const GRADE_K = { nice: 1.2, great: 1.5, excellent: 2.0 };
const GRADE_TXT = { nice: ['나이스!', '#ffffff'], great: ['그레이트!', '#98f080'], excellent: ['엑설런트!', '#ffd23f'] };
const RANK = { none: 0, nice: 1, great: 2, excellent: 3 };
const vibrate = (p) => { try { navigator.vibrate?.(p); } catch { /* iOS: 없음 */ } };
const play = (n) => { try { sfx[n]?.(); } catch { /* 소리는 없어도 됨 */ } };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const CANCEL = Symbol('cancel');
// 시험용: window.__czRandom = () => 0.3 처럼 주면 잡힘·쳐내기 운을 고정 (평소엔 Math.random)
const rand = () => (typeof window.__czRandom === 'function' ? window.__czRandom() : Math.random());

// ─────── 물리 (순수 함수) ───────
const proj = (x, y, z) => { const d = Math.max(0.6, z + ZC); return { x: SPOT_X + FOC * x / d, y: HY + FOC * (CAM_H - y) / d, d }; };
// 공기 중 한 걸음: 중력 + 공기 저항 + 커브 (옆 가속은 앞 속도에 비례 — 세로축으로 도는 공의 마그누스 힘)
function physStep(p, ax, h) {
  const sp = Math.hypot(p.vx, p.vy, p.vz);
  const k = p.sp ?? 1;                                     // 남은 회전 (1 → 0)
  p.vx += (ax * k * p.vz - DRAG * sp * p.vx) * h;
  p.vy += (-GRAV - DRAG * sp * p.vy) * h;
  p.vz += (-DRAG * sp * p.vz) * h;
  p.x += p.vx * h; p.y += p.vy * h; p.z += p.vz * h;
  if (p.sp != null) p.sp *= 1 - h / SPIN_TAU;
}
// 땅을 무시하고 포켓몬 면 (z=ZM) 을 지나는 점 (못 가면 null)
function simCross(p0, vx, vy, vz, ax) {
  const p = { x: p0.x, y: p0.y, z: p0.z, vx, vy, vz, sp: 1 };
  for (let t = 0; t < 4; t += STEP) {
    const { x, y, z } = p;
    physStep(p, ax, STEP);
    if (p.z >= ZM) { const k = (ZM - z) / (p.z - z || 1); return { x: x + (p.x - x) * k, y: y + (p.y - y) * k, t: t + STEP * k }; }
    if (p.vz <= 0.05) break;
  }
  return null;
}
// 손을 놓은 화면 점 → 세계 점 (z=0 면 위, 땅보다 낮으면 땅 위에 놓고 그만큼 앞쪽으로)
function releaseAt(sx, sy) {
  let z = 0, y = CAM_H - (sy - HY) * ZC / FOC;
  if (y < BR) { y = BR; z = FOC * (CAM_H - BR) / Math.max(1, sy - HY) - ZC; }
  const d = z + ZC;
  return { x: (sx - SPOT_X) * d / FOC, y, z };
}
const power = (s) => {
  const u = clamp(Math.log(Math.max(1, s) / S_MID) / Math.log(S_SPAN), -3, 3);
  return Math.exp((u < 0 ? PW_LO : PW_HI) * (0.6 * u + 0.4 * u ** 3));
};
// 이 자리에서 LAUNCH 각으로 던져 화면 y=cy (고리 가운데 높이) 를 지나게 하는 속력
function nominalSpeed(p0, cy) {
  const yt = CAM_H - (cy - HY) * (ZM + ZC) / FOC;
  let lo = 1.5, hi = 25;
  for (let i = 0; i < 28; i++) {
    const v = (lo + hi) / 2; const r = simCross(p0, 0, v * Math.sin(LAUNCH), v * Math.cos(LAUNCH), 0);
    if (!r || r.y < yt) lo = v; else hi = v;
  }
  return (lo + hi) / 2;
}

export function defaultTime(d = new Date()) {
  const m = d.getHours() * 60 + d.getMinutes();
  if (m >= 7 * 60 && m < 16 * 60) return 'day';
  if (m >= 16 * 60 && m < 19 * 60) return 'sunset';
  return 'night';
}

// 스타일은 처음 한 번만 넣음 (.cz- 로 시작)
function injectStyle() {
  if (document.getElementById('cz-style')) return;
  const s = document.createElement('style');
  s.id = 'cz-style';
  s.textContent = `
.cz-layer{position:fixed;inset:0;z-index:10000;overflow:hidden;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;overscroll-behavior:none;opacity:0;transition:opacity .25s}
.cz-layer.cz-on{opacity:1}
.cz-area{position:absolute;top:env(safe-area-inset-top,0px);right:env(safe-area-inset-right,0px);bottom:env(safe-area-inset-bottom,0px);left:env(safe-area-inset-left,0px);display:flex;align-items:center;justify-content:center}
.cz-box{position:relative;flex:none;overflow:hidden;touch-action:none;image-rendering:pixelated}
.cz-box canvas{display:block;image-rendering:pixelated;image-rendering:crisp-edges;touch-action:none}
.cz-btns{position:absolute;top:6px;right:6px;z-index:2;display:flex;flex-direction:column;align-items:flex-end;gap:8px;max-width:calc(100% - 92px)}
.cz-skip{position:relative;min-width:44px;min-height:44px;padding:0 12px;box-sizing:border-box;border:3px solid #f8f8f8;border-radius:6px;background:rgba(24,32,48,.78);color:#fff;font:bold 16px/1 Galmuri11,'Apple SD Gothic Neo',sans-serif;white-space:nowrap;word-break:keep-all;cursor:pointer;touch-action:manipulation;box-shadow:0 2px 0 rgba(0,0,0,.3)}
.cz-all{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;padding:6px 10px;font-size:14px;line-height:1.15;background:rgba(150,40,40,.86)}
.cz-all span{display:block;white-space:nowrap}
.cz-skip:active{transform:translateY(1px)}
.cz-skip:focus-visible{outline:3px solid #ffd23f;outline-offset:2px}
@media (prefers-reduced-motion:reduce){.cz-layer{transition:none}}`;
  document.head.append(s);
}

// ───────────── 도트 그림 (캔버스 → Phaser 텍스처) ─────────────
function sheet(sc, key, fw, fh, frames) {
  const cv = document.createElement('canvas'); cv.width = fw * frames.length; cv.height = fh;
  const g = cv.getContext('2d');
  frames.forEach((fn, i) => fn((x, y, c) => { if (x < 0 || y < 0 || x >= fw || y >= fh || !c) return; g.fillStyle = c; g.fillRect(i * fw + x, y, 1, 1); }));
  const t = sc.textures.addCanvas(key, cv);
  frames.forEach((_, i) => t.add(i, 0, i * fw, 0, fw, fh));
}
const rowsPx = (rows, pal) => (px) => rows.forEach((r, y) => [...r].forEach((ch, x) => px(x, y, pal[ch])));

// 공 15×15 (가운데 7,7). 띠는 가운데 줄, 단추는 가운데 점 → 정확히 가운데. 프레임 15×19: 0 닫힘, 1 열림(뚜껑 4칸 위)
//   red  = 빨강·하양 (부스)   hafs = HAFS 볼: 파랑 위 · 금색 띠 (가운데 3줄) · 하양 아래 (레이드)
//   safari = 사파리볼: 카키 위에 초록 얼룩 무늬 · 아래는 밝은 모래색 (사파리존)
const BALL_OY = 4, BALL_ORIGIN_Y = (BALL_OY + 7.5) / 19;
const BALL_COL = {
  red: { hi: '#ff8a78', dark: '#b02030', top: '#e83838' },
  hafs: { hi: '#8cb4ff', dark: '#1c3c98', top: '#3064d0' },
  safari: { hi: '#e8e0a0', dark: '#6a6a28', top: '#a8a050', spot: '#4e7a2c', low: '#efe4bc', lowD: '#c8b888' },
};
// 사파리볼 얼룩 (위 반쪽, 공 안의 좌표) — 손으로 찍은 무늬
const CAMO = new Set(['5,1', '6,1', '9,1', '3,3', '4,3', '4,2', '8,2', '9,2', '10,2', '10,3', '11,3', '11,4', '6,4', '7,4', '7,3', '7,5', '8,5', '2,5', '3,5', '12,5', '12,4', '9,5', '5,5']);
// 0067: 닫힌 · 열린 공 (15 도트) 도 날아가는 공과 같은 그림 (ballArt 15 · 0°) — 예전엔 따로 그려서 테두리가 마름모처럼 보였음
function ballFrame(open, style = 'red') { return ballArt(15, 0, open, style); }
// 공 그림 하나 (닫힘) → 작은 캔버스 (앱 화면의 아이콘용, 예: 사파리존 남은 볼). k = CSS 배율
export function ballCanvas(style = 'red', k = 2) {
  const c = document.createElement('canvas'); c.width = 15; c.height = 15; c.className = 'ball-ico';
  const g = c.getContext('2d');
  ballFrame(false, style)((x, y, col) => { if (col) { g.fillStyle = col; g.fillRect(x, y - BALL_OY, 1, 1); } });
  c.style.width = c.style.height = `${15 * k}px`; c.style.imageRendering = 'pixelated';
  return c;
}
// ─────── 0055 날아가고 흔들리는 공: 미리 그린 도트 그림 (돌림 · 크기) ───────
// 예전: 15 도트 그림 하나를 Phaser 가 소수 배율 · 소수 각도로 돌려 그림 → 가장자리 도트가 들쭉날쭉 깨지고 흔들릴 때 반짝거림.
// 지금: 크기 (지름 BALL_D0~BALL_D1 도트) × 각도 (BALL_A 개, 7.5° 마다) 마다 도트로 다시 그린 그림을 골라 씀 — 늘 도트 하나 = 화면 2칸,
//   돌리지도 늘리지도 않고 위치는 정수 칸. 테두리는 늘 둥근 같은 원, 띠 · 단추 · 무늬만 돌아감 (15 · 0° = 예전 그림과 똑같음).
const BALL_A = 48, BALL_D0 = 5, BALL_D1 = 22;
const ballLift = (d) => Math.max(2, Math.round(d * 4 / 15));   // 열린 뚜껑이 올라가는 칸
const HEX = (c) => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
// 지름 d · 각도 ang (도, 시계 방향) · 열림 → px(x, y, 색): y 는 뚜껑 자리 (ballLift) 를 위에 둔 칸
// 0067 단추 = 공 가운데에서 잰 도트 거리² (돌려도 같은 모양). 홀수 공은 가운데가 도트, 짝수 공은 가운데가 도트 사이라 따로:
//   하얀 판  ≤17: 홀수 3×3 · 짝수 2-4-4-2  /  ≥18: 홀수 3-5-5-5-3 · 짝수 4-6-6-6-6-4
//   검은 테두리 = 하얀 판 바깥 한 칸 (모서리는 빠짐 → 둥글게)
const BTN_I = (d) => (d <= 17 ? (d % 2 ? 3 : 3.5) : (d % 2 ? 6.5 : 10));
const BTN_O = (d) => (d <= 17 ? (d % 2 ? 6.5 : 10) : (d % 2 ? 13.5 : 20));
export function ballArt(d, ang, open, style = 'red') {
  const P = BALL_COL[style] || BALL_COL.red; const hafs = style === 'hafs'; const saf = style === 'safari';
  const c = (d - 1) / 2, r2 = (d / 2 - 0.2) ** 2, k = 15 / d, L = ballLift(d);   // 0067: 반지름을 조금 키워 위 · 아래 · 옆이 평평한 둥근 도트 원 (예전 −0.36 = 마름모처럼 보임)
  const co = Math.cos(ang * Math.PI / 180), si = Math.sin(ang * Math.PI / 180);
  const inside = (x, y) => x >= 0 && y >= 0 && x < d && y < d && (x - c) ** 2 + (y - c) ** 2 <= r2;
  return (px) => {
    if (open) {                                                   // 열린 공 안의 빛 (뚜껑 아래)
      for (let j = 1; j < L; j++) for (let x = 0; x < d; x++) {
        const dx = Math.abs(x - c);
        if (dx <= 4 / k && (j < L - 1 || dx <= 2 / k)) px(x, L + Math.round(c) - j, '#fff4a8');
      }
    }
    for (let y = 0; y < d; y++) for (let x = 0; x < d; x++) {
      if (!inside(x, y)) continue;
      const dx = x - c, dy = y - c;
      const u = dx * co + dy * si, v = -dx * si + dy * co;        // 공 무늬 좌표 (돌림, 화면 도트)
      const U = u * k, V = v * k, b2 = U * U + V * V;             // 15 도트 공 기준 좌표
      const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
      let col;
      if (edge) col = '#182030';
      else if (u * u + v * v <= (d < 13 ? 2.01 : BTN_O(d))) col = (u * u + v * v <= (d < 13 ? 0.26 : BTN_I(d))) ? '#ffffff' : '#182030';   // 0067: 단추 = 화면 도트 기준 둥근 원 (돌려도 같은 모양) · 작은 공 = 3×3
      else if (hafs && v >= -1.5 && v < 1.5) col = v >= -0.5 && v < 0.5 ? '#ffd23f' : '#c89018';      // HAFS 금색 띠
      else if (v >= -0.5 && v < 0.5) col = '#182030';                                                 // 띠 (늘 한 도트 굵기)
      else if (v < 0) col = U >= -4.5 && U < -1.5 && V >= -5.5 && V < -2.5 ? P.hi
        : (v >= -1.5 || (hafs && v >= -2.5)) ? P.dark : saf && CAMO.has(`${Math.round(U + 7)},${Math.round(V + 7)}`) ? P.spot : P.top;
      else if (saf) col = V >= 3.5 || U >= 4.5 ? P.lowD : P.low;
      else col = V >= 3.5 || U >= 4.5 ? '#c4ccd8' : '#ffffff';
      px(x, y + L - (open && v < -0.5 ? L : 0), col);
    }
  };
}
// 그림판 하나: 줄 = 크기 d, 칸 0 = 열림, 1..BALL_A = 닫힌 공의 각도. 프레임 이름 `${d}o` · `${d}_${i}`
function ballAtlas(sc, key, style) {
  const rows = []; let H2 = 0;
  for (let d = BALL_D0; d <= BALL_D1; d++) { rows.push([d, H2]); H2 += d + ballLift(d); }
  const cv = document.createElement('canvas'); cv.width = (BALL_A + 1) * BALL_D1; cv.height = H2;
  const g = cv.getContext('2d'); const img = g.createImageData(cv.width, cv.height); const D = img.data; const cache = {};
  for (const [d, y0] of rows) {
    for (let i = 0; i <= BALL_A; i++) {
      const x0 = i * BALL_D1, hh = d + ballLift(d);
      ballArt(d, i ? (i - 1) * 360 / BALL_A : 0, i === 0, style)((x, y, col) => {
        if (!col || x < 0 || y < 0 || x >= d || y >= hh) return;
        const o = ((y0 + y) * cv.width + x0 + x) * 4; const [r, gg, b] = cache[col] ||= HEX(col);
        D[o] = r; D[o + 1] = gg; D[o + 2] = b; D[o + 3] = 255;
      });
    }
  }
  g.putImageData(img, 0, 0);
  const t = sc.textures.addCanvas(key, cv);
  for (const [d, y0] of rows) for (let i = 0; i <= BALL_A; i++) t.add(i ? `${d}_${i - 1}` : `${d}o`, 0, i * BALL_D1, y0, d, d + ballLift(d));
}
const STAR = rowsPx(['....k....', '...kyk...', '...kyk...', 'kkkywykkk', 'kyywwwyyk', '.kkywykk.', '..kyyyk..', '.kyk.kyk.', '.kk...kk.'], { k: '#5a3a10', y: '#ffd23f', w: '#fff8d0' });
const SPARK = rowsPx(['..w..', '..y..', 'wyWyw', '..y..', '..w..'], { w: '#fff4a8', y: '#ffd23f', W: '#ffffff' });
const DOT = rowsPx(['ww', 'ww'], { w: '#ffffff' });
const ANGER = rowsPx(['.rr.rr.', 'rr...rr', 'r.....r', '.......', 'r.....r', 'rr...rr', '.rr.rr.'], { r: '#ff3040' });
const SMOKE = rowsPx(['..sss..', '.swwws.', 'swwwwws', 'swwwwss', 'swwwss.', '.ssss..', '.......'], { s: '#5a6478', w: '#f4f6fa' });
const ARROW = rowsPx(['...k...', '..kwk..', '.kwwwk.', 'kwwwwwk', 'kkwwwkk', '..kwk..', '..kwk..', '..kkk..'], { k: '#182030', w: '#ffffff' });

// ═════════════════════════════ 장면 ═════════════════════════════
// onThrow(n) = 볼을 던질 때마다 (n = 이 장면에서 던진 수) — 사파리존이 기기에 적어 둠 (앱을 닫아도 볼 수가 이어지게)
export async function catchScene({ dex, name, rarity = 'common', level = null, time, balls = 3, ball: ballStyle = 'red', fleeChance = 0, fleeAfterAll = false, remaining = 0, fleeMiss = 0, canRun = false, onThrow = null, onMiss = null, confirm = null, intro = null, shiny = false, sand = false, zone = null, bonus = 1 } = {}) {   // bonus: 잡힘 확률 배수 (0055 전설 배틀을 이기면 catch_config.legend_bonus) · intro: 시작 글 (0038 전설: '{n}' = 공 개수) · shiny: 반짝이는 색 (0042) · sand: 사막 (0043, = zone 'desert') · zone: 사파리존 구역 (배경)
  const tod = ['day', 'sunset', 'night'].includes(time) ? time : defaultTime();
  const zn = sand ? 'desert' : String(zone || '');
  const bgKey = ZONE_BG[zn] || (zn === 'ultra' ? 'night' : tod);
  // 화면 위에 덮는 빛: 바깥 구역 배경 = 시간대 빛 · 울트라 스페이스 = 보랏빛 · 사막 = 옅은 모래바람
  const tints = [zn === 'ultra' ? [0x8030c0, 0.32] : null, ZONE_BG[zn] && !INDOOR_BG.has(bgKey) ? TOD_TINT[tod] : null, zn === 'desert' ? [0xe0a050, 0.16] : null].filter(Boolean);
  const BALLS = clamp(Math.round(Number(balls) || 3), 1, 20);
  const style = BALL_COL[ballStyle] ? ballStyle : 'red';
  const fleeP = clamp(Number(fleeChance) || 0, 0, 1);
  const missP = clamp(Number(fleeMiss) || 0, 0, 1);
  const left = Math.max(0, Math.round(Number(remaining) || 0));
  const canSkip = !fleeAfterAll && !canRun;
  const rar = RING[rarity] ? rarity : 'common';
  const hasLv = level != null && level !== '' && Number.isFinite(Number(level));
  const tier = hasLv ? tierOf(clamp(Math.round(Number(level)), 1, 100), rar) : null;   // null = 예전처럼 희귀도로만
  const ringCol = tier != null ? TIER_RING[tier] : RING[rar];
  const ringMax = tier != null ? TIER_MAX[tier] : 1;
  const ti = tier != null ? tier : RAR_TIER[rar];   // 0055: 잡힘 확률 단계 = 고리 색
  const baseP = catchChance(ti, 'none', false, bonus);
  const nm = String(name || '포켓몬');
  const rm = (() => { try { return reducedMotion(); } catch { return false; } })();
  let speed = 1;                        // 바로 잡기 = 두 배 빠르게
  const D = (ms) => Math.round(ms * (rm ? 0.5 : 1) * speed);

  let done = false, dead = false, game = null, ro = null, bootTimer = 0, resolveP;
  const result = { grade: 'none', curve: false, throws: 0, skipped: false, skipAll: false, fled: false, ran: false, sent: false };
  const out = new Promise((r) => { resolveP = r; });
  const listeners = [];
  const on = (el, ev, fn, opt) => { el.addEventListener(ev, fn, opt); listeners.push([el, ev, fn, opt]); };

  let layer, area, box, skipBtn, allBtn;
  // 배경 음악: 잡기 장면 동안 야생 곡 (레이드 보스 = HAFS 볼이면 배틀 곡), 끝나면 원래 곡으로
  const TRACK = style === 'hafs' ? 'battle' : 'wild';
  const music = bgmPush(TRACK);
  const cleanup = () => {
    dead = true;
    music.pop();
    clearTimeout(bootTimer);
    ro?.disconnect();
    for (const [el, ev, fn, opt] of listeners) el.removeEventListener(ev, fn, opt);
    listeners.length = 0;
    if (game) { try { game.loop.wake(); } catch { /* */ } try { game.destroy(true); } catch { /* */ } game = null; }
    layer?.remove();
  };
  // 정확히 한 번만 끝냄
  const finish = (fade = true) => {
    if (done) return; done = true;
    const r = { grade: result.grade, curve: result.curve, throws: result.throws, skipped: result.skipped, skipAll: result.skipAll, fled: result.fled, ran: result.ran, sent: result.sent };
    const end = () => { cleanup(); resolveP(r); };
    if (fade && layer && !rm) { layer.classList.remove('cz-on'); setTimeout(end, 280); } else end();
  };
  const bail = () => { result.skipped = true; result.grade = 'none'; finish(false); };

  try {
    injectStyle();
    const [top, bot] = EDGE[bgKey];
    layer = document.createElement('div');
    layer.className = 'cz-layer';
    layer.setAttribute('role', 'dialog');
    layer.setAttribute('aria-label', `${nm} 잡기`);
    const css = (c, a) => `rgba(${c >> 16},${(c >> 8) & 255},${c & 255},${a})`;
    layer.style.background = [...tints.map(([c, a]) => `linear-gradient(${css(c, a)}, ${css(c, a)})`), `linear-gradient(${top} 0 50%, ${bot} 50% 100%)`].join(', ');   // 위아래 빈칸도 같은 빛
    area = document.createElement('div'); area.className = 'cz-area';
    box = document.createElement('div'); box.className = 'cz-box';
    // 오른쪽 위 버튼: 바로 잡기 (+ 남은 포켓몬이 있으면 모두 바로 잡기). 레이드는 버튼 없음
    const btns = document.createElement('div'); btns.className = 'cz-btns';
    skipBtn = document.createElement('button'); skipBtn.type = 'button'; skipBtn.className = 'cz-skip'; skipBtn.textContent = '바로 잡기';
    if (canSkip) btns.append(skipBtn);
    let runBtn = null;
    if (canRun) { runBtn = document.createElement('button'); runBtn.type = 'button'; runBtn.className = 'cz-skip'; runBtn.textContent = '도망가기'; btns.append(runBtn); }
    if (canSkip && left > 0) {
      allBtn = document.createElement('button'); allBtn.type = 'button'; allBtn.className = 'cz-skip cz-all';
      allBtn.setAttribute('aria-label', `남은 포켓몬 모두 바로 잡기 (${left}마리)`);
      const l1 = document.createElement('span'); l1.textContent = '남은 포켓몬 모두';
      const l2 = document.createElement('span'); l2.textContent = `바로 잡기 (${left})`;
      allBtn.append(l1, l2); btns.append(allBtn);
    }
    box.append(btns); area.append(box); layer.append(area);
    document.body.append(layer);
    requestAnimationFrame(() => layer?.classList.add('cz-on'));

    // 화면에 맞추기: 세로 270×480 을 남는 자리에 꽉 (PC 는 폭 560 까지), 가능하면 기기 픽셀 정수 배
    const fit = () => {
      if (dead) return;
      const r = area.getBoundingClientRect(); const dpr = window.devicePixelRatio || 1;
      const k0 = Math.max(0.5, Math.min(Math.min(r.width, 560) / W, r.height / H));
      const kInt = Math.floor(k0 * dpr) / dpr;
      const k = kInt >= k0 * 0.8 && kInt > 0 ? kInt : k0;
      box.style.width = `${Math.round(W * k)}px`; box.style.height = `${Math.round(H * k)}px`;
      const cv = game?.canvas;
      if (cv) { cv.style.width = box.style.width; cv.style.height = box.style.height; cv.style.margin = '0'; }
    };
    fit();
    ro = new ResizeObserver(fit); ro.observe(area);
    on(window, 'resize', fit);

    // 스크롤·확대·길게 누르기 막기
    const isBtn = (t) => !!t?.closest?.('.cz-skip');
    const stop = (e) => { if (!isBtn(e.target)) e.preventDefault(); };
    on(layer, 'touchstart', stop, { passive: false });
    on(layer, 'touchmove', (e) => e.preventDefault(), { passive: false });
    on(layer, 'gesturestart', (e) => e.preventDefault());
    on(layer, 'contextmenu', (e) => e.preventDefault());
    on(layer, 'dblclick', (e) => e.preventDefault());

    // 바로 잡기 (누르는 순간)
    let skipFn = null;
    const doSkip = (e) => { e?.preventDefault?.(); if (done || result.skipped || result.fled) return; result.skipped = true; play('select'); if (skipFn) skipFn(); else bail(); };
    const doAll = (e) => { if (done || result.skipped || result.fled) return; result.skipAll = true; doSkip(e); };
    on(skipBtn, 'pointerdown', doSkip);
    on(skipBtn, 'click', doSkip);
    if (allBtn) { on(allBtn, 'pointerdown', doAll); on(allBtn, 'click', doAll); }
    // 도망가기 (사파리존): 공을 겨눌 때만
    let runFn = null;
    const doRun = (e) => { e?.preventDefault?.(); if (done || result.skipped || result.fled || !runFn) return; runFn(); };
    if (runBtn) { on(runBtn, 'pointerdown', doRun); on(runBtn, 'click', doRun); }

    // Phaser 가 8초 안에 안 뜨면 그냥 넘어감
    let sceneReady = false;
    bootTimer = setTimeout(() => { if (!sceneReady) bail(); }, 8000);
    const fonts = document.fonts?.load
      ? Promise.race([Promise.all([document.fonts.load('12px Galmuri11'), document.fonts.load('bold 12px Galmuri11')]).catch(() => {}), new Promise((r) => setTimeout(r, 1500))])
      : Promise.resolve();
    // 곡이 나오기 시작할 때까지도 기다림 (최대 1.5초) → 포켓몬 등장을 곡의 박에 맞출 수 있게
    const [Phaser, SHEET] = await Promise.all([loadPhaser(), atlasURL([dex], !!shiny), fonts, bgmReady(TRACK, 1500)]);
    const ATLAS_URL = SHEET.url;     // 이 포켓몬 한 칸짜리 그림판 (sprites.js)
    if (dead) return out;

    let tick = () => {};
    game = new Phaser.Game({
      type: Phaser.AUTO, parent: box, width: W, height: H,
      pixelArt: true, roundPixels: true, antialias: false, backgroundColor: bot, banner: false,
      audio: { noAudio: true }, input: { keyboard: false, mouse: false, touch: false, gamepad: false }, disableContextMenu: true,
      scale: { mode: Phaser.Scale.NONE, autoCenter: Phaser.Scale.NO_CENTER },
      callbacks: { postBoot: (g) => { if (dead) g.destroy(true); } },
      scene: {
        key: 'catch',
        preload() {
          this.load.spritesheet('mons', ATLAS_URL, { frameWidth: 64, frameHeight: 64 });
          this.load.image('bg', BG_URL(bgKey));
        },
        create() {
          try { setup(this); sceneReady = true; clearTimeout(bootTimer); } catch (e) { console.warn('[catch] setup', e); bail(); }
        },
        // 물리는 1/240초 고정 걸음이라 프레임이 길어도 같은 궤적 → 0.1초까지는 그대로 (느린 폰 10~20fps 에서 공이 느려지지 않게)
        update(t, d) { try { tick(Math.min(0.1, d / 1000)); } catch (e) { console.warn('[catch] tick', e); bail(); } },
      },
    });
    if (game.canvas) { game.canvas.style.imageRendering = 'pixelated'; box.insertBefore(game.canvas, btns); }
    game.scale?.on?.('resize', fit);
    fit();

    // ═══════════════════════ 장면 만들기 ═══════════════════════
    function setup(sc) {
      // 텍스처
      sheet(sc, 'ball', 15, 19, [ballFrame(false, style), ballFrame(true, style)]);
      ballAtlas(sc, 'ballR', style);   // 0055: 날아가고 흔들리는 공 = 미리 그린 크기 · 각도 그림
      sheet(sc, 'smoke', 7, 7, [SMOKE]);
      sheet(sc, 'star', 9, 9, [STAR]);
      sheet(sc, 'spark', 5, 5, [SPARK]);
      sheet(sc, 'dot', 2, 2, [DOT]);
      sheet(sc, 'anger', 7, 7, [ANGER]);
      sheet(sc, 'arrow', 7, 8, [ARROW]);
      const monTex = sc.textures.get('mons');
      const frame = SHEET.frame(dex);
      // 포켓몬 모양 (보이는 픽셀 테두리) + 흰 실루엣 (빛으로 변할 때)
      let bb = { x0: 12, y0: 8, x1: 52, y1: 63 };
      {
        const im = monTex.getSourceImage(); const cols = Math.max(1, Math.floor(im.width / 64));
        const cv = document.createElement('canvas'); cv.width = 64; cv.height = 64;
        const g = cv.getContext('2d');
        g.drawImage(im, (frame % cols) * 64, Math.floor(frame / cols) * 64, 64, 64, 0, 0, 64, 64);
        try {
          const d = g.getImageData(0, 0, 64, 64).data; let x0 = 64, y0 = 64, x1 = -1, y1 = -1;
          for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) if (d[(y * 64 + x) * 4 + 3] > 20) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
          if (x1 >= 0) bb = { x0, y0, x1: x1 + 1, y1: y1 + 1 };
        } catch { /* 기본 모양 */ }
        g.globalCompositeOperation = 'source-in'; g.fillStyle = '#ffffff'; g.fillRect(0, 0, 64, 64);
        sc.textures.addCanvas('monW', cv);
      }
      const bw = (bb.x1 - bb.x0) * MON_K, bh = (bb.y1 - bb.y0) * MON_K;
      const bcx = ((bb.x0 + bb.x1) / 2 - 32) * MON_K;          // 발 기준 몸 가운데
      const bcy = (64 - (bb.y0 + bb.y1) / 2) * MON_K;
      const footY = FEET_Y - (64 - bb.y1) * MON_K;              // 그림 아래 빈칸이 있어도 발이 자리에 닿게
      const R = Math.round(clamp(Math.max(bw, bh) / 2 * 0.72 + 4, 28, 48));   // 바깥 고리 반지름 = 맞는 범위

      // 배경 · 그림자 · 포켓몬
      if (sc.textures.exists('bg')) sc.add.image(0, 0, 'bg').setOrigin(0).setDepth(0);
      tints.forEach(([c, a], i) => sc.add.rectangle(0, 0, W, H, c, a).setOrigin(0).setDepth(0.5 + i * 0.01));   // 배경 위 빛 (포켓몬 · 공은 그 위)
      const shadow = sc.add.graphics().setDepth(1);
      const bsh = sc.add.graphics().setDepth(2.5);              // 나는 공의 그림자 (포켓몬 뒤로 가면 1.5)
      const mon = sc.add.image(SPOT_X, footY, 'mons', frame).setOrigin(0.5, 1).setScale(0).setDepth(3);
      const monW = sc.add.image(SPOT_X, footY, 'monW').setOrigin(0.5, 1).setScale(0).setDepth(4).setAlpha(0);
      const rings = sc.add.graphics().setDepth(5);
      const ball = sc.add.image(HOME.x, H + 30, 'ball', 0).setOrigin(0.5, BALL_ORIGIN_Y).setScale(2).setDepth(6);   // 포켓몬 뒤로 가면 2
      // 0055: ball 은 위치 · 크기 · 각도 · 열림만 기억 (그리지 않음). 화면에는 ballV = 그 크기 · 각도에 맞는 미리 그린 도트 그림을 정수 칸에
      ball.willRender = () => false;
      const ballV = sc.add.image(HOME.x, H + 30, 'ballR', '15_0').setScale(2).setDepth(6);
      const syncBall = () => {
        ballV.setVisible(ball.visible);
        if (!ball.visible) return;
        const d = clamp(Math.round(15 * Math.abs(ball.scaleX) / 2), BALL_D0, BALL_D1);
        const L = ballLift(d);
        const open = String(ball.frame?.name) === '1';
        const a = ((Math.round(ball.angle / (360 / BALL_A)) % BALL_A) + BALL_A) % BALL_A;
        ballV.setFrame(open ? `${d}o` : `${d}_${a}`).setOrigin(0.5, (L + d / 2) / (d + L))
          .setPosition(Math.round(ball.x), Math.round(ball.y)).setAlpha(ball.alpha).setDepth(ball.depth);
        if (ball.isTinted) ballV.setTint(ball.tintTopLeft); else ballV.clearTint();
      };
      const fx = sc.add.graphics().setDepth(7);   // 할퀴기 등 잠깐 그리는 것
      // 남은 공: 5개까지는 하나씩, 그보다 많으면 공 하나 + ×숫자 (10개도 좁은 화면에서 넘치지 않게)
      const hud = []; const hudMany = BALLS > 5;
      for (let i = 0; i < (hudMany ? 1 : BALLS); i++) hud.push(sc.add.image(16 + i * 19, 18, 'ball', 0).setOrigin(0.5, BALL_ORIGIN_Y).setDepth(9).setVisible(false));
      const TXT = (x, y, s, size = 12, col = '#ffffff') => sc.add.text(x, y, s, { fontFamily: 'Galmuri11', fontSize: `${size}px`, fontStyle: 'bold', color: col, padding: { top: 2, bottom: 1 } })
        .setShadow(1, 1, '#182030', 0, false, true);
      // 아래 글상자 (어두운 GBA 상자)
      const tb = sc.add.graphics().setDepth(9).setVisible(false);
      tb.fillStyle(0x182030, 1).fillRect(6, 390, W - 12, 80);
      tb.fillStyle(0xf8f8f8, 1).fillRect(8, 392, W - 16, 76);
      tb.fillStyle(0x283048, 1).fillRect(11, 395, W - 22, 70);
      tb.lineStyle(1, 0x586890, 1).strokeRect(13.5, 397.5, W - 27, 65);
      const tbText = TXT(22, 405, '', 12).setDepth(10).setWordWrapWidth(W - 44, false).setLineSpacing(8).setVisible(false);
      const hudNum = hudMany ? TXT(28, 18, '', 12).setOrigin(0, 0.5).setDepth(9).setVisible(false) : null;
      const hint = TXT(W / 2, 372, '공을 위로 휙!', 12).setOrigin(0.5, 0.5).setDepth(9).setVisible(false);
      const hintArrow = sc.add.image(W / 2, 396, 'arrow').setScale(2).setDepth(9).setVisible(false);
      const say = (s) => { tb.setVisible(!!s); tbText.setVisible(!!s).setText(s || ''); };

      // ─────── 흐름 제어: 바로 잡기 하면 지금 하던 연출을 모두 끊음 ───────
      let seq = 0;
      const ctl = () => {
        const my = ++seq;
        const alive = () => my === seq && !dead;
        return {
          alive,
          wait: (ms) => new Promise((res, rej) => sc.time.delayedCall(D(ms), () => (alive() ? res() : rej(CANCEL)))),
          tw: (cfg) => new Promise((res, rej) => sc.tweens.add({ ...cfg, duration: D(cfg.duration || 1), onComplete: () => (alive() ? res() : rej(CANCEL)) })),
        };
      };
      const run = (fn) => { const c = ctl(); fn(c).catch((e) => { if (e !== CANCEL) { console.warn('[catch]', e); bail(); } }); };

      // ─────── 상태 ───────
      let phase = 'intro';            // intro | aim | grab | flight | seq | end
      let T = 0, ringT = 0, frozen = null; // frozen = 던질 때 안쪽 고리 비율 (날아가는 동안 멈춰 보임)
      let ringOn = false, ballsLeft = BALLS, grab = null, curveArmed = false, sparkT = 0, idleT = 0, hinted = false;
      let introSkip = null;
      const evlog = [];   // 시험용 기록 (던지기·명중·빗나감)
      let traj = [];      // 시험용: 마지막 공의 화면 궤적
      const B = { free: false, ox: 0, hop: 0, sx: MON_K, sy: MON_K, ph: 'idle', tm: 1.2, from: 0, to: 0, dur: 0.3, el: 0, h: 0, cr: 0.2 };
      const ratio = () => (frozen != null ? frozen : ringMax * (1 - 0.85 * ((ringT % CYCLE) / CYCLE)));
      const center = () => ({ x: mon.x + bcx, y: mon.y - bcy });
      const innerR = (r) => Math.max(3, R * r);   // 색 고리 반지름 (그림 = 등급 판정)
      const ballOk = () => ballsLeft > 0;

      const showHud = (v) => {
        if (hudMany) { hud[0].setVisible(v).setAlpha(ballsLeft > 0 ? 1 : 0.28); hudNum.setVisible(v).setText(`×${ballsLeft}`); return; }
        hud.forEach((h, i) => h.setVisible(v).setAlpha(i < ballsLeft ? 1 : 0.28));
      };

      // 포켓몬 움직임 (조준하는 동안, 미리 웅크려서 알려 줌)
      const nextIdle = () => (rar === 'common' ? 2.2 + Math.random() * 1.4 : rar === 'rare' ? 1.0 + Math.random() * 0.8 : 1.2 + Math.random() * 0.8);
      const startMove = () => {
        B.from = B.ox; B.el = 0;
        if (rar === 'common') { B.to = B.ox; B.h = 6; B.dur = 0.32; B.cr = 0.16; }
        else if (rar === 'rare') { B.to = B.ox > 0 ? -22 : B.ox < 0 ? 22 : (Math.random() < 0.5 ? -22 : 22); B.h = 4; B.dur = 0.36; B.cr = 0.3; }
        else { B.to = Math.round((Math.random() * 2 - 1) * 12); B.h = 20; B.dur = 0.62; B.cr = 0.34; }
        B.ph = 'crouch'; B.tm = B.cr;
      };
      const behave = (dt) => {
        if (!B.free) return;
        B.tm -= dt;
        if (B.ph === 'idle') { B.sx = MON_K; B.sy = MON_K; if (B.tm <= 0) startMove(); }
        else if (B.ph === 'crouch') { B.sx = MON_K * 1.07; B.sy = MON_K * 0.9; if (B.tm <= 0) { B.ph = 'move'; B.el = 0; } }
        else if (B.ph === 'move') {
          B.el += dt; const u = Math.min(1, B.el / B.dur); const e = u * u * (3 - 2 * u);
          B.ox = B.from + (B.to - B.from) * e; B.hop = Math.sin(Math.PI * u) * B.h; B.sx = MON_K * 0.95; B.sy = MON_K * 1.06;
          if (u >= 1) { B.ph = 'land'; B.tm = 0.1; B.hop = 0; }
        } else if (B.ph === 'land') { B.sx = MON_K * 1.05; B.sy = MON_K * 0.94; if (B.tm <= 0) { B.ph = 'idle'; B.tm = nextIdle(); } }
        const bob = rm ? 0 : Math.round(Math.sin(T * 3.2));
        mon.setPosition(SPOT_X + Math.round(B.ox), footY - Math.round(B.hop) + (B.ph === 'idle' ? bob : 0)).setScale(B.sx, B.sy);
      };
      const resetMon = () => { B.ox = 0; B.hop = 0; B.ph = 'idle'; B.tm = nextIdle(); B.sx = MON_K; B.sy = MON_K; };

      const draw = () => {
        // 그림자 (포켓몬 발밑, 뛰면 작아짐)
        shadow.clear();
        if (mon.visible && mon.scaleX > 0.2) {
          const k = clamp(1 - B.hop / 40, 0.5, 1) * (mon.scaleX / MON_K);
          shadow.fillStyle(0x0a1a10, 0.3).fillEllipse(mon.x + bcx, FEET_Y + 2, Math.max(16, bw * 0.85) * k, 9 * k);
        }
        rings.clear();
        if (ringOn) {
          const c = center(); const r = ratio();
          rings.lineStyle(4, 0x182030, 0.25).strokeCircle(c.x, c.y + 1, R);
          rings.lineStyle(2, 0xffffff, 0.95).strokeCircle(c.x, c.y, R);
          rings.lineStyle(3, ringCol, 1).strokeCircle(c.x, c.y, innerR(r));
        }
      };

      // ─────── 나는 공 (3D 물리 → 원근 그림) ───────
      // fly = { p:{x,y,z,vx,vy,vz}, ax(커브 옆 가속 계수), spin(도/초), mode: throw|miss|deflect|rebound, c(흐름), ev(종류, 정보) }
      let fly = null;
      const placeBall = (f) => {
        const p = f.p; const q = proj(p.x, p.y, p.z); const behind = p.z > ZM + 0.02;
        ball.setPosition(q.x, q.y).setScale(BALL_K * ZC / q.d).setDepth(behind ? 2 : 6);
        // 땅 그림자: 공 바로 아래 (x,0,z), 높이 올라갈수록 옅어짐
        const g = proj(p.x, 0, p.z); const w = 2 * BR * FOC / g.d * 1.1;
        bsh.clear().setDepth(behind ? 1.5 : 2.5);
        bsh.fillStyle(0x0a1a10, 0.34 * clamp(1 - (p.y - BR) / 2.2, 0.22, 1)).fillEllipse(g.x, g.y, w, Math.max(2, w * CAM_H / g.d));
        if (traj.length < 900) traj.push({ t: +f.t.toFixed(3), x: +q.x.toFixed(1), y: +q.y.toFixed(1), s: +(BALL_K * ZC / q.d).toFixed(3), gx: +g.x.toFixed(1), gy: +g.y.toFixed(1), h: +p.y.toFixed(3), z: +p.z.toFixed(3), wx: +p.x.toFixed(3), a: Math.round(ball.angle), m: f.mode });
        return q;
      };
      const endFly = (f, how) => {   // how: keep (공 그대로) | hide | fade
        if (f.over) return; f.over = true;
        if (fly === f) fly = null;
        bsh.clear();
        if (how === 'fade' && f.c.alive()) {
          sc.tweens.add({ targets: ball, alpha: 0, duration: D(260), onComplete: () => { if (!f.c.alive()) return; ball.setVisible(false).setAlpha(1); f.res(how); } });
          return;
        }
        if (how === 'hide') ball.setVisible(false);
        f.res(how);
      };
      const flyDone = async (c, f) => { await f.done; if (!c.alive()) throw CANCEL; };
      const stepFly = (dt) => {
        const f = fly; if (!f) return;
        if (!f.c.alive()) { fly = null; bsh.clear(); return; }
        f.acc += dt * 1000 / D(1000);                      // 움직임 줄이기 = 다른 연출처럼 두 배 빨리
        const p = f.p;
        while (f.acc >= STEP && fly === f) {
          f.acc -= STEP; f.t += STEP;
          const { x: px, y: py, z: pz } = p; const pvy = p.vy;
          physStep(p, f.onGround ? 0 : f.ax, STEP);
          f.angle += f.spin * STEP;
          if (!f.onGround) f.spin *= 1 - STEP / SPIN_TAU;      // 회전도 공기 중에서 서서히 줄어듦
          if ((pz < ZM) !== (p.z < ZM)) {                  // 포켓몬 면을 지남 (앞→뒤 또는 뒤→앞)
            const k = (ZM - pz) / (p.z - pz || 1);
            const w = { x: px + (p.x - px) * k, y: py + (p.y - py) * k, z: ZM };
            f.ev('cross', { w, q: proj(w.x, w.y, w.z) });
            if (fly !== f) break;
          }
          if (p.y < BR) {                                  // 땅
            p.y = BR;
            if (p.vy < -0.9) {
              const imp = -p.vy; p.vy = imp * BOUNCE; p.vx *= SKID; p.vz *= SKID; if (!f.onGround) f.landT = f.t; f.onGround = true;
              f.spin = f.spin * 0.6 + (p.vx >= 0 ? 1 : -1) * Math.hypot(p.vx, p.vz) / BR * 57.3 * 0.4;
              f.ev('bounce', { imp, q: proj(p.x, p.y, p.z) });
              if (fly !== f) break;
            } else {                                         // 구름 (미끄럼 마찰로 멈춤)
              p.vy = 0; if (!f.onGround) f.landT = f.t; f.onGround = true; f.rolling = true;
              const hs = Math.hypot(p.vx, p.vz); const ns = Math.max(0, hs - ROLL * STEP);
              if (hs > 0) { p.vx *= ns / hs; p.vz *= ns / hs; }
              f.spin = (p.vx >= 0 ? 1 : -1) * ns / BR * 57.3 * 0.4;
            }
          }
          if (pvy > 0 && p.vy <= 0 && !f.onGround) { f.ev('apex', {}); if (fly !== f) break; }
        }
        if (f.over) return;
        ball.setAngle(f.angle);
        const q = placeBall(f);
        if (f.rolling && Math.hypot(p.vx, p.vz) < 0.04) f.ev('stop', { q });
        else if (q.x < -24 || q.x > W + 24 || q.y > H + 24 || q.y < -40) f.ev('out', { q, fade: false });
        else if (p.z > ZM + 5.5 || f.t > 5 || (f.onGround && f.t - f.landT > 1.1)) f.ev('out', { q, fade: true });   // 땅에 떨어진 뒤 1.1초면 사라짐
      };

      tick = (dt) => {
        T += dt;
        if (ringOn && frozen == null) ringT += dt;
        behave(dt);
        stepFly(dt);
        draw();
        syncBall();
        monW.setPosition(mon.x, mon.y).setScale(mon.scaleX, mon.scaleY).setVisible(mon.visible);
        if (grab && phase === 'grab') {
          if (T - grab.moved > 0.08) grab.w *= Math.exp(-dt / 0.45);        // 손가락이 멈추면 회전이 서서히 줄어듦
          ball.setAngle(ball.angle + grab.w * 57.3 * 1.5 * dt);              // 손가락 한 바퀴 = 공 한 바퀴 반
          grab.still = Math.abs(grab.w) < 1.2 ? grab.still + dt : 0;
          if (curveArmed && grab.still > 1.2) { curveArmed = false; grab.spin = 0; grab.ang = null; }   // 포켓몬고처럼: 한참 멈추면 회전이 풀림
        }
        // 커브볼 반짝이
        if (curveArmed && ball.visible && (phase === 'grab' || phase === 'flight' || phase === 'aim')) {
          sparkT -= dt;
          if (sparkT <= 0) {
            sparkT = 0.06;
            const s = sc.add.image(ball.x + (Math.random() - 0.5) * 14 * ball.scaleX / 2, ball.y + (Math.random() - 0.5) * 14 * ball.scaleX / 2, 'spark').setDepth(ball.depth + 0.5);
            sc.tweens.add({ targets: s, y: s.y - 8, alpha: 0, duration: 420, onComplete: () => s.destroy() });   // 0055: 줄이지 않고 옅어지기만
          }
        }
        // 한동안 안 던지면 힌트
        if (phase === 'aim') {
          idleT += dt;
          const show = !hinted || idleT > 6;
          hint.setVisible(show); hintArrow.setVisible(show);
          if (show) { const b = rm ? 0 : Math.round(Math.sin(T * 6) * 3); hintArrow.y = 392 + b; }
        } else { hint.setVisible(false); hintArrow.setVisible(false); }
      };

      // ─────── 조각 효과 ───────
      const label = (s, col, x, y, big = true) => {
        const t = TXT(clamp(x, 70, W - 70), clamp(y, 80, 380), s, 12, col).setOrigin(0.5).setDepth(8).setStroke('#182030', 3);
        const k = big ? 2 : 1;
        t.setScale(k * 1.4);
        sc.tweens.add({ targets: t, scale: k, duration: D(180), ease: 'Back.easeOut' });
        sc.tweens.add({ targets: t, y: t.y - 14, alpha: 0, delay: D(900), duration: D(400), onComplete: () => t.destroy() });
        return t;
      };
      const burst = (x, y, n = 8) => {
        for (let i = 0; i < (rm ? 4 : n); i++) {
          const a = (i / n) * Math.PI * 2 + 0.3; const d = 30 + Math.random() * 16;
          const s = sc.add.image(x, y, 'star').setDepth(8).setScale(2);   // 0055: 돌리지 않음 · 정수 배율 (도트가 깨지지 않게)
          sc.tweens.add({ targets: s, x: x + Math.cos(a) * d, y: y + Math.sin(a) * d * 0.8, alpha: 0, duration: D(650), ease: 'Quad.easeOut', onComplete: () => s.destroy() });
        }
      };
      const lightStream = (fx0, fy0, tx, ty) => {
        for (let i = 0; i < (rm ? 4 : 12); i++) {
          const d = sc.add.image(fx0 + (Math.random() - 0.5) * bw * 0.8, fy0 + (Math.random() - 0.5) * bh * 0.8, 'dot').setDepth(7).setScale(1 + (i % 2));
          sc.tweens.add({ targets: d, x: tx, y: ty, alpha: 0.2, delay: i * 18, duration: D(320), ease: 'Quad.easeIn', onComplete: () => d.destroy() });
        }
      };

      const newBall = async (c) => {
        ball.setTexture('ball', 0).clearTint().setAngle(0).setAlpha(1).setScale(2).setDepth(6).setPosition(HOME.x, H + 24).setVisible(true);
        curveArmed = false;
        await c.tw({ targets: ball, y: HOME.y, duration: 260, ease: 'Back.easeOut' });
      };

      // ─────── 잡는 연출 (공 안으로 빨려 들어감 → 흔들림) ───────
      // bx,by: 공이 열리는 자리, k0: 그때 공 크기, gy: 공이 떨어질 땅 (화면 y)
      const suckIn = async (c, bx, by, k0 = 1.4, gy = FEET_Y - 4) => {
        // 공이 포켓몬 위에서 열림 → 포켓몬이 빛이 되어 빨려 들어감
        B.free = false; ringOn = false;
        await c.tw({ targets: ball, x: bx, y: by, scale: k0, angle: 0, duration: 200, ease: 'Quad.easeOut' });
        ball.setFrame(1); play('ballPop'); vibrate(25);
        await c.tw({ targets: monW, alpha: 1, duration: 120 });
        const cc = center();
        lightStream(cc.x, cc.y, bx, by);
        await c.tw({ targets: [mon, monW], x: bx, y: by + bh * 0.1, scaleX: 0, scaleY: 0, duration: 330, ease: 'Quad.easeIn' });
        mon.setVisible(false); monW.setAlpha(0);
        ball.setFrame(0);
        await c.wait(140);
        // 땅으로 떨어짐
        await c.tw({ targets: ball, y: gy, duration: 320, ease: 'Bounce.easeOut' });
        play('blip');
      };
      const shake = async (c, n) => {
        for (let i = 0; i < n; i++) {
          await c.wait(i ? 380 : 450);
          play('blip'); vibrate(18);
          const x0 = ball.x;
          await c.tw({ targets: ball, angle: -24, x: x0 - 2, duration: 110, ease: 'Sine.easeOut' });
          await c.tw({ targets: ball, angle: 22, x: x0 + 2, duration: 170, ease: 'Sine.easeInOut' });
          await c.tw({ targets: ball, angle: 0, x: x0, duration: 110, ease: 'Sine.easeIn' });
        }
      };
      const caught = async (c) => {
        await c.wait(320);
        play('select'); vibrate([30, 40, 60]);
        burst(ball.x, ball.y - 8, 8);
        ball.setTint(0xb8b8c8);
        say(shiny ? `반짝이는 ${josa(nm, '을', '를')} 잡았다!` : `${josa(nm, '을', '를')} 잡았다!`);
        showHud(false);
        await c.wait(160);
        play('catch');
        await c.wait(1150);
        phase = 'end';
        finish(true);
      };
      // 서버 판정 (confirm 옵션): 끝날 때 한 번만 보냄. confirm 이 없으면 (부스) 장면이 정한 대로
      let verdictP = null;
      const verdict = (want) => {
        if (!confirm) return Promise.resolve(want);
        if (!verdictP) {
          result.sent = true;
          const snap = { throws: result.throws, grade: result.grade, curve: result.curve };
          verdictP = Promise.resolve().then(() => confirm(want, snap)).then((v) => (v === true || v === false ? v : null), () => null);
        }
        return verdictP;
      };
      // 결과를 모름 (인터넷 끊김 · 박스가 꽉 참 …): '잡았다' 도 '도망쳤다' 도 말하지 않고 끝냄 → 앱이 이유를 알려 줌
      const unsure = async (c) => {
        await c.wait(320);
        showHud(false); say('…');
        await c.wait(700);
        phase = 'end';
        finish(true);
      };
      // 공이 흔들린 뒤: 서버가 잡혔다고 할 때만 '잡았다!', 도망이라 하면 튀어나와 도망
      const settle = async (c, vP) => {
        const v = await vP;
        if (v === true) { await caught(c); return; }
        if (v === false) { await escape(c); await c.wait(250); await flee(c); return; }
        await unsure(c);
      };
      // 0055: 공이 열릴 때 번쩍 — 동그란 빛을 6 → 12 → 18 도트로 (부드러운 늘림 대신 끊어서, 도트가 깨지지 않게) + 반짝이 6개
      const popFlash = (x, y) => {
        const gfx = sc.add.graphics().setDepth(7.5);
        const R = rm ? [10] : [6, 12, 18];
        R.forEach((r, i) => sc.time.delayedCall(D(i * 55), () => { gfx.clear().fillStyle(0xffffff, 0.9 - i * 0.25).fillCircle(Math.round(x), Math.round(y), r); }));
        sc.time.delayedCall(D(R.length * 55 + 40), () => gfx.destroy());
        for (let i = 0; i < (rm ? 3 : 6); i++) {
          const a = (i / 6) * Math.PI * 2;
          const s = sc.add.image(Math.round(x), Math.round(y), 'spark').setDepth(8).setScale(2);
          sc.tweens.add({ targets: s, x: Math.round(x + Math.cos(a) * 26), y: Math.round(y + Math.sin(a) * 20), alpha: 0, duration: D(380), ease: 'Quad.easeOut', onComplete: () => s.destroy() });
        }
      };
      const escape = async (c) => {
        await c.wait(260);
        ball.setFrame(1); play('ballPop'); vibrate(40);
        const bx = ball.x, by = ball.y;
        popFlash(bx, by - 4);   // 0055: 튕겨낼 때 펑 — 하얀 빛 (정수 반지름 3단계) + 반짝이
        mon.setVisible(true).setPosition(bx, by).setScale(0); monW.setPosition(bx, by).setScale(0).setAlpha(1);
        sc.tweens.add({ targets: ball, y: by - 10, duration: D(140), ease: 'Quad.easeOut', yoyo: true, hold: D(40),
          onComplete: () => sc.tweens.add({ targets: ball, alpha: 0, duration: D(200), onComplete: () => ball.setVisible(false) }) });
        await c.tw({ targets: [mon, monW], x: SPOT_X + Math.round(B.ox), y: footY, scaleX: MON_K, scaleY: MON_K, duration: 260, ease: 'Back.easeOut' });
        await c.tw({ targets: monW, alpha: 0, duration: 140 });
        // 화난 깡충 두 번 + 핏대
        const cc = center();
        const ang = sc.add.image(cc.x + bw * 0.35, cc.y - bh * 0.45, 'anger').setDepth(8).setScale(2);
        sc.tweens.add({ targets: ang, scale: 2.6, yoyo: true, repeat: 2, duration: D(140), onComplete: () => ang.destroy() });
        label('앗, 튀어나왔다!', '#ffffff', W / 2, cc.y - bh / 2 - 18, false);
        play('wrong');
        for (let i = 0; i < 2; i++) {
          await c.tw({ targets: mon, y: footY - 12, duration: 130, ease: 'Quad.easeOut' });
          await c.tw({ targets: mon, y: footY, duration: 130, ease: 'Quad.easeIn' });
        }
        resetMon();
      };

      // 도망: 두리번 → 웅크렸다가 연기를 피우며 옆으로 깡충깡충 → 화면 밖. 잡기 화면은 '도망쳤다…' 로 끝남
      const puff = (x, y, n = 6, big = 2) => {
        for (let i = 0; i < (rm ? 3 : n); i++) {
          const a = Math.PI + (i / Math.max(1, n - 1)) * Math.PI;
          const s = sc.add.image(x, y, 'smoke').setDepth(4.5).setScale(big).setAlpha(0.95);
          sc.tweens.add({ targets: s, x: x + Math.cos(a) * 26, y: y + Math.sin(a) * 12 - 6, scale: big * 1.6, alpha: 0, duration: D(520), ease: 'Quad.easeOut', onComplete: () => s.destroy() });
        }
      };
      const flee = async (c) => {
        phase = 'seq'; ringOn = false; B.free = false; showHud(false); frozen = null;
        result.fled = true;
        btns.hidden = true;   // 도망치는 중엔 '바로 잡기' 없음
        mon.setVisible(true).setAngle(0); monW.setAlpha(0);
        await c.tw({ targets: mon, x: SPOT_X, y: footY, scaleX: MON_K, scaleY: MON_K, duration: 200 });
        const cc = center();
        label('!?', '#ffd23f', cc.x, cc.y - bh / 2 - 16, false);
        await c.tw({ targets: mon, x: SPOT_X - 4, duration: 120, yoyo: true, repeat: 1 });
        await c.tw({ targets: mon, scaleX: MON_K * 1.1, scaleY: MON_K * 0.85, duration: 240, ease: 'Sine.easeOut' });
        play('fail'); vibrate([30, 30, 30]);
        puff(mon.x, FEET_Y - 4, 7, 2);
        for (let i = 0; i < 2; i++) {
          await c.tw({ targets: mon, x: mon.x + 34, y: footY - 22, scaleX: MON_K * 0.95, scaleY: MON_K * 1.06, duration: 170, ease: 'Quad.easeOut' });
          await c.tw({ targets: mon, y: footY, scaleX: MON_K * 1.05, scaleY: MON_K * 0.94, duration: 140, ease: 'Quad.easeIn' });
          puff(mon.x, FEET_Y - 2, 4, 1.5); play('blip');
        }
        await c.tw({ targets: mon, x: W + bw, y: footY - 34, scaleX: MON_K * 0.9, scaleY: MON_K * 0.9, duration: 360, ease: 'Quad.easeIn' });
        mon.setVisible(false);
        say(`${josa(nm, '이', '가')} 도망쳤다…`);
        await c.wait(1700);
        phase = 'end';
        finish(true);
      };

      // 다음 공 또는 지쳐서 얌전해짐
      const nextOrTired = async (c) => {
        if (ballOk()) {
          if (onMiss) {                                                   // 사파리존 (0037): 서버가 도망을 정함 (못 물어보면 결과 때 서버가 굴림)
            let fled = false;
            try { fled = !!(await onMiss()); } catch { fled = false; }
            if (fled) { await flee(c); return; }
          } else if (missP > 0 && rand() < missP) { await flee(c); return; }   // 예전 서버: 놓칠 때마다 도망칠 수 있음
          await newBall(c);
          ringT = 0; frozen = null; ringOn = true; B.free = true; phase = 'aim'; idleT = 0;
          return;
        }
        // 공을 다 썼음 → 레이드 보스는 도망, 부스는 fleeChance 확률로 도망, 아니면 지쳐서 반드시 잡힘 (서버가 있으면 서버 답대로)
        const v = await verdict(!(fleeAfterAll || (fleeP > 0 && rand() < fleeP)));
        if (v === null) { await unsure(c); return; }
        if (!v) { await flee(c); return; }
        phase = 'seq'; ringOn = false; B.free = false; showHud(false);
        await c.tw({ targets: mon, x: SPOT_X, y: footY, scaleX: MON_K * 1.05, scaleY: MON_K * 0.9, duration: 300 });
        say(`${josa(nm, '은', '는')} 지쳐서 얌전해졌다!`);
        await c.wait(1200);
        say('');
        // 마지막 공이 저절로 굴러옴
        ball.setTexture('ball', 0).clearTint().setAlpha(1).setVisible(true).setScale(1.4).setAngle(0).setDepth(6).setPosition(W + 16, FEET_Y + 20);
        play('ballThrow');
        await c.tw({ targets: ball, x: SPOT_X + bw / 2 + 8, y: FEET_Y + 4, angle: -720, duration: 900, ease: 'Quad.easeOut' });
        const cc = center();
        await suckIn(c, cc.x, cc.y - bh / 2 - 10);
        await shake(c, 3);
        await caught(c);   // 서버가 이미 잡혔다고 함 (위 verdict)
      };

      // ─────── 던지기 ───────
      // rel: 손을 놓은 화면 점, (dx,dy): 휙 방향 (화면), css: 휙 속도 (CSS px/초), curve: false | 'cw' | 'ccw'
      const throwBall = (rel, dx, dy, css, curve, spinW = 0) => {
        phase = 'flight'; hinted = true;
        result.throws++; ballsLeft--; showHud(true);
        try { onThrow?.(result.throws); } catch { /* 적지 못해도 던지기는 계속 */ }
        frozen = ratio();
        const relRatio = frozen;
        play('ballThrow'); vibrate(10);
        const cc = center();
        const p0 = releaseAt(rel.x, rel.y);
        // 손가락이 가리킨 곳: 휙 선이 고리 가운데 높이에 닿는 화면 x → 포켓몬 깊이의 세계 x
        // 휙 방향 (화면에서 위쪽 기준 각) = 세계에서 좌우로 튼 각. 옆에서 똑바로 위로 던지면 원근대로 가운데 쪽으로 모여 들어감
        const up = Math.max(1e-3, -dy);
        const th = (curve ? 0.5 : 1) * AIM_MAX * Math.tanh(Math.atan2(dx, up) / AIM_REF);
        const xC = (cc.x - SPOT_X) * (ZM + ZC) / FOC;                       // 포켓몬 (고리 가운데) 의 세계 x
        let xT = p0.x + Math.tan(th) * (ZM - p0.z);
        xT += (xC - xT) * (curve ? AIM_HELP_CURVE : AIM_HELP);
        const sxT = SPOT_X + xT * FOC / (ZM + ZC);
        // 힘: 기준 속력 (이 자리에서 고리 가운데 높이로 가는 속력) × 휙 속도 배율
        const pw = power(css);
        const v = nominalSpeed(p0, cc.y) * pw;
        const vy = v * Math.sin(LAUNCH), vz = v * Math.cos(LAUNCH);
        // 커브볼: 회전 방향으로 휘는 옆 가속. 처음엔 반대쪽으로 나가서 휘어 들어와 가리킨 곳을 지나게 옆 속도를 맞춤
        const side = curve === 'cw' ? 1 : curve === 'ccw' ? -1 : 0;
        const ax = side * CURVE_M * clamp(Math.abs(spinW) / 14, 0.75, 1.3);   // 빨리 돌릴수록 더 휨 (1초에 두 바퀴쯤 = 1)
        let vx = 0;
        for (let i = 0; i < 4; i++) {
          const r = simCross(p0, vx, vy, vz, ax);
          if (!r) { vx = vz * (xT - p0.x) / Math.max(0.5, ZM - p0.z); break; }
          vx += (xT - r.x) / Math.max(0.05, r.t);
        }
        evlog.push(['throw', Math.round(css), +pw.toFixed(3), side, Math.round(sxT)]);
        const willSwat = (rar === 'legendary' || rar === 'mythic') && rand() < 0.25;
        traj = [];
        let res; const doneP = new Promise((r) => { res = r; });
        const f = {
          p: { ...p0, vx, vy, vz, sp: 1 }, ax, spin: side ? side * clamp(Math.abs(spinW) * 57.3 * 1.5, 900, 2200) : (dx >= 0 ? 1 : -1) * (300 + 45 * v), angle: ball.angle,
          mode: 'throw', t: 0, acc: 0, onGround: false, rolling: false, over: false, c: ctl(), done: doneP, res,
        };
        const toMiss = (q, why) => {
          f.mode = 'miss';
          evlog.push(['miss', why, Math.round(q.x), Math.round(q.y)]);
          run((k) => { f.c = k; return missed(k, f, q); });
        };
        f.ev = (type, info) => {
          if (f.mode === 'throw') {
            if (type === 'cross') {
              const q = info.q; const c2 = center();
              const hit = Math.hypot(q.x - c2.x, q.y - c2.y) <= R + HIT_PAD;
              if (hit && willSwat) {
                f.mode = 'deflect'; evlog.push(['swat']);
                run((k) => { f.c = k; return swat(k, f, q); });
              } else if (hit) {
                // 등급은 공 (가운데) 이 던질 때의 색 고리 안에 맞았을 때만 — 같은 화면 좌표 (q, 지금 고리 가운데 c2)
                const inside = Math.hypot(q.x - c2.x, q.y - c2.y) <= innerR(relRatio);
                evlog.push(['hit', Math.round(q.x), Math.round(q.y), Math.round(c2.x), Math.round(c2.y), inside, +innerR(relRatio).toFixed(1)]);
                f.mode = 'rebound';
                run((k) => { f.c = k; return onHit(k, relRatio, inside, !!curve, f, q); });
              } else {
                // 고리 아래로 몸에 맞으면 (발치) 툭 튕겨 나옴, 위·옆이면 그냥 지나감
                if (q.y > c2.y && Math.abs(q.x - c2.x) < bw / 2) { f.p.vz = -0.3 * Math.abs(f.p.vz); f.p.vx *= 0.5; play('blip'); }
                toMiss(q, q.y < c2.y - R ? 'over' : Math.abs(q.x - c2.x) > R ? 'wide' : 'low');
              }
            } else if (type === 'bounce') { play('blip'); toMiss(info.q, 'short'); }
            else if (type === 'stop' || type === 'out') { toMiss(info.q, type === 'out' ? 'out' : 'short'); f.ev(type, info); }
          } else if (f.mode === 'miss' || f.mode === 'deflect') {
            if (type === 'bounce') { if (info.imp > 1.2) play('blip'); }
            else if (type === 'cross' && f.onGround && f.p.vz > 0 && Math.abs(info.q.x - center().x) < bw / 2) { f.p.vz = -0.3 * Math.abs(f.p.vz); f.p.vx *= 0.5; }   // 굴러가다 발에 막힘
            else if (type === 'stop') endFly(f, 'fade');
            else if (type === 'out') endFly(f, info.fade ? 'fade' : 'hide');
          } else if (f.mode === 'rebound') {
            if (type === 'apex' || type === 'bounce' || type === 'stop' || type === 'out') endFly(f, 'keep');
          }
        };
        fly = f;
        placeBall(f);
      };

      // 전설: 맞기 직전 앞발로 쳐냄 → 맞은 자리에서 옆·위로 튕겨 날아감 (속도가 바뀜)
      const swat = async (c, f, q) => {
        phase = 'seq'; frozen = null; ringOn = false;
        const bx = q.x, by = q.y; const dir = bx < mon.x ? -1 : 1;
        // 포켓몬이 번쩍 + 앞발 할퀴기
        monW.setAlpha(0.85);
        sc.tweens.add({ targets: monW, alpha: 0, duration: D(260) });
        mon.setScale(MON_K * 1.12, MON_K * 0.95);
        // 할퀸 자국 세 줄 (굵은 흰 줄 + 어두운 테두리)
        fx.clear();
        const claw = (w, col) => { fx.lineStyle(w, col, 1); for (let i = -1; i <= 1; i++) fx.lineBetween(bx - 14 * dir + i * 9, by - 18, bx + 6 * dir + i * 9, by + 16); };
        claw(7, 0x182030); claw(3, 0xffffff);
        fx.setAlpha(1);
        sc.tweens.add({ targets: fx, alpha: 0, delay: D(140), duration: D(220), onComplete: () => fx.clear() });
        play('hit'); vibrate([20, 30, 20]);
        if (!rm) sc.tweens.add({ targets: mon, x: mon.x + 3, duration: 40, yoyo: true, repeat: 3 });
        label('튕겨냈다!', '#ff8a78', W / 2, mon.y - bh - 14, false);
        // 맞은 자리에서 새 속도: 옆으로 세게, 위로, 앞으로 오던 힘은 반대로 조금
        const p = f.p; p.z = Math.min(p.z, ZM - 0.02);
        p.vx = dir * 6.5 + 0.2 * p.vx; p.vy = 4.2; p.vz = -0.35 * Math.abs(p.vz);
        f.ax = 0; f.spin = dir * 1800;
        await flyDone(c, f);
        mon.setScale(MON_K);
        await c.wait(450);
        await nextOrTired(c);
      };

      // (이름이 onMiss 이면 위 옵션 onMiss (서버에 묻기) 를 가려 버려서 safari_turn 이 한 번도 안 불렸음 → 다른 이름)
      const missed = async (c, f, q) => {
        phase = 'seq'; frozen = null;
        label('빗나갔다!', '#ffffff', q.x, q.y - 34, false);
        await flyDone(c, f);   // 공이 땅에 튀고 굴러 멈추거나 화면 밖으로 나갈 때까지
        ball.setVisible(false);
        await nextOrTired(c);
      };

      const onHit = async (c, rr, inside, curve, f, q) => {
        phase = 'seq'; B.free = false;
        // 색 고리 밖 = 그냥 맞음 (등급 없음, 배율 1). 안이면 고리 크기로 등급 (예전 그대로)
        const grade = !inside ? 'none' : rr < 0.35 ? 'excellent' : rr < 0.65 ? 'great' : 'nice';
        if (RANK[grade] > RANK[result.grade]) result.grade = grade;
        if (curve) result.curve = true;
        play('correct'); vibrate(30);
        const cc = center();
        if (grade !== 'none') { const [txt, col] = GRADE_TXT[grade]; label(txt, col, cc.x, cc.y - bh / 2 - 22); }
        if (curve) sc.time.delayedCall(grade !== 'none' ? D(260) : 0, () => label('커브볼!', '#7fd8ff', cc.x, cc.y - bh / 2 + 6, false));
        const pc = catchChance(ti, grade, curve, bonus);   // 0055: 원 색깔별 (서버 설정) · 최대를 넘지 않음
        const u = rand();
        const ok = u < pc;
        const vP = ok ? verdict(true) : null;   // 잡혔으면 바로 서버에 보냄 (공이 흔들리는 동안 답이 옴)
        // 아깝게 놓칠수록 많이 흔들림
        const close = ok ? 1 : (u - pc) / (1 - pc);
        const n = ok ? 3 : close < 0.34 ? 3 : close < 0.67 ? 2 : 1;
        // 맞은 자리에서 포켓몬 몸에 맞고 위로 톡 튀어 오름 (머리 위쯤까지, 최대 60 도트) → 꼭대기에서 열림
        const p = f.p; p.z = Math.min(p.z, ZM - 0.03);
        const rise = clamp(q.y - (cc.y - bh / 2 - 10), 14, 60);
        p.vy = Math.sqrt(2 * GRAV * rise * q.d / FOC) * 1.03;
        p.vz = -0.12 * Math.abs(p.vz); p.vx *= 0.15; f.ax = 0; f.spin *= -0.3;
        play('blip');
        await flyDone(c, f);
        const gy = proj(p.x, BR, p.z).y;
        await suckIn(c, ball.x, ball.y, ball.scaleX, gy);
        await shake(c, n);
        if (ok) { await settle(c, vP); return; }
        await escape(c);
        await nextOrTired(c);
      };

      // ─────── 입력 (손가락 하나만 기억, 다른 손가락은 무시) ───────
      const toWorld = (e) => { const r = box.getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width * W, y: (e.clientY - r.top) / r.height * H }; };
      const holdAt = (x, y) => ({ x: clamp(x, 14, W - 14), y: clamp(y >= HOLD_TOP ? y : HOLD_TOP - (HOLD_TOP - y) * HOLD_GIVE, HOLD_MIN, H - 12) });
      const heldScale = (x, y) => BALL_K * ZC / (releaseAt(x, y).z + ZC);   // 손에 든 공도 같은 원근 크기
      const cancelGrab = () => {
        grab = null; curveArmed = false;
        if (phase === 'grab') { phase = 'aim'; sc.tweens.add({ targets: ball, x: HOME.x, y: HOME.y, scale: 2, duration: D(160), ease: 'Quad.easeOut' }); }
      };
      on(box, 'pointerdown', (e) => {
        if (isBtn(e.target) || done) return;
        e.preventDefault();
        if (phase === 'intro' && introSkip) { introSkip(); return; }
        if (phase !== 'aim' || grab || !ballOk()) return;
        const p = toWorld(e);
        if (Math.hypot(p.x - HOME.x, p.y - HOME.y) > 40) return;
        grab = { id: e.pointerId, y0: p.y, last: p, lastT: e.timeStamp, samples: [{ x: p.x, y: p.y, t: e.timeStamp }], spin: 0, ang: null, w: 0, still: 0, moved: T };
        try { box.setPointerCapture(e.pointerId); } catch { /* */ }
        phase = 'grab'; idleT = 0; hinted = true;
        const h0 = holdAt(p.x, p.y);
        ball.setPosition(h0.x, h0.y).setScale(heldScale(h0.x, h0.y));
        play('blip');
      });
      on(box, 'pointermove', (e) => {
        if (!grab || e.pointerId !== grab.id || phase !== 'grab') return;
        e.preventDefault();
        const evs = e.getCoalescedEvents?.() || [];
        for (const ev of (evs.length ? evs : [e])) {
          const p = toWorld(ev);
          grab.samples.push({ x: p.x, y: p.y, t: ev.timeStamp || e.timeStamp });
          // 빙글빙글 돌린 각도 합 (한 바퀴 넘으면 커브볼)
          const dx = p.x - grab.last.x, dy = p.y - grab.last.y;
          if (dx * dx + dy * dy >= 9) {
            const a = Math.atan2(dy, dx);
            const tt = ev.timeStamp || e.timeStamp;
            if (grab.ang != null) {
              let d = a - grab.ang; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2; grab.spin += d;
              const w = clamp(d / Math.max(0.004, (tt - grab.lastT) / 1000), -45, 45);     // 손가락이 도는 빠르기 (rad/초)
              grab.w += (w - grab.w) * 0.3; grab.moved = T;
            }
            grab.ang = a; grab.last = p; grab.lastT = tt;
            if (!curveArmed && Math.abs(grab.spin) >= Math.PI * 2 * 0.95) { curveArmed = grab.spin > 0 ? 'cw' : 'ccw'; play('statUp'); vibrate(12); }
          }
        }
        if (grab.samples.length > 40) grab.samples.splice(0, grab.samples.length - 40);
        const q = grab.samples[grab.samples.length - 1];
        const hq = holdAt(q.x, q.y);                                        // 공은 아래쪽에서 따라옴 (위로는 고무줄처럼 조금만)
        ball.setPosition(hq.x, hq.y).setScale(heldScale(hq.x, hq.y));
      });
      const up = (e) => {
        if (!grab || e.pointerId !== grab.id) return;
        e.preventDefault?.();
        try { box.releasePointerCapture(e.pointerId); } catch { /* */ }
        if (phase !== 'grab') { grab = null; return; }
        const p = toWorld(e);
        const now = e.timeStamp;
        grab.samples.push({ x: p.x, y: p.y, t: now });
        let rec = grab.samples.filter((s) => now - s.t <= 110);
        if (rec.length < 2) rec = grab.samples.slice(-2);
        const a = rec[0], b = rec[rec.length - 1];
        let vx, vy;
        if (rec.length >= 4 && b.t - a.t >= 24) {             // 가중 최소제곱 (끝 두 점만 보면 손 떨림에 방향이 튐)
          let sw = 0, st = 0, sx = 0, sy = 0, stt = 0, stx = 0, sty = 0;
          for (const r of rec) { const t = (r.t - b.t) / 1000, w = Math.exp(t / 0.045); sw += w; st += w * t; sx += w * r.x; sy += w * r.y; stt += w * t * t; stx += w * t * r.x; sty += w * t * r.y; }
          const den = sw * stt - st * st;
          if (den > 1e-9) { vx = (sw * stx - st * sx) / den; vy = (sw * sty - st * sy) / den; }
        }
        if (vx == null) { const dt = Math.max(16, b.t - a.t) / 1000; vx = (b.x - a.x) / dt; vy = (b.y - a.y) / dt; }
        const upTotal = grab.y0 - b.y;
        const curve = curveArmed;
        const spinW = grab.w;
        grab = null;
        const k = box.getBoundingClientRect().width / W;     // 논리 도트 → CSS px (손가락 실제 빠르기, 화면 크기와 상관없이)
        if (vy * k > -240 || upTotal < 14) { evlog.push(['cancel', Math.round(vx), Math.round(vy), Math.round(upTotal)]); cancelGrab(); return; }   // 위로 휙 아님 → 공을 손에 다시
        throwBall({ x: ball.x, y: ball.y }, vx, vy, Math.hypot(vy, 0.5 * vx) * k, curve, spinW);   // 힘은 위로 휙 한 빠르기 위주 (옆으로 도는 빠르기는 절반만)
      };
      on(box, 'pointerup', up);
      on(box, 'pointercancel', (e) => { if (grab && e.pointerId === grab.id) cancelGrab(); });
      on(box, 'lostpointercapture', (e) => { if (grab && e.pointerId === grab.id && phase === 'grab') cancelGrab(); });
      // PC: 스페이스/엔터/위 화살표 = 똑바로 던지기 (기준 힘)
      on(window, 'keydown', (e) => {
        if (done || !['Space', 'Enter', 'ArrowUp', 'NumpadEnter'].includes(e.code)) return;
        if (isBtn(document.activeElement) && e.code !== 'ArrowUp') return;
        e.preventDefault();
        if (phase === 'intro' && introSkip) { introSkip(); return; }
        if (phase !== 'aim' || !ballOk()) return;
        const cc = center();
        throwBall({ x: HOME.x, y: HOME.y }, cc.x - HOME.x, cc.y - HOME.y, S_MID, false);
      });

      // ─────── 바로 잡기 ───────
      runFn = () => {
        if (phase !== 'aim' && phase !== 'intro') return;
        const c = ctl();
        sc.tweens.killAll();
        grab = null; curveArmed = false; ringOn = false; frozen = null; B.free = false; phase = 'seq';
        result.fled = true; result.ran = true; btns.hidden = true;
        showHud(false); hint.setVisible(false); hintArrow.setVisible(false); ball.setVisible(false);
        play('select');
        say('무사히 도망쳤다!');
        (async () => { await c.wait(900); phase = 'end'; finish(true); })().catch((e) => { if (e !== CANCEL) finish(true); });
      };
      skipFn = () => {
        const c = ctl();                 // 지금 하던 연출은 모두 끊김
        speed = 0.5;
        sc.tweens.killAll();
        fly = null; bsh.clear();
        grab = null; curveArmed = false; ringOn = false; frozen = null; B.free = false; phase = 'seq';
        say(''); showHud(false); fx.clear();
        hint.setVisible(false); hintArrow.setVisible(false);
        const vP = verdict(true);
        (async () => {
          mon.setVisible(true).setPosition(SPOT_X, footY).setScale(MON_K).setAngle(0); monW.setAlpha(0);
          B.ox = 0; B.hop = 0;
          const cc = center();
          ball.setTexture('ball', 0).clearTint().setVisible(true).setAlpha(1).setAngle(0).setScale(1.4).setDepth(6).setPosition(cc.x, -20);
          await c.tw({ targets: ball, y: cc.y - bh / 2 - 10, duration: 220, ease: 'Quad.easeOut' });
          await suckIn(c, ball.x, ball.y);
          await shake(c, 1);
          await settle(c, vP);
        })().catch((e) => { if (e !== CANCEL) bail(); });
      };

      // ─────── 시작: 나타났다! ─────── (레이드 = HAFS 볼일 때만 '레이드 보스'. 야생도 공을 다 쓰면 도망가지만 레이드가 아님)
      run(async (c) => {
        // 곡이 나오고 있으면 다음 박 (야생 곡 첫 타격 전이면 그 타격) 에 나타남 — 그땐 8비트 '짠' 효과음은 안 냄 (겹치지 않게)
        const beat = bgmBeat(TRACK, 120);
        if (beat != null && beat < 2500) await new Promise((res, rej) => setTimeout(() => (c.alive() ? res() : rej(CANCEL)), beat));
        const introText = intro ? intro.replace('{n}', String(BALLS)).split('\n')[0] : style === 'hafs' ? `레이드 보스 ${josa(nm, '이', '가')} 덤벼든다!` : `야생의 ${josa(nm, '이', '가')} 나타났다!`;
        say(intro ? intro.replace('{n}', String(BALLS)) : style === 'hafs' ? `레이드 보스 ${josa(nm, '이', '가')} 덤벼든다!\n공 ${BALLS}개로 잡아 보자!` : `야생의 ${josa(nm, '이', '가')} 나타났다!`);
        monW.setAlpha(1);
        if (beat == null) play('scan');
        await c.tw({ targets: [mon, monW], scaleX: MON_K, scaleY: MON_K, duration: 320, ease: 'Back.easeOut' });
        await c.tw({ targets: monW, alpha: 0, duration: 200 });
        // 0042: 반짝이는 포켓몬 — 나타나자마자 별이 두 번 번쩍 + '반짝반짝!' (3세대처럼)
        if (shiny) {
          const cc = center();
          play('ability'); burst(cc.x, cc.y, 10);
          label('반짝반짝!', '#ffe14a', cc.x, cc.y - bh / 2 - 18, false);
          await c.wait(260);
          play('ability'); burst(cc.x + 6, cc.y - 6, 8);
          say(`${introText}\n몸이 반짝반짝 빛나고 있다!`);
        }
        resetMon(); B.free = true;
        // 1.4초 (화면을 누르면 바로)
        await new Promise((res) => {
          const t = sc.time.delayedCall(D(1400), () => { introSkip = null; res(); });
          introSkip = () => { introSkip = null; t.remove(false); res(); };
        });
        if (!c.alive()) return;
        say('');
        showHud(true);
        await newBall(c);
        ringOn = true; ringT = 0; phase = 'aim'; idleT = 0;
      });

      // 시험용 (dev 페이지·자동 시험)
      layer.__cz = {
        phase: () => phase, ring: () => ({ ...center(), R, ratio: ratio(), inner: innerR(ratio()), max: ringMax, color: ringCol }), tier, baseP, ball: () => ({ x: ball.x, y: ball.y, visible: ball.visible, scale: ball.scaleX, depth: ball.depth, angle: ball.angle, frame: ballV.frame.name }),
        ballsLeft: () => ballsLeft, balls: BALLS, style, spinW: () => (grab ? grab.w : 0), fled: () => result.fled, log: evlog, home: HOME, curve: () => curveArmed, world: { W, H }, traj: () => traj,
        freeze: (v) => { B.free = !v; if (v) { resetMon(); mon.setPosition(SPOT_X, footY).setScale(MON_K); } },   // 시험용: 포켓몬을 가운데에 세워 둠 (궤적 비교용)
      };
    }
  } catch (e) {
    console.warn('[catch] skipped:', e?.message || e);
    bail();
  }
  return out;
}
