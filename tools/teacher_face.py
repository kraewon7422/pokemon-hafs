"""선생님 얼굴 → 선생님 폼 포켓몬 그림 (스타일 B: 포켓몬 머리에 선생님 얼굴을 도트로 합성).

사진은 저장소 밖에 둠 (저장소가 공개라서 절대 커밋하지 않음):
  C:/dev/projects/pokemon-hafs-private/teachers/
    <이름>_정면.jpg   <이름>_측면.jpg      (jpg · png · heic 아닌 것)
    map.csv          이름,계열번호        (예: 홍길동,12  → 12번 계열 '물리 선생님' 의 모든 단계)

쓰는 법:
  python tools/teacher_face.py                     # map.csv 전부 → out/ 에 그림 + 한눈에 보기 (sheet.png)
  python tools/teacher_face.py --only 홍길동       # 한 사람만
  python tools/teacher_face.py --demo [--lines all] # 사진 없이 시험 (skimage 견본 얼굴)
결과: <private>/out/<계열>-<종 id>.png (보통) · <종 id>-s.png (색이 다른) + sheet.png
조정: tools/teacher_face_anchors.json  {"<종 id>": {"hx", "hy": 머리 가운데 (96 칸), "d": 머리 지름, "dx", "dy", "scale", "view": "side"|"front", "flip"}}
      (얼굴 위치 · 크기 · 정면/측면을 종마다 손봄. 사진 없이 위치만 담김 → 저장소에 둬도 됨)
올리기: node tools/upload_teacher_faces.mjs   (out/ 의 그림을 Storage 'sprites' 에 올리고 species.sprite/sprite_shiny 를 바꿈)
"""
import argparse, csv, json, os, sys
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.environ.get('HAFS_PRIVATE', 'C:/dev/projects/pokemon-hafs-private/teachers')
ANCHORS = os.path.join(ROOT, 'tools', 'teacher_face_anchors.json')
CELL = 96

# ---------- 포켓몬 그림 (그림판 pk-*.webp 에서 잘라 옴) ----------
def load_index():
    s = open(os.path.join(ROOT, 'web', 'sprites', 'pk-index.js'), encoding='utf-8').read()
    return json.loads(s[s.index('{'):s.rindex('}') + 1])

_sheets = {}
def base_sprite(idx, sp, shiny=False):
    e = idx['s' if shiny else 'n'].get(str(sp))
    if not e: return None
    sh, x, y, w, h = e
    if sh not in _sheets:
        _sheets[sh] = Image.open(os.path.join(ROOT, 'web', 'sprites', idx['sheets'][sh])).convert('RGBA')
    return _sheets[sh].crop((x, y, x + w, y + h))

# ---------- 얼굴 찾기 ----------
CASC = cv2.data.haarcascades
_front = cv2.CascadeClassifier(CASC + 'haarcascade_frontalface_default.xml')
_profile = cv2.CascadeClassifier(CASC + 'haarcascade_profileface.xml')

def _biggest(rects):
    return max(rects, key=lambda r: r[2] * r[3]) if len(rects) else None

def find_face(bgr, view):
    """(x, y, w, h, faces_left) — faces_left: 얼굴이 그림 왼쪽을 보는지 (측면일 때)."""
    g = cv2.equalizeHist(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY))
    md = max(40, min(g.shape) // 10)
    if view == 'side':
        r = _biggest(_profile.detectMultiScale(g, 1.08, 5, minSize=(md, md)))
        if r is not None: return (*r, True)                       # 이 cascade 는 왼쪽을 보는 옆얼굴
        gf = cv2.flip(g, 1)
        r = _biggest(_profile.detectMultiScale(gf, 1.08, 5, minSize=(md, md)))
        if r is not None:
            x, y, w, h = r
            return (g.shape[1] - x - w, y, w, h, False)
    r = _biggest(_front.detectMultiScale(g, 1.08, 5, minSize=(md, md)))
    if r is not None: return (*r, None)
    return None

def cut_head(bgr, face):
    """얼굴 + 머리카락을 잘라 배경을 지운 RGBA (PIL)."""
    x, y, w, h, _ = face
    H, W = bgr.shape[:2]
    x0, x1 = max(0, int(x - w * .28)), min(W, int(x + w * 1.28))
    y0, y1 = max(0, int(y - h * .45)), min(H, int(y + h * 1.12))
    crop = bgr[y0:y1, x0:x1].copy()
    ch, cw = crop.shape[:2]
    # GrabCut: 가운데 타원 = 확실히 사람, 둘레 = 아마 배경
    mask = np.full((ch, cw), cv2.GC_PR_BGD, np.uint8)
    cv2.ellipse(mask, (cw // 2, int(ch * .52)), (int(cw * .40), int(ch * .47)), 0, 0, 360, cv2.GC_PR_FGD, -1)
    cv2.ellipse(mask, (int(x + w / 2 - x0), int(y + h / 2 - y0)), (int(w * .30), int(h * .36)), 0, 0, 360, cv2.GC_FGD, -1)
    try:
        bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(crop, mask, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
        alpha = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    except cv2.error:
        alpha = np.zeros((ch, cw), np.uint8)
        cv2.ellipse(alpha, (cw // 2, int(ch * .52)), (int(cw * .42), int(ch * .48)), 0, 0, 360, 255, -1)
    # 머리 모양으로 다듬기: 바깥 타원 밖은 지우고, 가장 큰 덩어리만
    lim = np.zeros_like(alpha)
    cv2.ellipse(lim, (cw // 2, int(ch * .5)), (int(cw * .5), int(ch * .5)), 0, 0, 360, 255, -1)
    alpha &= lim
    n, lab, st, _ = cv2.connectedComponentsWithStats(alpha)
    if n > 1:
        alpha = np.where(lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2RGBA)
    rgba[..., 3] = alpha
    return Image.fromarray(rgba)

# ---------- 도트로 ----------
def pixelize(head, width, colors=14):
    w = max(8, int(width))
    h = max(8, round(head.height * w / head.width))
    small = head.resize((w, h), Image.LANCZOS)
    a = np.array(small)
    alpha = a[..., 3] >= 140
    rgb = Image.fromarray(a[..., :3])
    # 색 줄이기 + 살짝 진하게 (게임 도트처럼)
    q = rgb.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    q = np.array(q).astype(np.int16)
    q = np.clip((q - 128) * 1.12 + 128 + 4, 0, 255).astype(np.uint8)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = q
    out[..., 3] = np.where(alpha, 255, 0)
    # 1px 테두리 (원래 포켓몬 그림과 같은 진한 윤곽)
    pad = np.zeros((h + 2, w + 2, 4), np.uint8)
    pad[1:-1, 1:-1] = out
    m = pad[..., 3] > 0
    ring = (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & ~m
    pad[ring] = (40, 32, 40, 255)
    return Image.fromarray(pad)

# ---------- 머리 자리 찾기 ----------
def head_anchor(sprite):
    """(가운데 x, 얼굴 위 y, 알맞은 얼굴 폭) — 불투명 부분 위쪽 띠에서 추정."""
    a = np.array(sprite)[..., 3] > 0
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    hgt = bot - top + 1
    band = a[top: top + max(3, int(hgt * .35))]
    bys, bxs = np.nonzero(band)
    cx = float(bxs.mean())
    # 위쪽 띠에서 가장 넓은 줄의 폭 ≈ 머리 폭
    widths = [(int(np.ptp(r.nonzero()[0])) + 1) if r.any() else 0 for r in band]
    head_w = float(np.percentile([w for w in widths if w], 80)) if any(widths) else sprite.width * .5
    face_w = min(sprite.width * .62, max(14.0, head_w * .78))
    return cx, float(top), face_w

def compose(sprite, face_src, anchor, adj):
    canvas = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    ox = (CELL - sprite.width) // 2
    oy = max(0, CELL - sprite.height - 2)
    canvas.alpha_composite(sprite, (ox, oy))
    if 'hx' in adj:
        # 손으로 정한 머리 자리 (96 칸 좌표: 가운데 hx, hy · 머리 지름 d)
        f = pixelize(face_src, adj['d'] * 1.2 * adj.get('scale', 1.0))
        if adj.get('flip'): f = f.transpose(Image.FLIP_LEFT_RIGHT)
        fx = int(round(adj['hx'] - f.width / 2 + adj.get('dx', 0)))
        fy = int(round(adj['hy'] - f.height * .56 + adj.get('dy', 0)))
        fx = min(max(fx, 0), CELL - f.width); fy = min(max(fy, 0), CELL - f.height)
        canvas.alpha_composite(f, (fx, fy))
        return canvas
    cx, top, face_w = anchor
    face_w *= adj.get('scale', 1.0)
    f = pixelize(face_src, face_w)
    if adj.get('flip'): f = f.transpose(Image.FLIP_LEFT_RIGHT)
    fx = int(round(ox + cx - f.width / 2 + adj.get('dx', 0)))
    fy = int(round(oy + top - f.height * .12 + adj.get('dy', 0)))
    fx = min(max(fx, 0), CELL - f.width); fy = min(max(fy, 0), CELL - f.height)
    canvas.alpha_composite(f, (fx, fy))
    return canvas

# ---------- 실행 ----------
def read_photo(path):
    data = np.fromfile(path, np.uint8)                   # 한글 경로
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None: raise SystemExit(f'사진을 못 읽음: {path}')
    s = 1600 / max(img.shape[:2])
    return cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else img

def photo_of(name, kind):
    for ext in ('jpg', 'jpeg', 'png', 'webp', 'JPG', 'JPEG', 'PNG'):
        p = os.path.join(PRIVATE, f'{name}_{kind}.{ext}')
        if os.path.exists(p): return p
    return None

def species_of(line):
    """map.csv 계열 → 종 목록 (tools/teacher_lines.json: DB 에서 뽑아 둔 선생님 폼 종)."""
    j = json.load(open(os.path.join(PRIVATE, 'teacher_lines.json'), encoding='utf-8'))
    return [r for r in j if r['line'] == line]

def heads_for(name, demo=False):
    """{'front': RGBA, 'side': RGBA(왼쪽을 보게)} — 없는 쪽은 다른 쪽으로 채움."""
    out = {}
    if demo:
        from skimage import data
        bgr = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
        f = find_face(bgr, 'front')
        out['front'] = cut_head(bgr, f)
    else:
        for kind, view in (('정면', 'front'), ('측면', 'side')):
            p = photo_of(name, kind)
            if not p: continue
            bgr = read_photo(p)
            f = find_face(bgr, view)
            if f is None:
                print(f'  ! {name} {kind}: 얼굴을 못 찾음 → 이 사진은 건너뜀'); continue
            head = cut_head(bgr, f)
            if view == 'side' and f[4] is False: head = head.transpose(Image.FLIP_LEFT_RIGHT)
            out[view] = head
    if 'front' not in out and 'side' in out: out['front'] = out['side']
    if 'side' not in out and 'front' in out: out['side'] = out['front']
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only'); ap.add_argument('--demo', action='store_true')
    ap.add_argument('--lines', help='--demo 때 시험할 계열 (쉼표)', default='1,12,21,32,61,69')
    a = ap.parse_args()
    idx = load_index()
    adj_all = json.load(open(ANCHORS, encoding='utf-8')) if os.path.exists(ANCHORS) else {}
    outdir = os.path.join(PRIVATE, 'out'); os.makedirs(outdir, exist_ok=True)
    jobs = []
    if a.demo:
        if a.lines == 'all':
            j = json.load(open(os.path.join(PRIVATE, 'teacher_lines.json'), encoding='utf-8'))
            jobs = [('견본', l) for l in sorted({r['line'] for r in j})]
        else:
            jobs = [('견본', int(x)) for x in a.lines.split(',')]
    else:
        with open(os.path.join(PRIVATE, 'map.csv'), encoding='utf-8-sig') as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[1].strip().isdigit():
                    if a.only and row[0].strip() != a.only: continue
                    jobs.append((row[0].strip(), int(row[1])))
    made = []
    cache = {}
    for name, line in jobs:
        if name not in cache: cache[name] = heads_for(name, a.demo)
        heads = cache[name]
        if not heads: print(f'! {name}: 쓸 사진 없음'); continue
        for r in species_of(line):
            sp = r['sp']
            adj = adj_all.get(str(sp), {})
            view = adj.get('view', 'front')
            for shiny in (False, True):
                base = base_sprite(idx, sp, shiny)
                if base is None: print(f'  ! 종 {sp} 그림 없음'); break
                img = compose(base, heads[view], head_anchor(base), adj)
                fn = f'{sp}-s.png' if shiny else f'{sp}.png'
                img.save(os.path.join(outdir, fn))
                if not shiny: made.append((f'{name} · {line} · {r["name"]}', img, base))
            print(f'  {name} → 계열 {line} {r["name"]} (종 {sp})')
    # 한눈에 보기: 원래 | 합성 (2배)
    if made:
        cols = 6
        rows = (len(made) + cols - 1) // cols
        sheet = Image.new('RGBA', (cols * CELL * 4, rows * CELL * 2), (232, 240, 232, 255))
        for i, (_, img, base) in enumerate(made):
            x, y = (i % cols) * CELL * 4, (i // cols) * CELL * 2
            b = Image.new('RGBA', (CELL, CELL)); b.alpha_composite(base, ((CELL - base.width) // 2, CELL - base.height - 2))
            sheet.alpha_composite(b.resize((CELL * 2, CELL * 2), Image.NEAREST), (x, y))
            sheet.alpha_composite(img.resize((CELL * 2, CELL * 2), Image.NEAREST), (x + CELL * 2, y))
        sheet.save(os.path.join(outdir, 'sheet.png'))
        print(f'완료 {len(made)}종 → {outdir}  (sheet.png 로 확인)')

if __name__ == '__main__':
    main()
