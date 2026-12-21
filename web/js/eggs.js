// 알 (0027): 걸음 세기 + 가방 '알' 주머니 + 부화 장면 · 도전과제
// 걸음: 웹앱은 폰의 걸음 수를 못 읽어서, 앱이 열려 있고 화면이 켜져 있을 때 움직임 센서(devicemotion)로 셈.
//   규칙적인 걸음이 4번 이어져야 세기 시작 (흔들기·톡 치기는 안 셈). 30초마다 서버로 (서버가 1분 200걸음·하루 3만 걸음으로 자름).
//   새 장소 QR 을 찍으면 서버가 부화기 알에 +300걸음 (bag_state 기록 _egg_steps 로 알림).
import { rpc, errorText } from './sb.js';
import { spriteCanvas } from './sprites.js';
import { sfx } from './sfx.js';
import { h, josa, toast, pix, sleep, reducedMotion } from './ui.js';
import { S, candyPer, speciesOf, vibrate } from './state.js';
import { overlay, sheet, closeOverlay, sync, renderTab } from './app.js';
import { moveOf } from './battle.js';

export const TIER = { green: '초록 점박이 알', yellow: '노랑 점박이 알', purple: '보라 점박이 알' };
const TIER_I = { green: 0, yellow: 1, purple: 2 };
const TIER_NOTE = { green: '흔한 포켓몬 · 레벨 +3 · 반짝 1/256', yellow: '희귀 포켓몬 · 알 기술 · 반짝 1/128', purple: '가끔 전설! · 알 기술 + 지닌 물건 · 반짝 1/64' };

// web/img/eggs.png 칸 (32×40): 알 3 · 금 간 알 3 · 부화기 속 알 3 · 빈 부화기 (tools/draw_fx.py EGG_CELLS 와 같은 순서)
export function eggImg(kind, tier, k = 2) {
  const i = kind === 'empty' ? 9 : { egg: 0, crack: 3, inc: 6 }[kind] + TIER_I[tier];
  return h('i.egg-img', { 'aria-hidden': 'true', style: { width: `${32 * k}px`, height: `${40 * k}px`, backgroundSize: `${320 * k}px ${40 * k}px`, backgroundPosition: `-${i * 32 * k}px 0` } });
}

export async function loadEggs() {
  S.eggs = await rpc('egg_state', {}, { retries: 0 });
  return S.eggs;
}

// ───────────── 걸음 세기 ─────────────
const ST = { on: false, alive: 0, pending: 0, base: null, smooth: null, up: false, lastPeak: 0, streak: 0, timer: 0, sending: false };
const stepsOff = () => { try { return localStorage.getItem('stepsOff') === '1'; } catch { return false; } };
const needsAsk = () => typeof window.DeviceMotionEvent?.requestPermission === 'function';   // iPhone: 탭 안에서 허락을 받아야 함
export const stepsLive = () => ST.on && performance.now() - ST.alive < 5000;
// 걸음 세기가 정말 켜져 있음 (아이폰은 허락을 받아 센서 값이 들어올 때만) — 알 주머니의 '켜짐/꺼짐' 과 화면 켜 두기가 같은 기준을 씀
const stepsActive = () => ST.on && (stepsLive() || !needsAsk());

function onMotion(e) {
  if (document.hidden) return;
  const a = e.accelerationIncludingGravity;
  if (!a || a.x == null) return;
  ST.alive = performance.now();
  const mag = Math.hypot(a.x, a.y, a.z);
  ST.base = ST.base == null ? mag : ST.base * 0.98 + mag * 0.02;        // 천천히 따라가는 평균 (중력)
  ST.smooth = ST.smooth == null ? mag : ST.smooth * 0.75 + mag * 0.25;   // 빠른 떨림은 걸러냄
  const dv = ST.smooth - ST.base;
  if (!ST.up && dv > 1.1) {
    ST.up = true;
    const now = performance.now(); const gap = now - ST.lastPeak; ST.lastPeak = now;
    if (gap < 260 || gap > 2000) { ST.streak = 1; return; }               // 너무 빠름(흔들기) · 너무 느림 = 다시 처음부터
    ST.streak += 1;
    if (ST.streak === 4) ST.pending += 4;                                  // 규칙적인 걸음 4번째에 앞의 것까지 한꺼번에
    else if (ST.streak > 4) ST.pending += 1;
  } else if (ST.up && dv < 0.3) ST.up = false;
}

async function flushSteps() {
  if (ST.sending || ST.pending < 1 || !S.online) return;
  const n = Math.min(ST.pending, 5000); ST.pending -= n; ST.sending = true;
  try {
    const before = new Set((S.eggs?.eggs || []).filter((x) => x.slot && x.steps >= x.need).map((x) => x.id));
    S.eggs = await rpc('egg_add_steps', { p_steps: n }, { retries: 0 });
    const fresh = (S.eggs.ready || []).filter((id) => !before.has(id));
    if (fresh.length) { sfx.correct(); toast('알이 꿈틀꿈틀! 가방 → 알에서 부화시켜 줘요.', 4500); }
    // 걸음마다 야생 포켓몬 (0032): 서버가 만든 만남을 바로 홈에 보여 줌
    if (Array.isArray(S.eggs.encounters) && S.snap) {
      S.snap.encounters = S.eggs.encounters;
      if (S.eggs.wild_new > 0) { sfx.catch(); vibrate([40, 30, 80]); toast('앗! 야생 포켓몬이 나타났다! 홈에서 잡아 보세요.', 5000); if (S.tab === 'home' && !S.overlay) renderTab(); }
    }
    document.querySelector('.overlay')?.redraw?.();
  } catch (e) { if (e.offline || e.message === 'OFFLINE') ST.pending += n; }
  finally { ST.sending = false; }
}

function attach() {
  if (ST.on) return;
  ST.on = true;
  window.addEventListener('devicemotion', onMotion);
  ST.timer = setInterval(flushSteps, 30_000);
  document.addEventListener('visibilitychange', () => { if (document.hidden) flushSteps(); });
}

// 앱이 뜰 때: 안드로이드는 바로 켬. 아이폰은 전에 허락했으면 이벤트가 오고, 아니면 알 주머니에 '켜기' 단추
export function startSteps() {
  if (!('DeviceMotionEvent' in window) || stepsOff()) return;
  attach();
}
export async function enableSteps() {
  if (!('DeviceMotionEvent' in window)) { toast('이 기기는 걸음을 셀 수 없어요. 새 장소 QR 을 찍으면 알이 자라요.'); return false; }
  if (needsAsk()) {
    try { if (await window.DeviceMotionEvent.requestPermission() !== 'granted') { toast('걸음을 세려면 "동작 및 방향" 접근을 허용해 주세요.', 4000); return false; } }
    catch { toast('설정 → Safari → "동작 및 방향 접근" 을 켜 주세요.', 4000); return false; }
  }
  try { localStorage.removeItem('stepsOff'); } catch { /* */ }
  attach();
  return true;
}
function disableSteps() {
  flushSteps();
  window.removeEventListener('devicemotion', onMotion); clearInterval(ST.timer); ST.on = false;
  try { localStorage.setItem('stepsOff', '1'); } catch { /* */ }
}

// ───────────── 화면 켜 두기 (Screen Wake Lock) ─────────────
// 웹앱은 화면이 꺼지면 걸음을 못 셈 → 알 주머니를 보는 동안 (걸음 세기가 켜져 있으면) 화면이 꺼지지 않게 잡아 둠.
//   다른 탭·앱으로 가면 브라우저가 풀어 버리므로 돌아올 때 (visibilitychange) 다시 잡고, 알 주머니를 떠나면 놓음. 지원 안 하는 기기는 그냥 넘어감.
const WL = { lock: null, asking: false, el: null, timer: 0, hooked: false };
export const canKeepAwake = () => typeof navigator !== 'undefined' && !!navigator.wakeLock?.request;
const awakeOff = () => { try { return localStorage.getItem('stepsAwakeOff') === '1'; } catch { return false; } };
const wantAwake = () => canKeepAwake() && !awakeOff() && stepsActive() && !document.hidden && !!WL.el?.isConnected;

async function syncAwake() {
  if (WL.el && !WL.el.isConnected) { WL.el = null; clearInterval(WL.timer); WL.timer = 0; }
  if (wantAwake()) {
    if (WL.lock || WL.asking) return;
    WL.asking = true;
    try {
      const lock = await navigator.wakeLock.request('screen');
      if (!wantAwake()) { lock.release().catch(() => {}); return; }       // 기다리는 사이에 알 주머니를 떠남
      WL.lock = lock;
      lock.addEventListener?.('release', () => { if (WL.lock === lock) WL.lock = null; });
    } catch { /* 배터리 절약 모드 · 권한 없음 → 화면은 평소처럼 꺼짐 */ }
    finally { WL.asking = false; }
  } else if (WL.lock) {
    const lock = WL.lock; WL.lock = null;
    lock.release().catch(() => {});
  }
}
function watchAwake(el) {
  WL.el = el;
  if (!WL.hooked) { WL.hooked = true; document.addEventListener('visibilitychange', syncAwake); }
  if (!WL.timer) WL.timer = setInterval(syncAwake, 1500);              // 알 주머니가 화면에서 빠지면 (다른 주머니 · 가방 닫기) 놓기
  setTimeout(syncAwake, 0);                                              // eggPocket 이 만든 줄이 화면에 붙은 다음에
}

// ───────────── 가방 '알' 주머니 ─────────────
export function eggPocket(redraw) {
  const E = S.eggs;
  if (!E) return [h('p.muted', '알 정보를 불러오는 중…')];
  const eggs = E.eggs || [];
  const inc = Array.from({ length: E.incubators || 3 }, (_, i) => eggs.find((x) => x.slot === i + 1));
  const wait = eggs.filter((x) => !x.slot);
  const live = stepsLive();
  const stepRow = h('div.egg-steps',
    h('span', h('b', live ? '걸음 세는 중' : ST.on && !needsAsk() ? '걸음 세기 켜짐' : '걸음 세기 꺼짐'), h('br'),
      h('small', `오늘 ${Number(E.steps_today || 0).toLocaleString()}걸음 · 모두 ${Number(E.steps_total || 0).toLocaleString()}걸음`), h('br'),
      h('small.muted', '걸으면 알이 자라고, 가끔 야생 포켓몬도 나타나요!')),
    ST.on && (live || !needsAsk())
      ? h('button.btn.small', { onclick: () => { disableSteps(); redraw(); } }, '끄기')
      : h('button.btn.small.primary', { onclick: async () => { if (await enableSteps()) { toast('걸음을 세기 시작해요. 앱을 켜 둔 채로 걸어요!'); setTimeout(redraw, 1500); } } }, '켜기'));
  const slotCard = (x, i) => {
    if (!x) return h('div.egg-slot.empty', eggImg('empty', null), h('small', `부화기 ${i + 1}`), h('small.muted', '비어 있어요'));
    const ready = x.steps >= x.need;
    return h(`div.egg-slot${ready ? '.ready' : ''}`,
      ready ? h('span.egg-wobble', eggImg('crack', x.tier)) : eggImg('inc', x.tier),
      h('span.egg-bar', h('i', { style: { width: `${Math.min(100, (x.steps / x.need) * 100)}%` } })),
      h('small', `${x.steps.toLocaleString()} / ${x.need.toLocaleString()}`),
      ready ? h('button.btn.small.gold', { onclick: () => hatch(x, redraw) }, '부화!') : h('small.muted', '걸음'));
  };
  const awake = canKeepAwake()
    ? h('label.egg-awake',
      h('input', { type: 'checkbox', checked: !awakeOff(), onchange: (e) => {
        try { if (e.target.checked) localStorage.removeItem('stepsAwakeOff'); else localStorage.setItem('stepsAwakeOff', '1'); } catch { /* */ }
        syncAwake(); redraw();
      } }),
      h('span', h('b', '화면 켜 두기'), h('small.muted', ' · 이 화면을 보는 동안')))
    : null;
  const notice = h('div.egg-notice',
    h('b', '걸음은 앱을 켜 둔 동안만 세져요.'), ' ',
    canKeepAwake() && stepsActive() && !awakeOff() ? '화면이 꺼지지 않게 해 둘게요.' : '화면이 꺼지면 걸음도 멈춰요.',
    awake);
  watchAwake(stepRow);
  return [
    stepRow,
    notice,
    h('small.muted.egg-note', '새 장소 QR 을 찍으면 부화기 알이 ', h('b', `+${E.qr_bonus || 300}걸음`), '!'),
    h('div.egg-head', h('b', '부화기'), h('small', eggs.length > (E.hold_max || 9) ? `알 ${eggs.length}개 (도전과제 알 포함)` : `알 ${eggs.length} / ${E.hold_max || 9}`)),
    h('div.egg-incs', inc.map(slotCard)),
    h('div.egg-head', h('b', '기다리는 알'), h('small.muted', wait.length ? '누르면 부화기에 넣어요' : '')),
    wait.length ? h('div.egg-wait', wait.map((x) => h('button.egg-cell', { onclick: () => incubate(x, redraw) },
      eggImg('egg', x.tier, 1.5), h('small', TIER[x.tier].replace(' 점박이 알', '')), h('small.muted.nw', `${x.need.toLocaleString()}걸음`))))
      : h('p.muted', '알이 없어요. 새 장소 QR · 레이드 승리 · 도전과제에서 받아요.'),
    h('div.egg-legend', ['green', 'yellow', 'purple'].map((t) => h('div', eggImg('egg', t, 1), h('span', h('b', TIER[t]), h('br'), h('small', `${(E.need?.[t] || 0).toLocaleString()}걸음 · ${TIER_NOTE[t]}`))))),
  ];
}

async function incubate(x, redraw) {
  sfx.blip();
  if ((S.eggs.eggs || []).filter((e) => e.slot).length >= (S.eggs.incubators || 3)) return toast('부화기가 꽉 찼어요. 먼저 부화시켜요!');
  try { S.eggs = await rpc('egg_incubate', { p_egg: x.id }, { retries: 0 }); toast(`${josa(TIER[x.tier], '을', '를')} 부화기에 넣었다!`); redraw(); }
  catch (e) { toast(errorText(e.message)); }
}

// ───────────── 부화 장면 ─────────────
async function hatch(x, redraw) {
  let res;
  try { res = await rpc('egg_hatch', { p_egg: x.id }, { retries: 0 }); } catch (e) { return toast(errorText(e.message)); }
  if (res.eggs) S.eggs = res.eggs;
  const sp = speciesOf(res.species_id);
  const stageEl = h('div.hatch-stage', h('span.hatch-egg', eggImg('crack', res.tier, 4)));
  const text = h('p.hatch-text', '어라…?');
  const btns = h('div.hatch-btns');
  overlay(h('div.hatch-screen', h('div.hatch-sky'), stageEl, h('div.textbox.hatch-box', text, btns)), 'full');
  sfx.blip();
  const slow = !reducedMotion();
  if (slow) { for (let i = 0; i < 3; i++) { stageEl.firstChild.classList.add('shake'); sfx.blip(); await sleep(520); stageEl.firstChild.classList.remove('shake'); await sleep(260); } }
  stageEl.classList.add('flash'); sfx.catch(); await sleep(slow ? 450 : 50);
  stageEl.replaceChildren(h(`span.hatch-mon${res.shiny ? '.shiny' : ''}`, spriteCanvas(res.species_id, 160, res.shiny ? 'shiny' : 'normal'),
    res.shiny && [1, 2, 3].map((i) => h(`i.hatch-spark.s${i}`, pix('spark', 'l')))));
  stageEl.classList.remove('flash');
  const lines = [`알에서 ${josa(sp?.name || '포켓몬', '이', '가')} 태어났다!`];
  lines.push(res.new ? '새 포켓몬! 도감에 올랐다.' : `같은 포켓몬이 한 마리 더! (Lv.${res.level}${res.box ? ` · BOX ${res.box}` : ''})`);
  if (res.shiny) lines.push(res.shiny_new ? '반짝이는 색이다! (가방에서 색을 바꿀 수 있어요)' : '반짝이는 색이다!');
  if (res.egg_move) lines.push(`알 기술 ${josa(moveOf(res.egg_move)?.name || '기술', '을', '를')} 알고 있다!`);
  if (res.held) {
    const { itemOf } = await import('./bag.js');
    lines.push(`${josa(itemOf(res.held)?.name || '물건', '을', '를')} ${res.held_to === 'held' ? '지니고' : '가방에 넣어 두고'} 있었다!`);
  }
  if (res.bonus_ticket) lines.push('이상한사탕도 받았다!');
  text.textContent = lines.join('\n');
  btns.replaceChildren(
    h('button.btn.primary', { onclick: async () => { closeOverlay(); const { openMon, loadBag } = await import('./bag.js'); await loadBag({ notify: false }).catch(() => {}); openMon(res.mon); } }, '포켓몬 보기'),
    h('button.btn', { onclick: () => { closeOverlay(); redraw?.(); } }, '닫기'));
  sync().catch(() => {});
  import('./bag.js').then(({ loadBag }) => loadBag({ notify: false })).catch(() => {});
}

// ───────────── 도전과제 ─────────────
// 95개 → 묶음(종류) 제목 + 걸러 보기 (받기 / 진행 중 / 완료 / 전체) + 모두 받기
// 물건 이름은 서버 목록(items, 0032 = 실제 포켓몬 물건)에서
const itemName = (k) => (S.catalog?.items || []).find((x) => x.key === k)?.name || '물건';
const rewardText = (r) => (r?.egg ? TIER[r.egg] : r?.item ? `${itemName(r.item)} ×${r.n || 1}` : r?.evo ? `이상한사탕 ×${r.evo * candyPer()}` : '');
const rewardIcon = (r) => (r?.egg ? eggImg('egg', r.egg, 0.8) : r?.evo ? pix('ticket', 'l') : pix('gift', 'l'));
const GROUPS = [['도감', ['dex']], ['장소 · QR', ['places', 'scans', 'days']], ['배틀', ['wins']], ['레이드', ['raids']],
  ['알 · 걸음', ['eggsgot', 'hatch', 'purplehatch', 'steps']], ['포켓몬 키우기', ['shiny', 'evolves', 'stage3', 'rare', 'legend', 'maxlv', 'types', 'learned', 'held']],
  ['룰렛', ['spins']], ['미니게임', ['games', 'mgplays', 'surf', 'dodge', 'land', 'cross']], ['비밀', ['secrets']]];
// 0065: 룰렛은 없앰 · 레이드가 꺼져 있으면 → 할 수 없는 도전과제는 목록에서 뺌 (이미 받은 것은 남김)
const achOn = (L) => (Array.isArray(L) ? L.filter((a) => a.claimed || !(a.kind === 'spins' || (a.kind === 'raids' && S.snap?.rules?.raid_enabled === false))) : L);
const groupOf = (kind) => GROUPS.find(([, ks]) => ks.includes(kind))?.[0] || '기타';
const ready = (a) => a.done && !a.claimed;

export async function loadAchievements() {
  S.ach = achOn(await rpc('achievements', {}, { retries: 0 }));
  return S.ach;
}

export async function openAchievements() {
  sfx.select();
  if (!S.online) return toast('도전과제는 인터넷이 필요해요.');
  try { await loadAchievements(); } catch (e) { return toast(errorText(e.message)); }
  let filter = (S.ach || []).some(ready) ? 'ready' : 'todo';
  const body = h('div.ach-list');
  const head = h('div.ach-head');
  const tabs = h('div.seg.ach-tabs', { role: 'group', 'aria-label': '도전과제 걸러 보기' });
  const allBtn = h('button.btn.gold.ach-all');
  const draw = () => {
    const L = S.ach || [];
    const n = { ready: L.filter(ready).length, todo: L.filter((a) => !a.done).length, done: L.filter((a) => a.claimed).length, all: L.length };
    if (filter === 'ready' && !n.ready) filter = 'todo';
    head.replaceChildren(h('b', pix('gold', 'l'), ' 도전과제'), h('span.chip', `${n.done} / ${n.all} 완료`));
    tabs.replaceChildren(...[['ready', '받기'], ['todo', '진행 중'], ['done', '완료'], ['all', '전체']].map(([k, t]) =>
      h('button', { 'aria-pressed': String(filter === k), onclick: () => { sfx.blip(); filter = k; draw(); body.scrollTop = 0; } }, h('span', t), h('small', String(n[k])))));
    allBtn.hidden = n.ready < 2;
    allBtn.textContent = `보상 ${n.ready}개 모두 받기`;
    const shown = L.filter((a) => (filter === 'ready' ? ready(a) : filter === 'todo' ? !a.done : filter === 'done' ? a.claimed : true));
    // 진행 중은 거의 다 된 것부터
    if (filter === 'todo') shown.sort((a, b) => b.progress / b.target - a.progress / a.target);
    const rows = [];
    if (filter === 'todo') rows.push(...shown.map(row));
    else for (const [g] of [...GROUPS, ['기타']]) {
      const inG = shown.filter((a) => groupOf(a.kind) === g);
      if (inG.length) rows.push(h('div.ach-group', g, h('small', ` ${inG.filter((a) => a.claimed).length}/${L.filter((a) => groupOf(a.kind) === g).length}`)), ...inG.map(row));
    }
    body.replaceChildren(...(rows.length ? rows : [h('p.muted', { style: { textAlign: 'center' } }, filter === 'done' ? '아직 받은 보상이 없어요.' : '여기에 보일 도전과제가 없어요.')]));
  };
  const row = (a) => {
    const pct = Math.min(100, (a.progress / a.target) * 100);
    return h(`div.ach-row${a.claimed ? '.claimed' : a.done ? '.done' : ''}`,
      h('span.ach-ico', rewardIcon(a.reward)),
      h('span.ach-main', h('b', a.title), h('small', a.desc),
        h('span.ach-bar', h('i', { style: { width: `${pct}%` } })),
        h('small.muted', `${Math.min(a.progress, a.target).toLocaleString()} / ${a.target.toLocaleString()} · `, h('span.nw', `보상 ${rewardText(a.reward)}`))),
      a.claimed ? h('span.chip.ach-ok', '받음') : a.done
        ? h('button.btn.small.gold', { onclick: (e) => claim(a, e.currentTarget, draw) }, '받기')
        : null);
  };
  allBtn.onclick = async () => {
    allBtn.disabled = true; let got = 0;
    for (const a of (S.ach || []).filter(ready)) {
      try {
        const r = await rpc('claim_achievement', { p_key: a.key }, { retries: 0 });
        S.ach = achOn(r.list) || S.ach; got += 1;
        if (r.evo_tickets != null && S.snap?.profile) S.snap.profile.evo_tickets = r.evo_tickets;
      } catch (e) { if (e.message === 'EGG_FULL') { toast('알 주머니가 꽉 찼어요 (9개). 알 보상은 부화시킨 뒤에 받아요.', 4000); continue; } toast(errorText(e.message)); break; }
    }
    if (got) { sfx.correct(); toast(`보상 ${got}개를 받았어요!`, 3000); loadEggs().catch(() => {}); }
    allBtn.disabled = false; draw();
    if (S.tab === 'home') renderTab();
  };
  draw();
  sheet([h('div.grab'), head, tabs, allBtn, h('small.muted', '조건을 채우면 "받기"를 눌러 보상을 받아요. 알은 가방 → 알에 들어가요.'), body,
    h('button.btn', { onclick: () => closeOverlay() }, '닫기')]);
}

async function claim(a, btn, draw) {
  btn.disabled = true;
  try {
    const r = await rpc('claim_achievement', { p_key: a.key }, { retries: 0 });
    S.ach = achOn(r.list) || S.ach;
    sfx.correct();
    toast(`${a.title} 완료! ${rewardText(r.reward)} 받았다!${r.egg ? ' (가방 → 알)' : ''}`, 4000);
    if (r.egg) loadEggs().catch(() => {});
    if (r.evo_tickets != null && S.snap?.profile) S.snap.profile.evo_tickets = r.evo_tickets;
    draw();
    if (S.tab === 'home') renderTab();
  } catch (e) { btn.disabled = false; toast(errorText(e.message)); }
}
