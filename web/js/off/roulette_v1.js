// 0065 (2026-12-16): 진화의 돌 룰렛 — 진화의 돌을 없애면서 홈에서 뺌. 이 파일은 어디에서도 불러오지 않음 (실행 안 됨).
// 되살리기: 이 함수들을 app.js 로 옮기고 viewHome 의 home-trio 다음에 rouletteBox() 를 넣은 뒤, 서버 settings.roulette_enabled = true · stone_candy_mult = 0.
// (app.js 에서 쓰던 import: S, h, overlay, closeOverlay, typeText, sleep, sfx, vibrate, reducedMotion, unlockAudio, rpc, errorText, toast, sync, kv, renderTab, fmtWait)
// ───────── 진화의 돌 룰렛: every N minutes, the server picks 0/1/3/5 tickets ─────────
export const rouletteWait = (r) => Math.max(0, (r.next_at ? new Date(r.next_at) - Date.now() : 0));
export const fmtWait = (ms) => { const s = Math.ceil(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };

export function rouletteBox() {
  const r = S.snap.roulette;
  if (!r || !r.enabled || !S.snap.festival_open) return null;
  const left = Number(r.daily_max) - Number(r.used_today);
  const btn = h('button.btn.big.roulette-btn', { onclick: spinRoulette });
  const tick = () => {
    const ms = rouletteWait(r);
    btn.disabled = left <= 0 || ms > 0 || !S.online;
    btn.textContent = left <= 0 ? '오늘은 다 돌렸어요' : !S.online ? '인터넷이 필요해요'
      : ms > 0 ? `다음 룰렛까지 ${fmtWait(ms)}` : '룰렛 돌리기!';
    btn.classList.toggle('gold', !btn.disabled);
  };
  tick();
  clearInterval(S.rouletteTimer);
  S.rouletteTimer = setInterval(() => (btn.isConnected ? tick() : clearInterval(S.rouletteTimer)), 1000);
  return h('section.box.roulette', { 'aria-label': '진화의 돌 룰렛' },
    h('div.banner', h('b', '진화의 돌 룰렛'), h('span', { style: { fontSize: '13px' } }, `오늘 ${Math.max(0, left)}/${r.daily_max}번 남음`)),
    h('div.reel-row', (r.odds || []).map(([n]) => h('span.reel-cell', n ? `${n}개` : '꽝'))),
    btn,
    h('small', `${r.every_min}분마다 한 번!`));
}

export async function spinRoulette() {
  unlockAudio();
  if (S.spinning) return;
  S.spinning = true;
  let res;
  try {
    res = await rpc('spin_roulette', {}, { retries: 0 });
  } catch (e) { S.spinning = false; sfx.error(); toast(errorText(e.message)); sync({ force: true }); return; }
  if (!S.snap) { S.spinning = false; return; }   // 돌리는 사이 로그아웃
  S.snap.roulette = res.roulette;
  S.snap.profile = { ...S.snap.profile, evo_tickets: res.evo_tickets, titles: res.titles || S.snap.profile.titles };
  await kv.set('snap', S.snap);
  // the prize is already decided; the reel runs a fixed time so the wait never hints at the result
  const vals = (res.roulette.odds || []).map(([n]) => n);
  const cells = vals.map((n) => h('span.reel-cell', n ? `${n}개` : '꽝'));
  const text = h('div.box.textbox');
  overlay(h('div.stage', h('div.scene', h('div.reel-row.big', cells)), text), 'full');
  text.textContent = '룰렛이 돌아간다…!';
  const ov = S.overlay;                  // 도는 동안 다른 창이 덮어써도 (S.overlay = null) 이 창만 만짐 → S.spinning 이 풀리지 않는 일 없게
  ov.dataset.locked = '1';
  const target = Math.max(0, vals.indexOf(res.prize));
  let i = 0;
  if (!reducedMotion()) {
    const steps = vals.length * 4 + ((target - (vals.length * 4) % vals.length) + vals.length) % vals.length;
    for (let k = 0; k <= steps; k++) {
      i = k % vals.length;
      cells.forEach((c, j) => c.classList.toggle('on', j === i));
      sfx.evoTick();
      await sleep(70 + Math.pow(k / steps, 3) * 380);     // slows down towards the end
    }
  }
  cells.forEach((c, j) => c.classList.toggle('on', j === target));
  if (res.jackpot) {                     // 이스터에그 5: 아주 드물게 꽝 대신 777
    await sleep(reducedMotion() ? 0 : 500);
    cells[target].textContent = '777';
    cells[target].classList.add('jackpot');
    ov.querySelector('.scene')?.classList.add('golden');
    sfx.catch(); vibrate([70, 50, 70, 50, 70, 50, 200]);
    await typeText(text, '7 7 7 !!! 럭키 세븐!\n아주 드문 행운이에요. 칭호 「럭키 세븐」을 얻었다!');
  } else {
    if (res.prize > 0) { sfx.correct(); vibrate([40, 30, 80]); } else sfx.fail();
    await typeText(text, res.prize > 0 ? `진화의 돌 ${res.prize}개를 받았다! (지금 ${res.evo_tickets}개)` : `꽝…! ${res.roulette.every_min}분 뒤에 다시 도전해요.`);
  }
  ov.dataset.locked = '0';
  text.append(h('button.btn.big.primary', { style: { marginTop: '10px' }, onclick: () => closeOverlay() }, '확인'));
  S.spinning = false;
  renderTab();
}

