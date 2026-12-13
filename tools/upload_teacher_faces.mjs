// 선생님 얼굴 합성 그림 (tools/teacher_face.py 결과) → Storage 'sprites' + species.sprite / sprite_shiny.
// 운영자 페이지의 '선생님 얼굴 그림 올리기' 를 185종에 한꺼번에 하는 것과 같음 (예전 올린 그림은 지움).
//
// 사용:
//   ADMIN_EMAIL=<운영자 아이디>@id.local ADMIN_PASSWORD=<비밀번호> node tools/upload_teacher_faces.mjs            # out/ 의 모든 그림
//   ... node tools/upload_teacher_faces.mjs 35,36                    # 몇 종만 (species.id)
//   ... node tools/upload_teacher_faces.mjs --reset 35,36            # 원래 공식 그림으로 되돌리기 (--reset all = 선생님 폼 전부)
// 그림 폴더: HAFS_PRIVATE (기본 C:/dev/projects/pokemon-hafs-private/teachers) 의 out/<종 id>.png · <종 id>-s.png
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const U = process.env.SUPA_URL || 'https://xubuctysllthwirusuln.supabase.co';
const KEY = process.env.SUPA_KEY || 'sb_publishable__nwfE6aqdvVdPCCvKu9IdA_qL5pbDAk';
const DIR = join(process.env.HAFS_PRIVATE || 'C:/dev/projects/pokemon-hafs-private/teachers', 'out');
const args = process.argv.slice(2);
const reset = args[0] === '--reset';
const pick = (reset ? args[1] : args[0]) || '';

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
async function upload(path, file) {
  const r = await fetch(`${U}/storage/v1/object/sprites/${path}`, {
    method: 'POST', headers: { ...H, 'Content-Type': 'image/png', 'cache-control': '31536000', 'x-upsert': 'false' }, body: readFileSync(file),
  });
  if (!r.ok) throw new Error(`upload ${path} ${r.status} ${await r.text()}`);
}

// 대상 종
let ids;
if (pick && pick !== 'all') ids = pick.split(',').map(Number);
else if (reset) {
  const t = await rest('lines?form_kind=eq.teacher&select=species(id)');
  ids = t.flatMap((l) => l.species.map((s) => s.id));
} else ids = readdirSync(DIR).filter((f) => /^\d+\.png$/.test(f)).map((f) => Number(f.slice(0, -4)));
const rows = await rest(`species?id=in.(${ids.join(',')})&select=id,dex,name,sprite,sprite_shiny,line_id`);
const byId = new Map(rows.map((r) => [r.id, r]));

let ok = 0; const fails = [];
for (const id of ids) {
  const sp = byId.get(id);
  if (!sp) { fails.push(`${id}: 종 없음`); continue; }
  try {
    if (reset) {
      const back = id < 10000 ? packOf(sp) : { sprite: null, sprite_shiny: null };   // 0052 폼 종 = 같은 번호 그림판 칸
      await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify(back) });
    } else {
      const n = join(DIR, `${id}.png`), s = join(DIR, `${id}-s.png`);
      if (!existsSync(n)) throw new Error('그림 파일 없음');
      const tag = Date.now().toString(36);
      const pn = `${id}-t${tag}.png`, ps = existsSync(s) ? `${id}-ts${tag}.png` : null;
      await upload(pn, n);
      if (ps) await upload(ps, s);
      await rest(`species?id=eq.${id}`, { method: 'PATCH', body: JSON.stringify({ sprite: pn, sprite_shiny: ps }) });
    }
    await removeFiles([sp.sprite, sp.sprite_shiny]);
    ok++;
    process.stdout.write(`\r${ok}/${ids.length}`);
  } catch (e) { fails.push(`${id} ${sp.name}: ${e.message}`); }
}
console.log(`\n${reset ? '되돌림' : '올림'} ${ok}종, 실패 ${fails.length}`);
fails.forEach((f) => console.log('  ' + f));
