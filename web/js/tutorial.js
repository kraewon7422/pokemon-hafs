// 따라 하는 튜토리얼 (v76): 한 번에 한 곳만 밝히고 나머지는 어둡게. 학생이 밝은 곳을 직접 눌러야 다음으로.
// 서버에는 아무것도 보내지 않는다: 연습 QR 은 가짜 화면, 연습 잡기는 잡기 장면만 (결과는 버림).
// 처음 한 번 (기기마다 'tut2'), 설정 → '게임 방법 다시 보기' 로 언제든 다시.
import { h, pix, sleep, reducedMotion } from './ui.js';
import { S, app, formKind, isWithdrawn, lineOf, qrWhenAt } from './state.js';
import { sfx, unlockAudio } from './sfx.js';
import { portraitURL, spriteCanvas } from './sprites.js';
import { raidOn, go } from './app.js';

const KEY = 'tut2';
export const tutorialSeen = () => { try { return localStorage.getItem(KEY) === '1'; } catch { return true; } };
const markSeen = () => { try { localStorage.setItem(KEY, '1'); localStorage.setItem('onboarded', '1'); } catch { /* 저장 못 함 */ } };

// 0066: 기능 스위치 (운영자 축제 운영 탭) — 튜토리얼은 켜진 것만, 나중에 켜진 것은 "새로 열렸어요!"
const FKEY = 'tutFeat';
const rulesNow = () => S.snap?.rules || {};
export const features = () => ({ qr: rulesNow().qr_open !== false, mini: rulesNow().minigame_enabled !== false, raid: raidOn() });
const whenAt = () => qrWhenAt() || '곧';
const readFeatures = () => { try { return JSON.parse(localStorage.getItem(FKEY) || 'null'); } catch { return null; } };
const markFeatures = (F) => {
  const had = readFeatures() || {};
  const next = Object.fromEntries(Object.keys(F).map((k) => [k, !!(F[k] || had[k])]));
  try { localStorage.setItem(FKEY, JSON.stringify(next)); } catch { /* 저장 못 함 */ }
};
// 튜토리얼을 이미 본 학생: 그 뒤 새로 켜진 기능 목록 (처음이면 지금 켜진 것을 본 것으로 적고 빈 목록)
export function newFeatures() {
  if (!S.snap?.rules) return [];
  const F = features(); const had = readFeatures();
  if (!had) { markFeatures(F); return []; }
  return Object.keys(F).filter((k) => F[k] && !had[k]);
}
export async function maybeNews() {
  if (running || !tutorialSeen()) return;
  const list = newFeatures();
  if (!list.length) return;
  running = true;
  try {
    for (let k = 0; k < 600; k++) {
      if (document.querySelector('nav.tabs') && !S.overlay && !document.querySelector('.cz-layer')) break;
      await sleep(500);
    }
    if (S.overlay || !document.querySelector('nav.tabs')) return;
    const t = new Tour({ canSkip: true });
    try { await t.news(list); } finally { t.destroy(); markFeatures(features()); if (S.tab !== 'home') go('home', { push: false }); }
  } finally { running = false; }
}

let running = false;
export const tutorialRunning = () => running;

// 얼굴 그림이 있는 선생님 포켓몬 (동의 철회 · 숨긴 것 빼고). 없으면 (오프라인 등) 선생님 폼 아무거나
function teacherSpecies() {
  const sp = (S.catalog?.species || []).filter((s) => {
    const l = lineOf(s.line_id);
    return l && formKind(s.line_id) === 'teacher' && l.active !== false && !isWithdrawn(s.line_id);
  });
  const withFace = sp.filter((s) => portraitURL(s.id));
  return withFace.length ? withFace : sp;
}
const shuffle = (a) => { const b = [...a]; for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
const pic = (sp, size) => {
  const url = portraitURL(sp.id);
  if (!url) return spriteCanvas(sp.id, size);
  const img = h('img.tut-face', { src: url, alt: '', width: size, height: size, decoding: 'async', draggable: false });
  img.onerror = () => img.replaceWith(spriteCanvas(sp.id, size));
  return img;
};

export async function startTutorial() {
  if (running) return;
  running = true;
  try {
    // 화면이 다 그려지고, 다른 창 (반 정하기 · 알림 · 잡기) 이 닫힐 때까지 기다림 (최대 5분)
    for (let i = 0; i < 600; i++) {   // 최대 5분 (다른 창이 닫히면 바로)
      if (document.querySelector('nav.tabs') && !S.overlay && !document.querySelector('.cz-layer')) break;
      await sleep(500);
    }
    if (S.overlay) return;   // 아직 다른 창: 다음 로그인 때 다시 (본 것으로 적지 않음)
    if (!document.querySelector('nav.tabs')) return;
    const t = new Tour({ canSkip: tutorialSeen() });   // 처음 볼 때는 건너뛰기 없음 (습관처럼 넘기지 않게), 다시 보기에서만
    try { await t.play(); } finally { t.destroy(); }
  } finally { running = false; }
}

class Tour {
  constructor({ canSkip = true } = {}) {
    this.skipped = false;
    this.canSkip = canSkip;
    this.hole = h('button.tut-hole', { type: 'button' });
    this.text = h('p.tut-text', { 'aria-live': 'polite' });
    this.step = h('span.tut-step');
    this.skipBtn = this.skipButton();
    this.bubble = h('div.tut-bubble', this.text, h('div.tut-foot', this.step, this.skipBtn));
    this.panel = h('div.tut-panel');
    this.root = h('div.tut', { role: 'dialog', 'aria-modal': 'true', 'aria-label': '게임 방법 따라 하기' }, this.hole, this.bubble, this.panel);
    this.root.addEventListener('click', (e) => { if (e.target === this.root) this.nudge(); });
    this.onKey = (e) => { if (e.key === 'Escape' && this.canSkip && !this.root.hidden) this.skip(); };
    document.addEventListener('keydown', this.onKey);
    document.body.append(this.root);
    this.page = app();
    if (this.page) this.page.inert = true;   // 키보드로 뒤쪽 화면을 누르지 못하게 (밝힌 곳은 .tut-hole 이 대신 받음)
    requestAnimationFrame(() => this.root.classList.add('on'));
    this.sel = null;
    // 튜토리얼 도중 다른 창 (알림 · 해금 축하 · 야생 포켓몬 등) 이 열리면: 잠깐 숨었다가 그 창을 닫으면 이어서
    this.loop = () => {
      const paused = !!S.overlay && !this.inCatch;
      this.root.classList.toggle('paused', paused);
      if (!paused) this.place();
      this.raf = requestAnimationFrame(this.loop);
    };
    this.raf = requestAnimationFrame(this.loop);
    this.wake = null;   // 지금 단계를 끝내는 함수 (건너뛰기 = 모두 끝)
  }
  destroy() {
    cancelAnimationFrame(this.raf);
    document.removeEventListener('keydown', this.onKey);
    document.querySelectorAll('.tut-fake').forEach((e) => e.remove());
    if (this.page) this.page.inert = false;
    this.root.remove();
  }
  skipButton() { return this.canSkip ? h('button.tut-skip', { type: 'button', onclick: () => this.skip() }, '건너뛰기') : null; }
  skip() {
    if (!this.canSkip) return;
    sfx.blip();
    this.skipped = true;
    markSeen();
    this.wake?.();
  }
  // 어두운 곳을 누르면: 밝은 곳을 한 번 깜빡여서 알려 줌
  nudge() {
    if (!this.sel) return;
    this.hole.classList.remove('nudge'); void this.hole.offsetWidth; this.hole.classList.add('nudge');
  }
  // 밝힐 곳 + 말풍선 자리 (매 프레임: 화면이 다시 그려지거나 스크롤돼도 따라감)
  place() {
    if (!this.sel) return;
    const el = document.querySelector(this.sel);
    if (!el) return;
    const r = outerRect(el);
    const pad = 6;
    const vw = window.innerWidth; const vh = window.innerHeight;
    // 화면 밖으로 나가지 않게 (맨 오른쪽 탭 · 맨 아래 탭)
    const hl = Math.max(2, r.left - pad); const ht = Math.max(2, r.top - pad);
    const hr = Math.min(window.innerWidth - 2, r.right + pad); const hb = Math.min(window.innerHeight - 2, r.bottom + pad);
    Object.assign(this.hole.style, { left: `${hl}px`, top: `${ht}px`, width: `${hr - hl}px`, height: `${hb - ht}px` });
    const bw = Math.min(340, vw - 24);
    const bh = this.bubble.offsetHeight || 90;
    const cx = r.left + r.width / 2;
    const left = Math.max(12, Math.min(vw - bw - 12, cx - bw / 2));
    const below = r.top + r.height / 2 < vh / 2;
    const top = below ? Math.min(vh - bh - 12, r.bottom + pad + 14) : Math.max(12, r.top - pad - 14 - bh);
    Object.assign(this.bubble.style, { left: `${left}px`, top: `${top}px`, width: `${bw}px` });
    this.bubble.style.setProperty('--ax', `${Math.max(18, Math.min(bw - 18, cx - left))}px`);
    this.bubble.dataset.side = below ? 'below' : 'above';
  }
  // 한 곳을 밝히고 그곳을 누를 때까지 기다림. 그 곳이 없으면 (화면이 다름) 이 단계만 건너뜀. false = 건너뛰기 눌림 (끝)
  async spot(sel, text, n, { scroll = false } = {}) {
    if (this.skipped) return false;
    let el = document.querySelector(sel);
    for (let i = 0; !el && i < 10; i++) { await sleep(200); el = document.querySelector(sel); }
    if (!el) return true;
    if (scroll) { el.scrollIntoView({ block: 'center', behavior: reducedMotion() ? 'auto' : 'smooth' }); await sleep(reducedMotion() ? 50 : 400); }
    this.panel.replaceChildren(); this.panel.hidden = true;
    this.text.replaceChildren(...[].concat(text));
    this.step.textContent = n;
    const first = !this.root.classList.contains('was-spot');
    if (first) this.hole.style.transition = 'none';
    this.sel = sel;
    this.root.classList.add('spot', 'was-spot');
    this.hole.setAttribute('aria-label', `${el.getAttribute('aria-label') || el.textContent.trim().slice(0, 20) || '여기'} 누르기`);
    this.place();
    if (first) requestAnimationFrame(() => requestAnimationFrame(() => { this.hole.style.transition = ''; }));
    setTimeout(() => this.hole.focus({ preventScroll: true }), 50);
    await new Promise((res) => { this.wake = res; this.hole.onclick = () => { sfx.select(); res(); }; });
    this.hole.onclick = null; this.wake = null; this.sel = null;
    this.root.classList.remove('spot');
    return !this.skipped;
  }
  // 가운데 카드 (밝힐 곳 없음): 버튼을 누르면 그 값
  async card(kids, buttons, n = '') {
    if (this.skipped) return null;
    this.sel = null;
    this.root.classList.remove('spot');
    const btns = h('div.tut-card-btns');
    const card = h('div.tut-card', ...kids, btns, h('div.tut-foot', h('span.tut-step', n), this.skipButton()));
    this.panel.replaceChildren(card); this.panel.hidden = false;
    const v = await new Promise((res) => {
      this.wake = () => res(null);
      btns.replaceChildren(...buttons.map(([label, val, cls = '']) => h(`button.btn.big${cls ? '.' + cls : ''}`, { type: 'button', onclick: () => { sfx.select(); res(val); } }, label)));
      setTimeout(() => btns.querySelector('button')?.focus({ preventScroll: true }), 50);
    });
    this.wake = null;
    this.panel.hidden = true; this.panel.replaceChildren();
    return this.skipped ? null : v;
  }
  // 연습 QR: 진짜 카메라 대신 그림. [연습 QR 찍기] → 티켓이 날아가는 연출 (서버 X)
  async mockScan(n) {
    if (this.skipped) return false;
    const qr = h('canvas.tut-qr', { width: 21, height: 21, 'aria-hidden': 'true' });
    drawFakeQr(qr);
    const flash = h('div.tut-flash');
    const ticket = h('span.tut-ticket', { 'aria-hidden': 'true' }, pix('ticket', 'l'));
    const btn = h('button.btn.big.go', { type: 'button' }, pix('camera'), '연습 QR 찍기');
    const view = h('div.tut-scan', h('div.tut-scan-box', qr, h('i.tut-reticle')), h('p.tut-scan-tip', '학교 곳곳에 이런 QR이 붙어 있어요'), btn, flash, ticket,
      h('div.tut-foot', h('span.tut-step', n), this.skipButton()));
    this.sel = null; this.root.classList.remove('spot');
    this.panel.replaceChildren(view); this.panel.hidden = false;
    setTimeout(() => btn.focus({ preventScroll: true }), 50);
    const ok = await new Promise((res) => {
      this.wake = () => res(false);
      btn.onclick = async () => {
        btn.disabled = true;
        sfx.scan?.(); try { navigator.vibrate?.(80); } catch { /* */ }
        flash.classList.add('on');
        ticket.classList.add('fly');
        await sleep(reducedMotion() ? 100 : 900);
        res(true);
      };
    });
    this.wake = null;
    this.panel.hidden = true; this.panel.replaceChildren();
    return ok && !this.skipped;
  }

  async play() {
    unlockAudio();
    const F = features();   // 0066: 지금 켜진 기능만 안내 (QR · 미니게임 · 레이드)
    const teachers = shuffle(teacherSpecies());
    const three = teachers.slice(0, 3);
    const base = teachers.find((s) => (s.stage || 1) === 1 && portraitURL(s.id)) || teachers[0];
    // 단계 수: 소개 · QR · (연습 QR · 주머니 | 사파리존) · 잡기 · 도감 · (지도) · 도전과제 · (미니게임) · 배틀(+레이드) · 설정
    const N = 1 + 1 + (F.qr ? 2 : 1) + (base ? 1 : 0) + 1 + (F.qr ? 1 : 0) + 1 + (F.mini ? 1 : 0) + 1 + 1;
    let i = 0;
    const nx = () => `${++i} / ${N}`;
    const cur = () => `${i} / ${N}`;
    go('home', { push: false });

    // 소개: 선생님들이 포켓몬이 됐다!
    const faces = h('div.tut-faces', three.map((sp, k) => h('span', { style: { '--d': `${k * 160}ms` } }, pic(sp, 96))));
    if (await this.card([faces, h('h2.tut-title', '선생님들이 포켓몬이 됐다!'),
      h('p.tut-sub', F.qr ? 'QR을 찾아서 선생님 포켓몬을 모아요' : '먼저 사파리존에서 포켓몬을 잡아 봐요')],
    [['어떻게 해요? ▶', 1, 'primary']], nx()) == null) return this.end(F);

    // QR 버튼
    if (!await this.spot('nav.tabs .scan-tab', F.qr ? ['학교 곳곳의 QR을 ', h('b', '이 버튼'), '으로 찍어요']
      : ['QR은 ', h('b', whenAt()), ' 열려요! 그때 ', h('b', '이 버튼'), '으로 찍어요'], nx())) return this.end(F);
    if (F.qr) {
      // 연습 QR → 티켓 주머니
      if (!await this.mockScan(nx())) return this.end(F);
      if (S.tab !== 'home' || !document.querySelector('section[aria-label="티켓 주머니"]')) go('home', { push: false });   // 이미 홈이면 다시 그리지 않음 (끊김 방지)
      await sleep(150);
      const pouch = document.querySelector('section[aria-label="티켓 주머니"]');
      if (pouch) {
        const fake = h('span.chip.tut-fake', pix('ticket'), '연습 티켓');
        const row = pouch.querySelector('.bag-row');
        if (row) row.prepend(fake); else pouch.querySelector('.banner')?.after(h('div.bag-row.tut-fake', fake));
      }
      if (!await this.spot('section[aria-label="티켓 주머니"]', ['티켓이 들어왔어요! ', h('b', '메인 부스'), '에서 포켓몬으로 바꿔요'], nx(), { scroll: true })) return this.end(F);
      document.querySelectorAll('.tut-fake').forEach((e) => e.remove());
    } else {
      // QR 이 닫혀 있으면: 지도 → 사파리존
      if (!await this.spot('nav.tabs button[data-tab="map"]', ['지금은 ', h('b', '지도 → 사파리존'), '에서 포켓몬을 잡아요'], nx())) return this.end(F);
      S.mapMode = 'safari'; go('map', { push: false });
    }

    // 연습 잡기 (진짜 잡기 장면, 결과는 버림)
    if (base) {
      const go5 = await this.card([h('div.tut-faces.one', h('span', pic(base, 112))),
        h('h2.tut-title', F.qr ? '부스에서 받으면 바로 잡기!' : '포켓몬을 만나면 잡기!'), h('p.tut-sub', '몬스터볼을 위로 휙 던져요. 연습이라 기록은 남지 않아요')],
      [['연습 잡기 ▶', 'go', 'primary'], ['넘어가기', 'pass']], nx());
      if (go5 == null) return this.end(F);
      if (go5 === 'go') {
        this.root.hidden = true; this.inCatch = true;
        let caught = false;
        try {
          const { catchScene } = await import('./catch.js');
          const c = await catchScene({ dex: base.id, name: base.name, rarity: 'common', balls: 3, fleeChance: 0, intro: '연습이에요! 몬스터볼을 위로 휙 던져요' });
          caught = !!c && !c.fled;   // '바로 잡기' 도 잡은 것 (진짜 게임과 같음)
        } catch { /* 잡기 장면을 못 띄움: 그냥 넘어감 */ }
        this.root.hidden = false; this.inCatch = false;
        if (caught && await this.card([h('div.tut-faces.one.won', h('span', pic(base, 160))), h('h2.tut-title', '잡았다!'),
          h('p.tut-sub', F.qr ? '진짜로 잡으면 도감에 이렇게 선생님 얼굴이 나와요' : '선생님 포켓몬은 QR이 열리면 만날 수 있어요')],
        [['좋아요 ▶', 1, 'primary']], cur()) == null) return this.end(F);
      }
    }

    // 도감
    if (!await this.spot('nav.tabs button[data-tab="dex"]', ['잡은 포켓몬은 ', h('b', '도감'), '에 모여요'], nx())) return this.end(F);
    go('dex', { push: false });
    if (F.qr && !await this.spot('.teacher-only', ['선생님 포켓몬만 모아 볼 수도 있어요. ', h('b', '13마리'), '면 사파리존이 열려요!'], cur(), { scroll: true })) return this.end(F);
    // 지도 (QR 힌트)
    if (F.qr) {
      if (!await this.spot('nav.tabs button[data-tab="map"]', ['QR이 어디 있는지 ', h('b', '지도'), '에 힌트가 있어요'], nx())) return this.end(F);
      S.mapMode = 'qr'; go('map', { push: false });
    }
    // 도전과제 (0066)
    go('home', { push: false });
    if (!await this.spot('.ach-btn', [h('b', '도전과제'), '를 깨면 이상한사탕 · 알 같은 보상!'], nx(), { scroll: true })) return this.end(F);
    // 미니게임
    if (F.mini && !await this.spot('.mg-btn', [h('b', '미니게임'), '으로 랭킹에 도전! (포켓몬을 모으면 열려요)'], nx(), { scroll: true })) return this.end(F);
    // 레이드 · 배틀
    const nb = nx();
    if (F.raid) {   // 0065: 레이드가 꺼져 있으면 건너뜀
      if (!await this.spot('nav.tabs button[data-tab="raid"]', ['대형 화면에 보스가 뜨면 ', h('b', '레이드'), '! 다 같이 마구 탭'], nb)) return this.end(F);
      go('raid', { push: false });
    }
    if (!await this.spot('nav.tabs button[data-tab="battle"]', F.qr ? ['친구와 ', h('b', '배틀'), '! 이기면 가끔 ', h('b', '이상한사탕')]
      : ['사파리존에서 잡은 포켓몬으로 친구와 ', h('b', '배틀'), '!'], nb)) return this.end(F);
    go('battle', { push: false });
    // 설정
    if (!await this.spot('header button[aria-label="설정"]', ['이 안내는 ', h('b', '설정'), '에서 다시 볼 수 있어요'], nx())) return this.end(F);
    go('home', { push: false });
    const fin = await this.card(F.qr ? [h('h2.tut-title', '이제 진짜 QR을 찾으러 출발!'), h('p.tut-sub', '티켓을 모아서 메인 부스로 가져가요')]
      : [h('h2.tut-title', '사파리존으로 출발!'), h('p.tut-sub', `QR은 ${whenAt()} 열려요. 그때 또 알려 줄게요`)], [['출발!', 1, 'go']], cur());
    this.end(F);
    if (fin === 1 && !F.qr) { S.mapMode = 'safari'; go('map', { push: false }); }
    return undefined;
  }

  // 0066: 처음 튜토리얼 뒤에 새로 켜진 기능만 짧게 ("새로 열렸어요!")
  async news(list) {
    const N = list.length + 1;
    let i = 0;
    const nx = () => `${++i} / ${N}`;
    go('home', { push: false });
    const names = { qr: 'QR 찍기', mini: '미니게임', raid: '레이드' };
    if (await this.card([h('h2.tut-title', '새로 열렸어요!'), h('p.tut-sub', list.map((k) => names[k]).join(' · '))], [['보여 줘요 ▶', 1, 'primary']], nx()) == null) return;
    for (const k of list) {
      if (k === 'qr') {
        if (!await this.spot('nav.tabs .scan-tab', ['이제 학교 곳곳의 ', h('b', 'QR'), '을 찍어서 선생님 포켓몬을 모아요! 티켓은 ', h('b', '메인 부스'), '로'], nx())) return;
      } else if (k === 'mini') {
        if (!await this.spot('.mg-btn', [h('b', '미니게임'), '이 열렸어요! 포켓몬을 모으면 랭킹에 도전할 수 있어요'], nx(), { scroll: true })) return;
      } else if (k === 'raid') {
        if (!await this.spot('nav.tabs button[data-tab="raid"]', ['대형 화면에 보스가 뜨면 ', h('b', '레이드'), '! 다 같이 마구 탭'], nx())) return;
      }
    }
  }

  end(F) {
    markSeen();
    if (F) markFeatures(F);
    if (S.tab !== 'home') go('home', { push: false });
  }
}

// 요소 + 밖으로 튀어나온 자식 (QR 버튼의 몬스터볼처럼) 까지 모두 감싸는 사각형
function outerRect(el) {
  const b = el.getBoundingClientRect();
  let { left, top, right, bottom } = b;
  for (const c of el.querySelectorAll(':scope > *, .capsule')) {   // 바로 아래 자식 + QR 몬스터볼만 (매 프레임 가볍게)
    const q = c.getBoundingClientRect();
    if (!q.width || !q.height) continue;
    left = Math.min(left, q.left); top = Math.min(top, q.top); right = Math.max(right, q.right); bottom = Math.max(bottom, q.bottom);
  }
  return { left, top, right, bottom, width: right - left, height: bottom - top };
}

// 연습용 가짜 QR 그림 (읽히지 않는 무늬, 모서리 세 개만 진짜처럼)
function drawFakeQr(c) {
  const x = c.getContext('2d');
  x.fillStyle = '#fff'; x.fillRect(0, 0, 21, 21);
  x.fillStyle = '#182030';
  let seed = 7;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
  for (let i = 0; i < 21; i++) for (let j = 0; j < 21; j++) if (rnd() < 0.45) x.fillRect(i, j, 1, 1);
  for (const [ox, oy] of [[0, 0], [14, 0], [0, 14]]) {
    x.fillStyle = '#fff'; x.fillRect(ox, oy, 7, 7);
    x.fillStyle = '#182030'; x.fillRect(ox, oy, 7, 7);
    x.fillStyle = '#fff'; x.fillRect(ox + 1, oy + 1, 5, 5);
    x.fillStyle = '#182030'; x.fillRect(ox + 2, oy + 2, 3, 3);
  }
}
