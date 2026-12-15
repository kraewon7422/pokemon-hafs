// 선생님 얼굴 그림 올리기.
//   --hd (v3, 지금 쓰는 것): tools/teacher_portrait.py 결과 out_hd/<종>.webp · <종>-s.webp (+ 크게 보기용 -z) → Storage 'sprites' 의 '<종>-hd<표시>.webp'
//        + species.portrait / portrait_shiny. 도감에서만 보임 (0063). 예전 도감 그림 · 예전 도트 얼굴 파일 ('<종>-t…png') 은 지움.
//   (옵션 없음, v2 옛 방식): out/<종>.png → species.sprite (모든 화면에 보임) — 지금은 쓰지 않음.
//
// 사용:
//   ADMIN_EMAIL=<운영자 아이디>@id.local ADMIN_PASSWORD=<비밀번호> node tools/upload_teacher_faces.mjs --hd            # out_hd/ 의 모든 그림
//   ... node tools/upload_teacher_faces.mjs --hd 35,36                 # 몇 종만 (species.id)
//   ... node tools/upload_teacher_faces.mjs --hd-reset 35,36           # 도감 얼굴 그림 빼기 (--hd-reset all = 선생님 폼 전부)
//   ... node tools/upload_teacher_faces.mjs --reset 35,36              # (v2) species.sprite 를 원래 공식 그림으로
// 그림 폴더: HAFS_PRIVATE (기본 C:/dev/projects/pokemon-hafs-private/teachers)
// ⚠ out_hd/ 에는 올릴 그림만 두기 — 숫자 이름 그림은 모두 올라감 (예전 그림은 다른 폴더로 치우기)
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const U = process.env.SUPA_URL || 'https://xubuctysllthwirusuln.supabase.co';
const KEY = process.env.SUPA_KEY || 'sb_publishable__nwfE6aqdvVdPCCvKu9IdA_qL5pbDAk';
const PRIV = process.env.HAFS_PRIVATE || 'C:/dev/projects/pokemon-hafs-private/teachers';
const args = process.argv.slice(2);
const mode = ['--hd', '--hd-reset', '--reset'].includes(args[0]) ? args[0] : 'v2';
const pick = (mode === 'v2' ? args[0] : args[1]) || '';
const HD = mode === '--hd' || mode === '--hd-reset';
const DIR = join(PRIV, HD ? 'out_hd' : 'out');
const EXT = HD ? 'webp' : 'png';

const login = await (await fetch(`${U}/auth/v1/token?grant_type=password`, {
  method: 'POST', headers: { apikey: KEY, 'Content-Type': 'application/json' },
  body: JSON.stringify({ email: process.env.ADMIN_EMAIL, password: process.env.ADMIN_PASSWORD }),
})).json();
if (!login.access_token) throw new Error('운영자 로그인 실패: ' + JSON.stringify(login));
const H = { apikey: KEY, Authorization: `Bearer ${login.access_token}` };

async function rest(path, opt = {}) {
  const r = await fetch(`${U}/rest/v1/${path}`, { ...opt, headers: { ...H, 'Content-Type': 'application/json', ...(opt.headers || {}) } });
  const t = await r.text();
  if (!r.ok) throw new Error(`${path} ${r.status} ${t}`);
  return t ? JSON.parse(t) : null;
}
const isPack = (p) => /^\d+-ps?\.(gif|png)$/.test(p || '');
const packOf = (sp) => { const ext = (sp.dex || 0) <= 649 ? 'gif' : 'png'; return { sprite: `${sp.id}-p.${ext}`, sprite_shiny: `${sp.id}-ps.${ext}` }; };
async function removeFiles(paths) {
  const list = paths.filter((p) => p && !isPack(p));
  if (!list.length) return;
  await fetch(`${U}/storage/v1/object/sprites`, { method: 'DELETE', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ prefixes: list }) });
}
// 예전 도트 얼굴 파일 ('<종>-t…png') — species 에서는 0063 이 이미 뺐고, Storage 에 남은 파일만 지움
async function oldDotFiles(id) {
  const r = await fetch(`${U}/storage/v1/object/list/sprites`, {
    method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ prefix: '', search: `${id}-t`, limit: 100 }),
  });
  if (!r.ok) return [];
  return (await r.json()).map((o) => o.name).filter((n) => new RegExp(`^${id}-ts?[0-9a-z]+\\.png$`).test(n));
}
const withZoom = (paths) => paths.filter(Boolean).flatMap((p) => [p, p.replace(/\.webp$/, '-z.webp')]);
async function upload(path, file) {
  const r = await fetch(`${U}/storage/v1/object/sprites/${path}`, {
    method: 'POST', headers: { ...H, 'Content-Type': `image/${EXT}`, 'cache-control': '31536000', 'x-upsert': 'false' }, body: readFileSync(file),
  });
  if (!r.ok) throw new Error(`upload ${path} ${r.status} ${await r.text()}`);
}

// 대상 종
let ids;
if (pick && pick !== 'all') ids = pick.split(',').map(Number);
else if (mode === '--reset' || mode === '--hd-reset') {
  const t = await rest('lines?form_kind=eq.teacher&select=species(id)');
  ids = t.flatMap((l) => l.species.map((s) => s.id));
} else ids = readdirSync(DIR).filter((f) => new RegExp(`^\\d+\\.${EXT}$`).test(f)).map((f) => Number(f.split('.')[0]));
const rows = await rest(`species?id=in.(${ids.join(',')})&select=id,dex,name,sprite,sprite_shiny,portrait,portrait_shiny,line_id`);
const byId = new Map(rows.map((r) => [r.id, r]));

let ok = 0; const fails = [];
for (const id of ids) {
  const sp = byId.get(id);
  if (!sp) { fails.push(`${id}: 종 없음`); continue; }
  try {
    if (mode === '--reset') {
      const back = id < 10000 ? packOf(sp) : { sprite: null, sprite_shiny: null };   // 0052 폼 종 = 같은 번호 그림판 칸
      await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify(back) });
      await removeFiles([sp.sprite, sp.sprite_shiny]);
    } else if (mode === '--hd-reset') {
      await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify({ portrait: null, portrait_shiny: null }) });
      await removeFiles(withZoom([sp.portrait, sp.portrait_shiny]));
    } else {
      const n = join(DIR, `${id}.${EXT}`), s = join(DIR, `${id}-s.${EXT}`);
      if (!existsSync(n)) throw new Error('그림 파일 없음');
      const tag = Date.now().toString(36);
      const pre = HD ? 'hd' : 't';
      const pn = `${id}-${pre}${tag}.${EXT}`, ps = existsSync(s) ? `${id}-${pre}s${tag}.${EXT}` : null;
      await upload(pn, n);
      if (ps) await upload(ps, s);
      if (HD) {   // 크게 보기용 큰 그림: 같은 이름 + '-z' (앱이 이름으로 찾음)
        for (const [path, file] of [[pn, n], [ps, s]]) {
          const zf = file.replace(/\.webp$/, '-z.webp');
          if (path && existsSync(zf)) await upload(path.replace(/\.webp$/, '-z.webp'), zf);
        }
      }
      if (HD) {
        await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify({ portrait: pn, portrait_shiny: ps }) });
        await removeFiles([...withZoom([sp.portrait, sp.portrait_shiny]), ...(await oldDotFiles(id))]);
      } else {
        await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify({ sprite: pn, sprite_shiny: ps }) });
        await removeFiles([sp.sprite, sp.sprite_shiny]);
      }
    }
    ok++;
    process.stdout.write(`\r${ok}/${ids.length}`);
  } catch (e) { fails.push(`${id} ${sp.name}: ${e.message}`); }
}
console.log(`\n${mode.includes('reset') ? '되돌림' : '올림'} ${ok}종, 실패 ${fails.length}`);
fails.forEach((f) => console.log('  ' + f));
