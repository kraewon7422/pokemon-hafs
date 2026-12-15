"""선생님 얼굴 → 선생님 폼 포켓몬 그림 (스타일 B v2: 포켓몬 얼굴 자리에 선생님 얼굴을 도트로 합성 + 볼터치).

사진 · 이름은 저장소 밖에만 둠 (저장소가 공개라서 절대 커밋하지 않음):
  <private> = C:/dev/projects/pokemon-hafs-private/teachers  (환경 변수 HAFS_PRIVATE 로 바꿀 수 있음)
    faces.json          {"이름": {"front": 사진, "side": 사진, "front_box": [x,y,w,h], "side_box": [...], "side_dir": "L"|"R"}}
                        (사진 경로는 <private> 기준 · 상자 = 긴 변 1800px 로 줄인 사진에서 얼굴 상자 — 사진 고르기는 사람이 함)
    teacher_lines.json  [{"line", "sp", "stage", "name", "dex", "form_of", "teacher"}]  (DB 에서 뽑은 선생님 폼 종)

쓰는 법:
  python tools/teacher_face_v2.py                 # 모든 종 → <private>/out/<종>.png · <종>-s.png + sheet.png (원래 | 합성)
  python tools/teacher_face_v2.py --only 홍길동   # 한 선생님만
  python tools/teacher_face_v2.py --sp 31,32      # 몇 종만
  python tools/teacher_face_v2.py --heads         # 잘라 낸 머리만 크게 (out/heads.png) — 사진 · 상자 확인용
조정: tools/teacher_face_anchors.json  {"<종 id>": {"box": [x0,y0,x1,y1], "view": "front"|"left"|"right", "use": "front"|"side",
        "k": 얼굴 폭 / 상자 폭 (기본 0.95), "dx", "dy", "blush": false}}
      box = 96 칸 그림에서 포켓몬 얼굴 (눈 · 입) 이 있는 곳 — 선생님 얼굴이 그 자리를 덮음. 사진 없이 숫자만 → 저장소에 둬도 됨.
      view = 포켓몬이 보는 쪽 (left/right 면 옆얼굴 사진을 그쪽을 보게 돌림), use 로 사진을 직접 고를 수 있음.
올리기: node tools/upload_teacher_faces.mjs   (out/ 의 그림 → Storage 'sprites' + species.sprite/sprite_shiny)
"""
import argparse, json, os
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.environ.get('HAFS_PRIVATE', 'C:/dev/projects/pokemon-hafs-private/teachers')
ANCHORS = os.path.join(ROOT, 'tools', 'teacher_face_anchors.json')
CELL = 96
OUTLINE = (40, 32, 40, 255)
BLUSH = (255, 110, 150)

# ---------- 포켓몬 그림 (그림판 pk-*.webp 에서 잘라 옴) ----------
def load_index():
    s = open(os.path.join(ROOT, 'web', 'sprites', 'pk-index.js'), encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])

_sheets = {}
def base_sprite(idx, ids, shiny=False):
    """ids 중 그림판에 있는 첫 종의 그림 (선생님 폼 40001+ 은 같은 번호의 일반 폼 = form_of)."""
    for sp in ids:
        e = sp and idx['s' if shiny else 'n'].get(str(sp))
        if e:
            sh, x, y, w, h = e
            if sh not in _sheets:
                _sheets[sh] = Image.open(os.path.join(ROOT, 'web', 'sprites', idx['sheets'][sh])).convert('RGBA')
            return _sheets[sh].crop((x, y, x + w, y + h))
    return None

def on_canvas(sprite):
    """앱과 같은 자리: 96 칸 가운데 · 바닥에서 2px 위."""
    c = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    c.alpha_composite(sprite, ((CELL - sprite.width) // 2, max(0, CELL - sprite.height - 2)))
    return c

# ---------- 사진 → 머리 (배경 지움 · 보정) ----------
def read_photo(path):
    im = ImageOps.exif_transpose(Image.open(os.path.join(PRIVATE, path))).convert('RGB')
    s = 1800 / max(im.size)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if s < 1 else im

_rembg = None
def _grabcut(rgb, init):
    """GrabCut: init = 255 (아마 사람) / 0 (아마 배경), 테두리는 확실히 배경."""
    h, w = init.shape
    mask = np.where(init > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
    b = max(2, min(h, w) // 40)
    mask[:b], mask[:, :b], mask[:, -b:] = cv2.GC_BGD, cv2.GC_BGD, cv2.GC_BGD   # 아래 테두리는 그대로 (목 · 어깨가 닿음, 턱 아래는 cut_head 가 자름)
    try:
        bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), mask, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return init
    return np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

def person_mask(rgb, face, nose=None):
    """배경 지우기: rembg (isnet, 있으면) 로 첫 모양 → GrabCut 으로 다듬기. rembg 가 거의 비면 얼굴 타원에서 시작.
    face = (x, y, w, h) 이 그림 안의 얼굴 상자 — 얼굴 가운데는 늘 사람으로 둠.
    nose = 'L' / 'R' (옆얼굴: 코가 있는 쪽) → 상자 안 코 앞은 배경이라 '늘 사람' 자리를 귀 쪽으로 옮김."""
    global _rembg
    h, w = rgb.shape[:2]
    init = None
    try:
        if _rembg is None:
            from rembg import new_session
            _rembg = new_session('isnet-anime')
        from rembg import remove
        init = (np.array(remove(Image.fromarray(rgb), session=_rembg, only_mask=True)) > 127).astype(np.uint8) * 255
    except Exception:
        pass
    x, y, fw, fh = face
    core = np.zeros((h, w), np.uint8)
    cx = x + fw * {'L': .62, 'R': .38}.get(nose, .5)
    cv2.ellipse(core, (int(cx), int(y + fh * .5)), (int(fw * (.22 if nose else .34)), int(fh * .40)), 0, 0, 360, 255, -1)
    if init is None or (init & core).sum() < core.sum() * .5:      # rembg 가 얼굴을 못 잡음 → 머리 모양 타원에서
        init = np.zeros((h, w), np.uint8)
        cv2.ellipse(init, (int(cx), int(y + fh * .3)), (int(fw * .62), int(fh * .85)), 0, 0, 360, 255, -1)
    m = _grabcut(rgb, init)
    return m | core

def retouch(rgb, person):
    """가벼운 '뽀샵': 피부 매끈 (양방향 필터) · 색 균형 · 밝기 · 채도 · 또렷하게.
    색 균형은 배경이 흰 벽 (채도 낮음) 일 때만 그 벽을 회색으로 맞춰서 (반만) — 나무 벽 등 색 있는 배경은 그대로."""
    x = cv2.bilateralFilter(rgb, 9, 45, 9)
    x = x.astype(np.float32)
    bg = x[person == 0]
    if bg.size:
        mean = np.median(bg, 0)
        if (mean.max() - mean.min()) / max(1, mean.max()) < .16:
            x *= (1 + .5 * (mean.mean() / np.maximum(mean, 1) - 1))
    lo, hi = np.percentile(x, 1), np.percentile(x, 99.5)  # 대비 펴기 + 조금 밝게
    x = (x - lo) / max(1, hi - lo) * 255 * 1.03 + 6
    x = np.clip(x, 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] *= 1.18
    x = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
    blur = cv2.GaussianBlur(x, (0, 0), 3)
    return cv2.addWeighted(x, 1.6, blur, -.6, 0)          # 언샤프: 줄였을 때 눈 · 안경이 남게

def cut_head(photo, box, side, nose=None):
    """(RGBA 머리, 머리 안의 얼굴 상자) — 머리카락 위까지, 아래는 턱 조금 밑에서 자름."""
    x, y, w, h = box
    W, H = photo.size
    x0, x1 = max(0, int(x - w * (.55 if side else .42))), min(W, int(x + w * (1.55 if side else 1.42)))
    y0, y1 = max(0, int(y - h * .62)), min(H, int(y + h * 1.25))
    rgb = np.array(photo.crop((x0, y0, x1, y1)))
    m = person_mask(rgb, (x - x0, y - y0, w, h), nose if side else None)
    # 머리 모양 타원 안만 (위 = 머리카락 끝, 아래 = 턱이 둥글게): 목 · 어깨 · 긴 머리 끝 · 부푼 머리를 덜어냄
    fx = x - x0 + w * ({'L': .58, 'R': .42}.get(nose, .5) if side else .5)
    lim = np.zeros_like(m)
    cv2.ellipse(lim, (int(fx), int(y - y0 + h * .34)), (int(w * (.80 if side else .74)), int(h * .80)), 0, 0, 360, 255, -1)
    m &= lim
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1: m = np.where(lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    out = np.dstack([retouch(rgb, m), m])
    return Image.fromarray(out), (x - x0, y - y0, w, h)

def heads_for(name, info):
    """{'front': (RGBA, 얼굴상자), 'side': (RGBA 왼쪽을 보게, 얼굴상자)} — side_dir = 원래 사진에서 보는 쪽 (L/R)."""
    out = {}
    for kind in ('front', 'side'):
        if not info.get(kind): continue
        head, fb = cut_head(read_photo(info[kind]), info[kind + '_box'], kind == 'side', info.get('side_dir', 'L'))
        if kind == 'side' and info.get('side_dir', 'L') == 'R':
            head = head.transpose(Image.FLIP_LEFT_RIGHT)
            fb = (head.width - fb[0] - fb[2], fb[1], fb[2], fb[3])
        out[kind] = (head, fb)
    if 'side' not in out and 'front' in out: out['side'] = out['front']
    return out

# ---------- 도트로 + 볼터치 ----------
def pixelize(head, fbox, face_px, kind, blush=True, colors=18):
    """얼굴 폭이 face_px 가 되게 줄인 도트 머리 (1px 윤곽 포함) + 그 안의 얼굴 상자 (도트 좌표)."""
    s = face_px / fbox[2]
    w, h = max(6, round(head.width * s)), max(6, round(head.height * s))
    a = np.array(head.resize((w, h), Image.LANCZOS))
    alpha = a[..., 3] >= 128
    q = Image.fromarray(np.ascontiguousarray(a[..., :3])).quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    rgb = np.array(q).astype(np.float32)
    fx, fy, fw, fh = (v * s for v in fbox)
    if blush:   # 볼터치: 정면 = 양쪽 볼, 옆얼굴 = 보이는 볼 하나 (코 쪽이 왼쪽)
        cheeks = [(fx + fw * .22, fy + fh * .68), (fx + fw * .78, fy + fh * .68)] if kind == 'front' else [(fx + fw * .52, fy + fh * .68)]
        rx, ry = max(1.0, fw * .10), max(.7, fh * .045)
        yy, xx = np.mgrid[0:h, 0:w]
        for cx, cy in cheeks:
            d = ((xx + .5 - cx) / rx) ** 2 + ((yy + .5 - cy) / ry) ** 2
            k = (np.clip(1.25 - d, 0, 1) * .55)[..., None] * alpha[..., None]
            rgb = rgb * (1 - k) + np.array(BLUSH, np.float32) * k
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    out[1:-1, 1:-1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[1:-1, 1:-1, 3] = np.where(alpha, 255, 0)
    m = out[..., 3] > 0
    ring = (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & ~m
    out[ring] = OUTLINE
    return Image.fromarray(out), (fx + 1, fy + 1, fw, fh)

def compose(sprite, heads, adj, blush=True):
    canvas = on_canvas(sprite)
    x0, y0, x1, y1 = adj['box']
    view = adj.get('view', 'front')
    kind = adj.get('use') or ('front' if view == 'front' else 'side')
    head, fb = heads[kind]
    if view == 'right':
        head = head.transpose(Image.FLIP_LEFT_RIGHT); fb = (head.width - fb[0] - fb[2], fb[1], fb[2], fb[3])
    face_px = (x1 - x0) * adj.get('k', .95)
    f, (fx, fy, fw, fh) = pixelize(head, fb, face_px, kind, blush and adj.get('blush', True))
    # 얼굴 상자 가운데 = 포켓몬 얼굴 상자 가운데 (+ dx, dy). 96 칸 밖으로 나간 부분은 잘림
    px = round((x0 + x1) / 2 - (fx + fw / 2) + adj.get('dx', 0))
    py = round((y0 + y1) / 2 - (fy + fh / 2) + adj.get('dy', 0))
    layer = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    layer.paste(f, (px, py), f)
    canvas.alpha_composite(layer)
    return canvas

# ---------- 실행 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only'); ap.add_argument('--sp'); ap.add_argument('--heads', action='store_true')
    ap.add_argument('--no-blush', action='store_true')
    a = ap.parse_args()
    faces = json.load(open(os.path.join(PRIVATE, 'faces.json'), encoding='utf-8'))
    rows = json.load(open(os.path.join(PRIVATE, 'teacher_lines.json'), encoding='utf-8'))
    anchors = json.load(open(ANCHORS, encoding='utf-8'))
    outdir = os.path.join(PRIVATE, 'out'); os.makedirs(outdir, exist_ok=True)
    if a.only: rows = [r for r in rows if r['teacher'] == a.only]
    if a.sp: rows = [r for r in rows if str(r['sp']) in a.sp.split(',')]
    cache = {}
    def heads(name):
        if name not in cache: cache[name] = heads_for(name, faces[name])
        return cache[name]
    if a.heads:   # 머리만 크게 보기 (위: 정면, 아래: 옆 — 왼쪽을 보게 돌린 것) + 도트 미리보기
        names = sorted({r['teacher'] for r in rows})
        sheet = Image.new('RGBA', (len(names) * 240, 520), (200, 220, 200, 255))
        for i, n in enumerate(names):
            for j, kind in enumerate(('front', 'side')):
                h, fb = heads(n)[kind]
                t = h.copy(); ImageDraw.Draw(t).rectangle([fb[0], fb[1], fb[0] + fb[2], fb[1] + fb[3]], outline=(255, 0, 0, 255), width=2)
                t.thumbnail((230, 250)); sheet.alpha_composite(t, (i * 240 + 5, j * 260 + 5))
                p, _ = pixelize(h, fb, 26, kind); p = p.resize((p.width * 3, p.height * 3), Image.NEAREST)
                sheet.alpha_composite(p, (i * 240 + 240 - p.width - 2, j * 260 + 250 - p.height))
        sheet.save(os.path.join(outdir, 'heads.png')); print('heads.png'); return
    idx = load_index()
    made = []
    for r in rows:
        sp = r['sp']; adj = anchors.get(str(sp))
        if not adj: print(f'  ! 종 {sp} {r["name"]}: anchors 없음 → 건너뜀'); continue
        hs = heads(r['teacher'])
        for shiny in (False, True):
            base = base_sprite(idx, [sp, r.get('form_of')], shiny)
            if base is None: print(f'  ! 종 {sp} {"반짝 " if shiny else ""}그림 없음'); continue
            img = compose(base, hs, adj, not a.no_blush)
            img.save(os.path.join(outdir, f'{sp}-s.png' if shiny else f'{sp}.png'))
            if not shiny: made.append((r, img, on_canvas(base)))
        print(f'  {r["teacher"]} → {r["name"]} (종 {sp}, {adj.get("view", "front")})')
    if made:   # 한눈에 보기: 원래 | 합성 (3배)
        cols, Z = 4, 3
        rows_n = (len(made) + cols - 1) // cols
        sheet = Image.new('RGBA', (cols * CELL * Z * 2 + cols * 8, rows_n * (CELL * Z + 20)), (236, 242, 236, 255))
        d = ImageDraw.Draw(sheet)
        for i, (r, img, base) in enumerate(made):
            x, y = (i % cols) * (CELL * Z * 2 + 8), (i // cols) * (CELL * Z + 20)
            sheet.alpha_composite(base.resize((CELL * Z, CELL * Z), Image.NEAREST), (x, y + 20))
            sheet.alpha_composite(img.resize((CELL * Z, CELL * Z), Image.NEAREST), (x + CELL * Z, y + 20))
            d.text((x + 4, y + 4), f'{r["sp"]}', fill=(0, 0, 0, 255))
        sheet.save(os.path.join(outdir, 'sheet.png'))
        print(f'완료 {len(made)}종 → {outdir}')

if __name__ == '__main__':
    main()
