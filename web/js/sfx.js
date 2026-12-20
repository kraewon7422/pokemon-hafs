// 소리: 8비트 효과음 (Web Audio 로 만듦, 파일 없음) + 배경 음악 (web/audio/ 파일 2개). Respects the iOS silent switch.
// 설정 두 개 (이 폰에 기억): 효과음 localStorage 'sfx' · 배경 음악 'bgm' ('1' 켜짐 / '0' 꺼짐). 예전 'mute'='1' 이면 둘 다 꺼짐으로 시작.
let ctx = null;
const lsGet = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k, v) => { try { localStorage.setItem(k, v); } catch { /* 저장 못 해도 이번엔 적용 */ } };
const oldMute = lsGet('mute') === '1';
let sfxOn = lsGet('sfx') != null ? lsGet('sfx') === '1' : !oldMute;
let bgmOn = lsGet('bgm') != null ? lsGet('bgm') === '1' : !oldMute;

// iPhone Safari: 소리는 손가락을 뗄 때(touchend/click) 만 켤 수 있고, 전화·화면 잠금 뒤에는 'interrupted' 로 멈춤 → 매번 다시 깨움.
// 처음 만들 때 아주 짧은 빈 소리를 한 번 틀어야 옛 iOS 에서도 열림
export function unlockAudio() {
  if (ctx) { if (yielded) front(); else if (ctx.state !== 'running') wake(); return; }   // 다른 창에 음악을 넘겼던 창을 누르면 다시 가져옴
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  try {
    ctx = new AC();
    const src = ctx.createBufferSource(); src.buffer = ctx.createBuffer(1, 1, 22050); src.connect(ctx.destination); src.start(0);
    ctx.onstatechange = () => { if (ctx.state === 'running') kick(); };
    if (ctx.state !== 'running') ctx.resume?.().catch?.(() => {});
    kick();
  } catch { ctx = null; }
}
export const isSfxOn = () => sfxOn;
export function setSfxOn(v) { sfxOn = !!v; lsSet('sfx', sfxOn ? '1' : '0'); }
export const isBgmOn = () => bgmOn;
export function setBgmOn(v) { bgmOn = !!v; lsSet('bgm', bgmOn ? '1' : '0'); if (bgmOn) unlockAudio(); kick(); }

const N = (n) => 440 * 2 ** ((n - 69) / 12);  // midi → Hz

// notes: [[midi|null, beats], ...]
function play(notes, { bpm = 600, type = 'square', vol = 0.08 } = {}) {
  if (!sfxOn || !ctx) return;
  let t = ctx.currentTime + 0.02;
  const beat = 60 / bpm;
  for (const [n, len] of notes) {
    const d = len * beat;
    if (n != null) {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = type;
      o.frequency.value = N(n);
      g.gain.setValueAtTime(vol, t);
      g.gain.exponentialRampToValueAtTime(0.0008, t + d * 0.95);
      o.connect(g).connect(ctx.destination);
      o.start(t);
      o.stop(t + d);
    }
    t += d;
  }
}

// 미끄러지는 소리 (0039): from → to Hz 를 dur 초 동안 (능력 변화 · 변신). steps > 0 이면 계단처럼 (8비트 느낌)
function sweep(from, to, dur, { type = 'square', vol = 0.06, steps = 0, delay = 0 } = {}) {
  if (!sfxOn || !ctx) return;
  const t = ctx.currentTime + 0.02 + delay;
  const o = ctx.createOscillator(); const g = ctx.createGain();
  o.type = type;
  if (steps > 0) {
    for (let i = 0; i <= steps; i++) o.frequency.setValueAtTime(from * (to / from) ** (i / steps), t + (dur * i) / steps);
  } else {
    o.frequency.setValueAtTime(from, t);
    o.frequency.exponentialRampToValueAtTime(to, t + dur);
  }
  g.gain.setValueAtTime(vol, t);
  g.gain.setValueAtTime(vol, t + dur * 0.7);
  g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
  o.connect(g).connect(ctx.destination);
  o.start(t); o.stop(t + dur + 0.02);
}
// 잡음 (비 · 모래바람 · 싸라기눈): 걸러서 dur 초
let noiseBuf = null;
function noise(dur, { freq = 1200, q = 0.8, vol = 0.08, type = 'bandpass', delay = 0 } = {}) {
  if (!sfxOn || !ctx) return;
  if (!noiseBuf) {
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  const t = ctx.currentTime + 0.02 + delay;
  const src = ctx.createBufferSource(); src.buffer = noiseBuf; src.loop = true;
  const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0008, t);
  g.gain.exponentialRampToValueAtTime(vol, t + Math.min(0.15, dur / 3));
  g.gain.setValueAtTime(vol, t + dur * 0.6);
  g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
  src.connect(f).connect(g).connect(ctx.destination);
  src.start(t); src.stop(t + dur + 0.02);
}

export const sfx = {
  blip:    () => play([[84, 0.5]], { vol: 0.05 }),
  select:  () => play([[76, 0.5], [88, 0.7]], { vol: 0.06 }),
  scan:    () => play([[72, 0.6], [79, 0.6], [84, 1.2]]),
  error:   () => play([[52, 1], [47, 2]], { type: 'triangle', vol: 0.12 }),
  catch:   () => play([[72, 1], [72, 1], [72, 1], [77, 3], [null, 1], [76, 1], [77, 1], [79, 1], [84, 5]], { bpm: 720 }),
  correct: () => play([[79, 1], [84, 1], [88, 2]], { bpm: 660 }),
  wrong:   () => play([[60, 1.5], [55, 3]], { type: 'triangle', vol: 0.12 }),
  evoTick: () => play([[96, 0.3]], { vol: 0.03 }),
  evolve:  () => play([[67, 1], [71, 1], [74, 1], [79, 1], [74, 1], [79, 1], [83, 4], [null, 1], [79, 1], [84, 6]], { bpm: 640 }),
  fanfare: () => { play([[67, 1], [72, 1], [76, 1], [79, 2], [null, 0.5], [76, 1], [79, 1], [84, 5]], { bpm: 600 }); play([[55, 3], [60, 3], [64, 1.5], [67, 5]], { bpm: 600, type: 'triangle', vol: 0.07 }); },   // 0038 전설 알림 (짧은 축하 곡, 효과음 스위치를 따름)
  fail:    () => play([[64, 2], [62, 2], [60, 4]], { type: 'triangle', vol: 0.1, bpm: 480 }),
  // 배틀
  ballThrow: () => play([[91, 0.4], [86, 0.4], [81, 0.4], [76, 0.4], [71, 0.6]], { bpm: 1400, vol: 0.05 }),
  ballPop:   () => play([[72, 0.5], [84, 0.5], [96, 1]], { bpm: 1200, vol: 0.07 }),
  hit:       () => play([[45, 0.6], [40, 0.8]], { type: 'sawtooth', bpm: 900, vol: 0.09 }),
  // 능력 변화 (0039): 올라가면 높아지는 소리, 내려가면 낮아지는 소리. big = 2단계 (더 빠르고 넓게, 두 번)
  statUp:    (big = false) => { sweep(330, big ? 1760 : 1320, big ? 0.34 : 0.5, { steps: big ? 10 : 14, vol: 0.05 }); if (big) sweep(440, 2093, 0.3, { steps: 10, vol: 0.035, delay: 0.3 }); },
  statDown:  (big = false) => { sweep(1320, big ? 165 : 262, big ? 0.34 : 0.5, { steps: big ? 10 : 14, type: 'triangle', vol: 0.09 }); if (big) sweep(1100, 131, 0.3, { steps: 10, type: 'triangle', vol: 0.07, delay: 0.3 }); },
  // 특성 알림 띠
  ability:   () => play([[79, 0.5], [86, 0.5], [91, 1]], { bpm: 1400, vol: 0.05 }),
  // 변신: 떨리며 올라갔다 내려옴
  transform: () => { sweep(220, 1760, 0.36, { steps: 18, vol: 0.045 }); sweep(1760, 440, 0.36, { steps: 18, vol: 0.04, delay: 0.36 }); },
  // 날씨 · 필드가 시작될 때
  weather:   (k) => {
    if (k === 'rain') noise(1.1, { freq: 3800, q: 0.5, vol: 0.07, type: 'highpass' });
    else if (k === 'sand') noise(1.1, { freq: 700, q: 0.6, vol: 0.09 });
    else if (k === 'hail') { noise(0.9, { freq: 5200, q: 2, vol: 0.05 }); for (let i = 0; i < 5; i++) play([[null, i * 0.7], [100 - (i % 3) * 3, 0.2]], { bpm: 900, type: 'triangle', vol: 0.04 }); }
    else if (k === 'sun') { sweep(523, 1568, 0.45, { type: 'triangle', vol: 0.06 }); play([[null, 2], [84, 0.6], [88, 0.6], [91, 1.6]], { bpm: 900, type: 'triangle', vol: 0.05 }); }
    else if (k === 'electric') sweep(110, 880, 0.4, { type: 'sawtooth', steps: 16, vol: 0.04 });
    else if (k === 'grassy') play([[72, 0.6], [76, 0.6], [79, 0.6], [84, 1.4]], { bpm: 900, type: 'triangle', vol: 0.07 });
    else if (k === 'misty') sweep(880, 660, 0.7, { type: 'sine', vol: 0.07 });
    else if (k === 'psychic') { sweep(330, 660, 0.35, { type: 'sine', vol: 0.06 }); sweep(660, 330, 0.35, { type: 'sine', vol: 0.06, delay: 0.35 }); }
  },
  faint:     () => play([[67, 1], [63, 1], [58, 1], [53, 3]], { bpm: 720, type: 'triangle', vol: 0.1 }),
};

// ───────── 배경 음악 (메인 4곡 차례로 · 배틀 · 야생, web/audio/) ─────────
// 소리 크기 (headless Chrome 에서 WebAudio 로 잰 값, 2026-11-05): battle.mp3 RMS -15.4 dBFS · peak 0.0 dBFS,
//   main.m4a RMS -51.2 dBFS · peak -35.6 dBFS, wild.m4a RMS -48.4 dBFS · peak -33.6 dBFS (폰 녹음이라 아주 작음). gain = 둘 다 RMS -18 dBFS 로 맞추는 배수,
//   그 위에 BUS -6 dB → 실제 약 -24 dBFS (효과음 사각파 ≈ -22 dBFS 보다 조금 작게), peak 은 -8.5 · -8.5 · -9.2 dBFS (안 찢어짐).
// 반복: [loopStart, loopEnd] 구간을 xf 초 겹쳐 이어 붙임. battle 은 181초부터 페이드아웃이라 그 전에서, 84.15초 주기
//   (박자가 맞는 자리) 로 149.15 → 65.0 으로 돌아감. main 은 녹음 앞뒤의 빈 소리를 빼고 1.5초 겹침.
// wild (야생 만남): 앞 1.40초는 빈 소리 → 1.40초부터 시작. 빠른 도입 뒤 첫 큰 타격 = 2.74초 (onset 분석), 박 = 0.325초
//   (1.44·1.76·2.09·2.41·2.74·3.07… 에 onset). '!' · 화면 번쩍 · 포켓몬 등장은 bgmBeat() 로 이 박에 맞춤.
//   파일을 바꾸면 이름도 바꿔서 (예: battle2.mp3) 폰에 남은 옛 파일을 쓰지 않게 — sw.js 의 AUDIO 캐시는 이름으로 찾음
// 메인 화면 곡 4개 (av7, 2026-11-06): main → main2 → main3 → main4 → main … 차례로 한 번씩, 끝나기 xf 초 전에 다음 곡이 겹쳐 시작.
//   소리 크기는 PyAV 로 잰 몸통 RMS (모노, .work/av7/analyze_bgm.py): main -49.5 · main2 -37.2 · main3 -44.5 · main4 -35.6 dBFS
//   → gain = 45.45 × 10^((-49.5 - RMS)/20) 로 main 과 같은 크기 (곡이 바뀌어도 소리 크기가 튀지 않음). 파일은 녹음 그대로 (AAC 192k),
//   앞뒤 빈 소리는 startAt · end 로 건너뜀. 다음 곡은 끝나기 25초 전에 받아서 풂 (첫 화면은 main 하나만 받음).
//   다음 곡을 못 받으면 (오프라인) 지금 곡을 처음부터 다시. group = 'main' 인 곡은 앱에서는 모두 'main' 으로 부름.
const TRACKS = {
  main: { url: new URL('../audio/main.m4a', import.meta.url).href, gain: 45.45, group: 'main', startAt: 0.85, end: 91.0, xf: 2.0, next: 'main2' },
  main2: { url: new URL('../audio/main2.m4a', import.meta.url).href, gain: 11.03, group: 'main', startAt: 0.85, end: 64.3, xf: 2.0, next: 'main3' },
  main3: { url: new URL('../audio/main3.m4a', import.meta.url).href, gain: 25.56, group: 'main', startAt: 1.25, end: 50.95, xf: 2.0, next: 'main4' },
  main4: { url: new URL('../audio/main4.m4a', import.meta.url).href, gain: 9.17, group: 'main', startAt: 0.75, end: 79.95, xf: 2.0, next: 'main' },
  battle: { url: new URL('../audio/battle.mp3', import.meta.url).href, gain: 0.744, loopStart: 65.0, loopEnd: 149.15, xf: 0.35 },
  wild: { url: new URL('../audio/wild.m4a', import.meta.url).href, gain: 32.9, startAt: 1.40, loopStart: 2.74, loopEnd: 88.0, xf: 1.0, hit: 2.74, beat: 0.325 },
};
const groupOf = (n) => (n && TRACKS[n]?.group) || n;
// 메인 곡 중 지금(또는 마지막으로) 나온 곡: 배틀에서 돌아오면 그 곡부터, 다음에 앱을 열면 그 곡부터
let rot = TRACKS[lsGet('bgmRot')]?.group === 'main' ? lsGet('bgmRot') : 'main';
const BUS = 0.5;           // -6 dB
const FADE = 0.6;          // 곡을 바꿀 때 겹치는 시간 (초)
const DECODE_RATE = 32000; // 풀어 둔 소리는 메모리를 많이 씀 (189초 · 48kHz · 스테레오 ≈ 73MB) → 32kHz 로 (≈ 48MB), 안 쓰는 곡은 버림

let base = null;           // 앱이 정한 기본 곡 (학생 앱 = 'main'. 부스·운영자 화면은 정하지 않음 → 음악 없음)
const stack = [];          // 배틀·잡기 장면이 잠깐 바꾼 곡 (맨 위가 이김, name undefined = 아래 것 그대로)
let bus = null;
let voice = null;          // 지금 나오는 곡 { name, g, srcs:Set, timer, stopped }
const live = new Set();    // 소리를 내는 중인 곡 전부 (넘겨주며 페이드아웃 중인 곡 포함) — ui8: 곡이 둘 겹쳐 나오지 않게 시작할 때마다 정리
let retryTimer = 0, retryMs = 2000;   // 곡을 못 받았을 때 (오프라인 · 받는 중 끊김) 다시 해 보기
let resuming = null;       // ctx.resume() 하나만 (visibilitychange · pageshow · focus · 터치가 한꺼번에 와도)
let yielded = false;       // 같은 앱의 다른 창/탭이 음악을 가져감 (BroadcastChannel) → 이 창은 조용히
const ME = Math.random().toString(36).slice(2);
const chan = (() => { try { return new BroadcastChannel('hafs-bgm'); } catch { return null; } })();
let gen = 0;               // 곡 바꾸기 순서 (늦게 풀린 곡이 새 요청을 덮지 않게)
let kickTimer = 0;
const bytes = {};          // name → Promise<ArrayBuffer> (압축된 파일, 작음)
const decoded = {};        // name → Promise<AudioBuffer>
const pinUntil = {};       // name → performance.now() 까지는 풀어 둔 소리를 버리지 않음 (bgmPreload: 사파리 풀숲 만남이 늦지 않게)
const startWait = [];      // bgmCue 가 기다리는 곡 시작 [{ name, res }]

const wanted = () => { for (let i = stack.length - 1; i >= 0; i--) if (stack[i].name !== undefined) return stack[i].name; return base; };
export function bgmScene(name) { base = name; kick(); }
// 잠깐 다른 곡 (배틀·잡기 장면): 돌려준 것의 set(name) 으로 바꾸고 (null = 조용히, undefined = 원래 곡), pop() 으로 끝
export function bgmPush(name) {
  const e = { name };
  stack.push(e); kick();
  return {
    set(n) { if (e.name !== n) { e.name = n; kick(); } },
    pop() { const i = stack.indexOf(e); if (i >= 0) { stack.splice(i, 1); kick(); } },
  };
}

// 여러 번 불려도 한 번만 (배틀 '다시 하기' 처럼 닫고 바로 여는 경우 음악이 왔다 갔다 하지 않게)
function kick() {
  clearTimeout(kickTimer);
  kickTimer = setTimeout(applyBgm, 60);
}

function fetchBytes(name) {
  bytes[name] ||= fetch(TRACKS[name].url).then((r) => { if (!r.ok) throw new Error(`audio ${r.status}`); return r.arrayBuffer(); })
    .catch((e) => { delete bytes[name]; throw e; });
  return bytes[name];
}
// decodeAudioData 는 받은 ArrayBuffer 를 써 버림 → 복사본으로. 옛 Safari 는 콜백 방식만 됨
function decodeWith(c, ab) {
  return new Promise((res, rej) => {
    let done = false;
    const ok = (b) => { if (!done) { done = true; res(b); } };
    const no = (e) => { if (!done) { done = true; rej(e || new Error('decode')); } };
    try { const p = c.decodeAudioData(ab, ok, no); if (p?.then) p.then(ok, no); } catch (e) { no(e); }
  });
}
function decode(name) {
  decoded[name] ||= fetchBytes(name).then(async (ab) => {
    const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    if (OAC) { try { return await decodeWith(new OAC(2, 1, DECODE_RATE), ab.slice(0)); } catch { /* 아래에서 기기 속도로 */ } }
    return decodeWith(ctx, ab.slice(0));
  }).catch((e) => { delete decoded[name]; throw e; });
  return decoded[name];
}

function fadeTo(g, v, dur) {
  const t = ctx.currentTime;
  try { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(v, t + dur); } catch { g.gain.value = v; }
}

// 곡 하나를 [loopStart, loopEnd] 로 끝없이: 구간 하나 = BufferSource 하나, 끝나기 xf 초 전에 다음 구간이 겹쳐 시작.
// next 가 있는 곡 (메인 곡들): startAt → end 를 한 번 틀고, 끝나기 xf 초 전에 next 곡으로 겹쳐 넘어감 (못 받으면 같은 곡을 다시).
// at = 시작할 ctx 시각 (넘겨받을 때), 없으면 바로 (곡 전체 소리는 FADE 초 동안 올림)
function startVoice(name, buf, at = 0) {
  const tr = TRACKS[name];
  const end = Math.min(tr.next ? tr.end : tr.loopEnd, buf.duration - 0.01);
  const ls = tr.next ? Math.min(tr.startAt || 0, end - 2 * tr.xf - 1) : Math.min(tr.loopStart, Math.max(0, end - 2 * tr.xf - 1));
  const g = ctx.createGain(); g.connect(bus);
  const v = { name, g, srcs: new Set(), timer: 0, pre: 0, stopped: false, loops: 0, t0: 0 };
  // ui8: 곡은 언제나 하나 — 넘겨받는 곡 (at) 이 아니면 아직 소리 내는 곡을 모두 페이드아웃
  if (!at) for (const o of live) stopVoice(o);
  live.add(v);
  const seg = (when, from, fadeIn) => {
    if (v.stopped) return;
    const s = ctx.createBufferSource(); s.buffer = buf;
    const sg = ctx.createGain(); s.connect(sg); sg.connect(g);
    const endAt = when + (end - from);
    sg.gain.setValueAtTime(fadeIn ? 0 : 1, when);
    if (fadeIn) sg.gain.linearRampToValueAtTime(1, when + tr.xf);
    sg.gain.setValueAtTime(1, endAt - tr.xf);
    sg.gain.linearRampToValueAtTime(0, endAt);
    s.start(when, from);
    s.stop(endAt + 0.05);
    v.srcs.add(s); v.loops++;
    s.onended = () => { v.srcs.delete(s); try { sg.disconnect(); } catch { /* */ } if (v.stopped && !v.srcs.size) retire(v); };
    const nextAt = endAt - tr.xf;
    // ui8: 타이머는 ctx 시계로 (ctxAt). 예전엔 벽시계 setTimeout 이라 화면이 꺼진 동안 (ctx 멈춤) 다음 곡으로 일찍 넘기고
    //   앞 곡의 소리 줄을 벽시계로 끊어 버려서, 돌아오면 수십 초 동안 음악이 안 나왔음
    // 다음 곡은 끝나기 25초 전에 받아서 풀어 둠 (처음부터 4곡을 다 받지 않게)
    if (tr.next) ctxAt(v, 'pre', nextAt - 25, () => { decode(tr.next).catch(() => {}); });
    // 다음 구간은 2초 전에 예약
    ctxAt(v, 'timer', nextAt - 2, async () => {
      if (tr.next) {
        let nb = null;
        try { nb = await decode(tr.next); } catch { /* 오프라인 → 같은 곡 다시 */ }
        if (v.stopped) return;
        if (nb && voice === v) {
          // 넘겨줌: 이 곡은 스스로 페이드아웃 (sg 램프) 하고 끝남 (마지막 소리가 끝나면 retire), 다음 곡은 nextAt 에 페이드인
          v.stopped = true; clearTimeout(v.pre); clearTimeout(v.timer);
          voice = startVoice(tr.next, nb, Math.max(nextAt, ctx.currentTime + 0.03));
          rot = tr.next; lsSet('bgmRot', rot);
          return;
        }
      }
      seg(Math.max(nextAt, ctx.currentTime + 0.03), ls, true);
    });
  };
  const from0 = Math.min(tr.startAt || 0, ls);
  const when = at || ctx.currentTime + 0.03;
  v.t0 = when - from0;   // ctx 시각으로 '곡의 0초' (박 맞추기용)
  if (at) { g.gain.setValueAtTime(tr.gain, ctx.currentTime); seg(when, from0, true); } else { g.gain.value = 0; seg(when, from0, false); fadeTo(g, tr.gain, FADE); }
  return v;
}
// ctx 시각 t 가 되면 fn (ctx 가 멈춘 동안은 ctx 시계도 멈추므로 기다림). v.stopped 이면 안 함. v[key] 에 하나만
function ctxAt(v, key, t, fn) {
  clearTimeout(v[key]);
  const tick = () => {
    if (v.stopped) return;
    const d = t - ctx.currentTime;
    if (d > 0.02 || ctx.state !== 'running') { v[key] = setTimeout(tick, Math.min(Math.max(250, d * 1000), 30000)); return; }
    fn();
  };
  tick();
}
// 곡 하나의 마지막 소리가 끝남 → 줄을 끊고, 안 쓰는 곡은 메모리에서 뺌 (압축 파일은 남김)
function retire(v) {
  live.delete(v);
  try { v.g.disconnect(); } catch { /* */ }
  if (voice?.name !== v.name && !(groupOf(wanted()) === v.name) && !(pinUntil[v.name] > performance.now())) delete decoded[v.name];
}
function stopVoice(v, dur = FADE) {
  if (!v) return;
  v.stopped = true;          // 넘겨주며 스스로 페이드아웃 중인 곡도 같이 끝냄 (곡 바꾸기가 겹칠 때)
  clearTimeout(v.timer); clearTimeout(v.pre);
  if (!v.srcs.size) { retire(v); return; }
  fadeTo(v.g, 0, dur);
  const at = ctx.currentTime + dur + 0.05;
  for (const s of v.srcs) { try { s.stop(at); } catch { /* 이미 끝남 */ } }
}

// 지금 곡이 정말 소리를 내고 있는지 (소리 줄이 끊긴 채 남은 곡을 '나오는 중' 으로 보지 않게)
const alive = (v) => !!v && !v.stopped && v.srcs.size > 0;
async function applyBgm() {
  if (!ctx || ctx.state !== 'running' || document.hidden) return;   // 첫 터치 전 · 화면 꺼짐 → 나중에 다시 (wake / onstatechange 가 kick)
  if (!bus) { bus = ctx.createGain(); bus.gain.value = BUS; bus.connect(ctx.destination); }
  clearTimeout(retryTimer);
  const target = bgmOn && !yielded ? wanted() : null;
  const my = ++gen;   // 먼저 올림: 앞에서 풀고 있던 곡이 끝나도 이 요청을 덮지 않게
  if (alive(voice) && groupOf(voice.name) === target) return;   // 메인 곡 중 아무거나 나오고 있으면 그대로
  if (!target || !TRACKS[target]) { for (const o of live) stopVoice(o); voice = null; return; }
  const pick = target === 'main' ? rot : target;
  let buf;
  try { buf = await decode(pick); } catch {
    // 오프라인 · 받다 끊김 → 조금 뒤에 다시 (2 → 4 → … 30초), 그동안 앞 곡은 그대로
    if (my === gen) { retryTimer = setTimeout(kick, retryMs); retryMs = Math.min(retryMs * 2, 30000); }
    return;
  }
  retryMs = 2000;
  if (my !== gen || !ctx || ctx.state !== 'running' || document.hidden) return;   // 그사이 다른 요청 · 화면 꺼짐 → 그쪽 / 돌아올 때
  if (alive(voice) && groupOf(voice.name) === target) return;   // 그사이 (넘겨주기 등으로) 이미 나오고 있음 → 하나만
  voice = startVoice(pick, buf);   // 새 곡이 준비된 뒤에 겹쳐 바꿈 (startVoice 가 앞 곡들을 페이드아웃)
  claim();
  for (let i = startWait.length - 1; i >= 0; i--) if (startWait[i].name === pick) startWait.splice(i, 1)[0].res(voice);   // bgmCue: 시작 시각을 바로 알려 줌
  // 기본 곡이 나오기 시작하면 배틀 곡 파일을 미리 받아 둠 (처음 배틀에서 늦지 않게, 압축 파일만)
  if (target === 'main') setTimeout(() => { fetchBytes('battle').catch(() => {}); }, 8000);
}

// 0071: 녹음된 효과음 (포켓몬센터 회복음) 을 한 번 재생. 돌려주는 약속은 소리가 끝나면 (소리가 꺼져 있거나 못 받으면 바로) 풀림 — 값 = 길이 (초)
const SAMPLES = { recovery: new URL('../audio/recovery.mp3', import.meta.url).href };
const sampleBuf = {};
export function playSample(name, vol = 0.55) {
  if (!sfxOn || !ctx || ctx.state !== 'running' || !SAMPLES[name]) return Promise.resolve(0);
  sampleBuf[name] ||= fetch(SAMPLES[name]).then((r) => { if (!r.ok) throw new Error(`audio ${r.status}`); return r.arrayBuffer(); })
    .then((ab) => decodeWith(ctx, ab)).catch((e) => { delete sampleBuf[name]; throw e; });
  return sampleBuf[name].then((buf) => new Promise((res) => {
    let done = false; const end = () => { if (!done) { done = true; res(buf.duration); } };
    const src = ctx.createBufferSource(); src.buffer = buf;
    const g = ctx.createGain(); g.gain.value = vol;
    src.connect(g).connect(ctx.destination); src.onended = end; src.start();
    setTimeout(end, buf.duration * 1000 + 400);          // onended 가 안 오는 기기 대비
  })).catch(() => 0);
}

// 미리 풀어 두기 (사파리존을 열 때 등): 처음 터치 뒤 · 음악이 켜져 있을 때만
// 미리 푼 곡은 10분 동안 (만날 때마다 다시 10분) 메모리에 남김 → 만남마다 다시 풀지 않음
export function bgmPreload(name) { if (ctx && bgmOn && TRACKS[name]) { pinUntil[name] = performance.now() + 600000; decode(name).catch(() => {}); } }

// ctx 시각 (초) → 그 소리가 스피커에서 나오는 performance.now() 시각 (ms). getOutputTimestamp 가 있으면 출력 지연까지 정확히
function ctxToPerf(t) {
  const ts = ctx.getOutputTimestamp?.();
  if (ts && ts.performanceTime > 0) return ts.performanceTime + (t - ts.contextTime) * 1000;
  return performance.now() + (t - ctx.currentTime + (ctx.outputLatency || ctx.baseLatency || 0)) * 1000;
}
// 곡 시작 맞추기 (av7): bgmPush(name) 다음에 부름. 그 곡이 실제로 시작될 때 (예약된 ctx 시각) 를 기다려
//   { music: true, start, hit } (performance.now() ms — start = 곡 소리가 나오기 시작, hit = 첫 타격) 를 돌려줌.
//   음악 꺼짐 · 첫 터치 전 · ms 안에 못 풀면 { music: false, start: 다음 프레임, hit: start + (hit - startAt) } — 그림은 같은 박자로.
export function bgmCue(name, ms = 1200) {
  const tr = TRACKS[name];
  const lead = ((tr.hit ?? tr.startAt ?? 0) - (tr.startAt || 0)) * 1000;
  const fall = () => { const start = performance.now() + 16; return { music: false, start, hit: start + lead }; };
  const at = (v) => { const start = ctxToPerf(v.t0 + (tr.startAt || 0)); return { music: true, start, hit: start + lead }; };
  if (voice?.name === name && !voice.stopped) return Promise.resolve(at(voice));
  if (!ctx || ctx.state !== 'running' || !bgmOn || document.hidden) return Promise.resolve(fall());
  if (pinUntil[name]) pinUntil[name] = performance.now() + 600000;
  return new Promise((res) => {
    const w = { name, res: (v) => { clearTimeout(timer); res(at(v)); } };
    const timer = setTimeout(() => { const i = startWait.indexOf(w); if (i >= 0) startWait.splice(i, 1); res(fall()); }, ms);
    startWait.push(w);
  });
}
// 사파리 풀숲 만남 순서 (av7): '!' = 야생 곡이 나오기 시작하는 프레임, 화면 번쩍 3번 (110ms 씩 흰색/꺼짐 = 660ms) 이 끝나고
//   어두워지는 순간 = 곡의 첫 타격 (wild 2.74초). safari.js 의 bubbleT · flashT 에 그대로 넣으면 됨, doneT 까지 기다린 뒤 잡기 장면.
export async function encounterCue(name = 'wild', ms = 1200) {
  const c = await bgmCue(name, ms);
  if (!c.music) sfx.scan();          // 음악 없이: 8비트 '짠' 으로 '!' 를 알림 (같은 시각표)
  return { music: c.music, bubbleT: c.start, flashT: c.hit - 660, cutT: c.hit, doneT: c.hit + 190 };
}
// 그 곡이 실제로 나오기 시작할 때까지 기다림 (최대 ms). 나오면 true, 음악 꺼짐·못 받음·시간 초과면 false
export function bgmReady(name, ms = 1500) {
  const until = performance.now() + ms;
  return new Promise((res) => {
    const look = () => {
      if (voice?.name === name && !voice.stopped) return res(true);
      if (!bgmOn || !ctx || performance.now() > until) return res(false);
      setTimeout(look, 40);
    };
    look();
  });
}
// 지금 나오는 곡(name)의 다음 박까지 남은 ms (minMs 이상). 첫 타격(hit) 전이면 그 타격. 그 곡이 안 나오면 null
export function bgmBeat(name, minMs = 0) {
  const tr = TRACKS[name];
  if (!ctx || ctx.state !== 'running' || voice?.name !== name || voice.stopped || !tr?.beat) return null;
  const hitAt = voice.t0 + tr.hit;                      // 처음 지나는 타격만 (반복 구간은 따지지 않음)
  const now = ctx.currentTime + minMs / 1000;
  const k = now <= hitAt ? 0 : Math.ceil((now - hitAt) / tr.beat - 1e-6);
  const lat = ctx.outputLatency || ctx.baseLatency || 0;   // 스피커로 나오기까지 걸리는 시간만큼 그림을 늦춤
  return Math.max(0, (hitAt + k * tr.beat - ctx.currentTime + lat) * 1000);
}

// 화면이 꺼지거나 다른 앱으로 가면 멈춤, 돌아오면 이어서 (iOS 는 터치해야 다시 켜질 수도 → unlockAudio 가 처리)
// ui8: visibilitychange · pageshow · focus · 터치가 한꺼번에 와도 resume 은 하나만 (resuming), 숨은 동안 resume 이 끝나면 다시 멈춤.
//   예전엔 숨기 → 보이기 → 숨기를 빨리 하면 (resume 이 끝나기 전 state = 'suspended' 라 suspend 를 건너뜀) 숨은 탭에서 음악이 계속 났음
function sleepCtx() { if (ctx && ctx.state !== 'closed') ctx.suspend?.().catch?.(() => {}); }
function wake() {
  if (!ctx || document.hidden) return;
  if (ctx.state === 'running') { kick(); return; }
  if (resuming) return;
  resuming = Promise.resolve(ctx.resume?.()).then(() => {
    resuming = null;
    if (document.hidden) { sleepCtx(); return; }
    if (bus) { const t = ctx.currentTime; bus.gain.cancelScheduledValues(t); bus.gain.setValueAtTime(0, t); bus.gain.linearRampToValueAtTime(BUS, t + 0.5); }
    kick();
  }, () => { resuming = null; });
}
// 같은 앱 창이 둘 (PC 에서 설치한 앱 창 + 브라우저 탭 · QR 링크로 연 새 창): 보이는/누른 창이 음악을 가져가고 다른 창은 조용히
function claim() { if (bgmOn && wanted()) chan?.postMessage({ claim: ME }); }
if (chan) chan.onmessage = (e) => { if (e.data?.claim && e.data.claim !== ME && !yielded) { yielded = true; kick(); } };
function front() { if (document.hidden) return; if (yielded) { yielded = false; kick(); } claim(); wake(); }
document.addEventListener('visibilitychange', () => {
  if (!ctx) return;
  if (document.hidden) { sleepCtx(); return; }
  front();
});
window.addEventListener('pageshow', () => { if (ctx) front(); });
window.addEventListener('focus', () => { if (ctx) front(); });

// 시험용 (개발자 도구 · 자동 시험): import('./js/sfx.js').then((m) => m.__bgm())
export const __bgm = () => ({ t: ctx ? +ctx.currentTime.toFixed(3) : 0, rot, ctx: ctx?.state ?? null, rate: ctx?.sampleRate, want: wanted(), playing: voice?.name ?? null, gain: voice ? +voice.g.gain.value.toFixed(3) : 0, loops: voice?.loops || 0, bgmOn, sfxOn, decoded: Object.keys(decoded), stack: stack.length, live: live.size, yielded });
