// Big TV at the booth (1920x1080, fits one screen): live TOP 10, 기수 대항전, catch feed, notice,
// and every active rotating legendary QR (token changes every 30 s, so photos go stale). Booth or admin login.
import { CONFIG } from './config.js';
import { sb, rpc, errorText, selectAll } from './sb.js';
import { drawQR, placeUrl } from './qrfmt.js';
import { spriteCanvas, aliasSprites } from './sprites.js';
import { h, $, josa, timeAgo } from './ui.js';
import { idLogin, renderGoogleButton } from './auth.js';

const root = $('#root');
const site = new URL('.', location.href).href.replace(/\/$/, '');
let species = [];
const legends = new Map();     // qr id → { timer, iv, el }

async function boot() {
  const { data: { session } } = await sb.auth.getSession();
  if (!session) return renderLogin();
  start();
}

function renderLogin(msg = '') {
  const err = h('div.err', msg);
  const g = h('div');
  const id = h('input', { placeholder: '운영진 아이디', autocomplete: 'username', autocapitalize: 'off', spellcheck: 'false' });
  const pw = h('input', { type: 'password', placeholder: '비밀번호', autocomplete: 'current-password' });
  root.replaceChildren(h('div.login-card.box', h('b', '대형 화면 로그인'),
    h('form', { style: { display: 'grid', gap: '8px' }, onsubmit: async (e) => {
      e.preventDefault();
      err.textContent = '';
      try { await idLogin(id.value, pw.value); start(); } catch (x) { err.textContent = x.message; }
    } }, id, pw, h('button.btn', { type: 'submit' }, '아이디로 로그인')),
    h('small', '구글 이메일로 등록된 운영진은 아래 구글로 로그인해도 돼요.'), g, err));
  renderGoogleButton(g, (m) => { err.textContent = m; }).catch(() => {});
}

async function start() {
  try {
    const p = await rpc('ensure_profile');
    if (!['booth', 'admin'].includes(p.role)) return renderLogin('부스/운영자 계정이 필요해요.');
  } catch (e) { return renderLogin(errorText(e.message)); }
  // 0052 폼: 선생님 폼 = "물리 쌤의 피카츄" (서버 _sp_label 과 같은 이름), 폼 종 (20000+) 그림 = 같은 도감 번호
  species = ((await selectAll('species', 'id,name,dex,line:lines!species_line_id_fkey(form_kind,form_label)', (q) => q.order('id'))).data || [])
    .map((s) => ({ ...s, name: s.line?.form_kind === 'teacher' && s.line.form_label ? `${s.line.form_label}의 ${s.name}` : s.name }));
  aliasSprites(species);
  root.replaceChildren(h('div.screen',
    h('section', h('h2', `🏆 ${CONFIG.GAME_TITLE} TOP 10`), h('ol.top10#top')),
    h('section',
      h('div#notice'),
      h('div.raid-row-tv#raids'),
      h('div.legend-row#legend'),
      h('div', h('h2', '기수 대항전'), h('div.gens#gens')),
      h('div.grow', h('h2', '방금 잡힌 포켓몬'), h('div.feed#feed'))),
    h('div.tv-foot',
      h('p.fan-note.tv', CONFIG.FAN_NOTICE),
      h('button.btn.small.fs-btn', { onclick: () => document.documentElement.requestFullscreen?.() }, '전체 화면'))));
  tick();
  setInterval(tick, 8000);
  tickRaids();
  setInterval(tickRaids, 3000);
}

// 레이드: 보스 체력바 + 30초마다 바뀌는 참가 QR (현장에 있어야 참가). 시간대 전설 레이드도 이 호출이 자동으로 연다.
const raidCards = new Map();   // raid id → { el, token }
// 글자 크기가 화면 크기를 따라가므로 (staff.css --fs) 포켓몬 그림도 글자 크기 기준으로 (1em = 1920x1080 에서 24px)
const em = () => parseFloat(getComputedStyle($('.screen') || document.body).fontSize) || 24;
async function tickRaids() {
  let d;
  try { d = await rpc('screen_raids', {}, { retries: 0 }); } catch { return; }
  const box = $('#raids');
  if (!box || !d) return;
  const seen = new Set();
  for (const r of d.raids) {
    seen.add(r.id);
    let c = raidCards.get(r.id);
    if (!c) {
      c = { el: h('div.raid-tv'), token: null, qr: h('canvas') };
      raidCards.set(r.id, c);
      box.append(c.el);
    }
    const ratio = r.hp / r.hp_max;
    const left = Math.max(0, Math.round((new Date(r.ends_at) - new Date(d.server_time)) / 1000));
    c.el.classList.toggle('won', r.status === 'won');
    if (r.status === 'active' && c.token !== r.t) { drawQR(c.qr, placeUrl(site, r.q, r.t), { cell: 6, margin: 2 }); c.token = r.t; }
    c.el.replaceChildren(
      spriteCanvas(r.species_id, Math.round(em() * 5.33), r.shiny ? 'shiny' : 'normal'),
      h('div',
        h('h3', (r.shiny ? '✦ ' : '') + (r.status === 'won' ? `${r.title} — 격파!` : r.status === 'failed' ? `${r.title} — 도망쳤다…` : `⚡ ${r.title}`)),
        h('div.hpbar', h(`i${ratio < 0.2 ? '.red' : ratio < 0.5 ? '.yellow' : ''}`, { style: { width: `${ratio * 100}%` } })),
        h('div.meta', h('b', `HP ${r.hp.toLocaleString()} / ${r.hp_max.toLocaleString()}`), h('span', `참가 ${r.players}명`),
          r.status === 'active' && h('span', `남은 시간 ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`),
          r.top?.[0] && h('span', `최고 데미지 ${r.top[0].display}`))),
      r.status === 'active' ? h('div.qr', c.qr, h('b', 'QR 찍고 참가!')) : h('div'));
  }
  for (const [id, c] of raidCards) if (!seen.has(id)) { c.el.remove(); raidCards.delete(id); }
}

async function tick() {
  let d;
  try { d = await rpc('screen_feed', {}, { retries: 0 }); } catch { return; }
  if (!d) return;
  const name = (id) => species.find((s) => s.id === id)?.name || '';
  const top = d.ranking.top.slice(0, 10);
  $('#top').replaceChildren(...(top.length ? top.map((t) => h('li',
    h('b', t.rank <= 3 ? ['🥇', '🥈', '🥉'][t.rank - 1] : `#${t.rank}`), h('span', t.display), h('b', `${t.score}점`, t.prev != null && h('small.sc-prev', ` 첫날 ${t.prev}`))))
    : [h('li', h('span'), h('span', '첫 번째 트레이너를 기다리는 중…'), h('span'))]));
  $('#notice').replaceChildren(...[
    d.ended && h('div.notice', '🎉 축제가 끝났어요! 최종 순위를 확인하세요'),
    d.notice && h('div.notice', `📢 ${d.notice}`),
  ].filter(Boolean));
  $('#gens').replaceChildren(...d.gens.filter((g) => g.players > 0).map((g) => h('div', h('b', `${g.gen}기 `), `${g.score}점`, h('small', ` · ${g.players}명`))));
  $('#feed').replaceChildren(...d.feed.map((f) => h('div',
    spriteCanvas(f.species_id, Math.round(em() * 2)), h('span', `${f.display}님이 `, h('b', josa(name(f.species_id), '을', '를')), ' 잡았다!'),
    h('small', { style: { marginLeft: 'auto', opacity: '.7' } }, timeAgo(f.at)))));

  // legendary QRs: one card per active rotating QR
  const active = new Set(d.rotating.map((r) => r.id));
  for (const [id, l] of legends) if (!active.has(id)) { clearTimeout(l.timer); clearInterval(l.iv); l.el.remove(); legends.delete(id); }
  for (const leg of d.rotating) if (!legends.has(leg.id)) {
    const el = h('div.legend-qr');
    $('#legend').append(el);
    legends.set(leg.id, { el });
    showLegend(leg);
  }
}

async function showLegend(leg) {
  const l = legends.get(leg.id);
  if (!l) return;
  clearInterval(l.iv);
  let t;
  try { t = await rpc('screen_rotating_token', { p_qr: leg.id }, { retries: 1 }); }
  catch { l.timer = setTimeout(() => showLegend(leg), 3000); return; }
  const c = h('canvas');
  drawQR(c, placeUrl(site, leg.id, t.token), { cell: 8, margin: 3 });
  const left = h('b', `${t.expires_in}초`);
  l.el.replaceChildren(
    h('div', { style: { fontWeight: 'bold', color: '#c02020' } }, `⚡ 전설 출현! ${leg.name}`),
    c, h('div', '앱의 볼 버튼으로 지금 찍기! 바뀌기까지 ', left));
  let s = t.expires_in;
  l.iv = setInterval(() => { s -= 1; left.textContent = `${Math.max(0, s)}초`; }, 1000);
  l.timer = setTimeout(() => showLegend(leg), (t.expires_in + 0.5) * 1000);
}

boot();
