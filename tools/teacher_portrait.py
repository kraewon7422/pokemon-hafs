"""선생님 얼굴 → 도감용 고화질 그림 (v3 '왕머리 스티커'): 도트 포켓몬 몸 (8배) + 사진 화질 그대로의 선생님 머리.

v2 (tools/teacher_face_v2.py) 는 얼굴을 96칸 도트로 줄여서 이목구비가 안 보였음 → v3 은 얼굴을 사진 화질로 둠.
이 그림은 도감에서만 씀 (species.portrait). 배틀 · 미니게임 · 카드 등은 원래 포켓몬 그림 (species.sprite = null).

사진 · 이름은 저장소 밖에만 둠 (저장소가 공개라서 절대 커밋하지 않음):
  <private>/teachers/faces.json · teacher_lines.json  (teacher_face_v2.py 설명 참고)
  <private>/models/selfie_multiclass_256x256.tflite · face_landmarker.task  (Google MediaPipe 공식 모델)

순서 (다른 머리 합성 도구들과 같은 방식):
  1. 영역 나누기: MediaPipe 다중 분할 → 머리카락 + 얼굴 피부 (+ 귀) 만, 목 · 옷 · 배경은 뺌
  2. 가장자리: 가이드 필터로 사진 결을 따라 부드럽게
  3. 가벼운 보정: 밝기 · 흰색 맞추기, 피부만 살짝 매끈 (눈 · 눈썹 · 입은 손대지 않음), 볼터치
  4. 스티커: 흰 테두리 + 포켓몬 외곽선 색의 얇은 선 + 몸 위 그림자
  5. 합성: 포켓몬 얼굴 자리 (anchors box) 를 덮게, 조금 크게 (왕머리)

쓰는 법:
  python tools/teacher_portrait.py               # 모든 종 → <private>/teachers/out_hd/<종>.webp · <종>-s.webp + sheet_hd.jpg
  python tools/teacher_portrait.py --only 홍길동 # 한 선생님만
  python tools/teacher_portrait.py --sp 31,32    # 몇 종만
  python tools/teacher_portrait.py --heads       # 오려 낸 머리만 (out_hd/heads.jpg)
조정: tools/teacher_face_anchors.json 의 종마다 (v2 값 + v3 값)
  "hk": 머리 크기 배율 (기본 1.3 — 얼굴 폭 = 포켓몬 얼굴 상자 폭 × hk), "hx", "hy": 위치 (96칸 기준 px), "rot": 기울기 (도)
결과: <종>.webp (512, 도감) + <종>-z.webp (1400, 크게 보기), 반짝이는 -s
올리기: node tools/upload_teacher_faces.mjs --hd
"""
import argparse, json, os
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageDraw, ImageFilter
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

from teacher_face_v2 import load_index, base_sprite, on_canvas, ROOT, ANCHORS, CELL

PRIV = os.environ.get('HAFS_PRIVATE_ROOT', 'C:/dev/projects/pokemon-hafs-private')
TEACH = os.path.join(PRIV, 'teachers')
MODELS = os.path.join(PRIV, 'models')
Z = 16                     # 포켓몬 몸 확대 배율 (96 → 1536) — 크게 보기에서도 또렷하게
HK = 1.3                   # 왕머리 기본 배율
OUT_MAX = 1400             # 크게 보기 그림 (-z) 긴 변
OUT_SMALL = 512            # 도감 그림 긴 변 (목록 · 자세히)
BLUSH = np.array([255, 112, 140], np.float32)
INK = (44, 34, 46)         # 스티커 바깥 선 (포켓몬 도트 외곽선 색과 비슷)

# ---------- 모델 ----------
_seg = _lm = None
def models():
    global _seg, _lm
    if _seg is None:
        _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(MODELS, 'selfie_multiclass_256x256.tflite')),
            output_confidence_masks=True, output_category_mask=False))
        _lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(MODELS, 'face_landmarker.task')), num_faces=1))
    return _seg, _lm

# 얼굴 기준점 번호 (MediaPipe 468점)
EYE_L = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
EYE_R = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
BROW_L = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
BROW_R = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
NOSE = [98, 97, 2, 326, 327, 294, 278, 344, 440, 275, 4, 45, 220, 115, 48, 64]
CHEEK = (50, 280)          # 볼 (광대 아래)

# ---------- 사진 → 머리 ----------
def load_photo(rel):
    return np.array(ImageOps.exif_transpose(Image.open(os.path.join(TEACH, rel))).convert('RGB'))

def head_cut(name, info, kind):
    """사진 원본 화질 머리 → dict(rgba, face=(cx, cy, w), cheeks=[(x,y,r)], skin=마스크)  (옆얼굴은 왼쪽을 보게 돌림)."""
    img = load_photo(info[kind])
    H, W = img.shape[:2]
    s = max(W, H) / 1800
    bx, by, bw, bh = [v * s for v in info[kind + '_box']]
    x0, y0 = max(0, int(bx - bw * 1.3)), max(0, int(by - bh * 1.4))
    x1, y1 = min(W, int(bx + bw * 2.3)), min(H, int(by + bh * 2.3))
    crop = np.ascontiguousarray(img[y0:y1, x0:x1])
    seg, lm = models()
    conf = [m.numpy_view().squeeze().astype(np.float32) for m in seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop)).confidence_masks]
    hair, body, face, acc = conf[1], conf[2], conf[3], conf[5]
    h, w = hair.shape
    L = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop)).face_landmarks
    pts = np.array([(p.x * w, p.y * h) for p in L[0]], np.float32) if L else None

    # 얼굴 피부: 가장 큰 덩어리 — 안경테가 얼굴을 위 (이마) · 아래로 갈라 놓으므로 먼저 틈을 메우고 고름
    raw = (face > .5).astype(np.uint8)
    kk = max(5, int(bw * .12)) | 1
    bridged = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk, kk)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(bridged)
    fmask = raw
    if n > 1:
        fmask = ((lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])) & (raw > 0)).astype(np.uint8)
    ys, xs = np.nonzero(fmask)
    if not ys.size: raise RuntimeError(f'{name} {kind}: 사진에서 얼굴 피부를 못 찾았어요 (faces.json 의 {kind}_box 확인)')
    fx0, fx1, fy0, fy1 = xs.min(), xs.max(), ys.min(), ys.max()
    fh = fy1 - fy0
    if pts is not None:   # 턱 끝 = 기준점 152, 얼굴 폭 = 234↔454
        chin = pts[152, 1]
        fw = float(np.linalg.norm(pts[454] - pts[234])) if kind == 'front' else float(fx1 - fx0)
        cx, cy = (pts[234, 0] + pts[454, 0]) / 2 if kind == 'front' else (fx0 + fx1) / 2, (pts[10, 1] + chin) / 2
    else:
        chin = fy1
        fw, cx, cy = float(fx1 - fx0), (fx0 + fx1) / 2, (fy0 + fy1) / 2

    # 마스크 (장식) 를 쓴 사진: 턱 = 마스크 아래 끝
    # 얼굴에 붙은 장식 덩어리 통째로 (마스크 · 안경) — 옆얼굴은 드러난 피부가 눈 줄뿐이라 거리로 자르면 마스크 아래가 잘림
    #   단, 턱 아래로 너무 내려가지 않게 (목도리 · 후드 · 끈 같은 것이 붙어도 목 · 어깨까지 끌려오지 않게)
    fh0 = fh
    cap = (pts[152, 1] + fh0 * .15) if pts is not None else (fy0 + max(fh0, bh) * 1.2)
    rows = np.arange(acc.shape[0])[:, None]
    accm = ((acc > .5) & (rows < cap)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(accm)
    r = max(3, int(fw * .04)) | 1
    touch = np.unique(lab[cv2.dilate(fmask, np.ones((r, r), np.uint8)) > 0]); touch = touch[touch > 0]
    am = np.isin(lab, touch) if touch.size else np.zeros_like(fmask, bool)
    masked = am.sum() > fmask.sum() * .15
    if masked:
        chin = max(chin, float(np.nonzero(am)[0].max()))
        fh = max(fh, chin - fy0)
    # 머리 = 머리카락 + 얼굴 피부 + (턱 위의 몸 피부 = 귀) + (얼굴 둘레 장식 = 안경 · 머리띠)
    ear_cut = fy0 + fh * .72
    yy = np.arange(h, dtype=np.float32)[:, None]
    above = np.clip((ear_cut - yy) / (fh * .05) + .5, 0, 1)          # 귀 높이 아래는 몸 피부 = 목 → 뺌
    near = cv2.dilate(fmask, np.ones((int(fw * .35) | 1,) * 2, np.uint8)).astype(np.float32)
    near2 = cv2.dilate(fmask, np.ones((int(max(fw, fh) * .9) | 1,) * 2, np.uint8)).astype(np.float32)
    p = hair + face + body * above * near + acc * near2 + am * 1.0   # 합 (경계에서 둘로 나뉜 확률도 머리로) + 얼굴에 붙은 마스크 · 안경
    # 긴 머리: 턱 아래 조금까지만 (부드러운 가로 선)
    hair_cut = chin + fh * .02
    p *= np.clip((hair_cut - yy) / (fh * .04) + .5, 0, 1)
    # 머리 모양을 둥글게: 얼굴 가운데 기준 타원 안만 (긴 머리 · 부푼 머리가 옆으로 퍼지지 않게, 끝은 부드럽게)
    xx = np.arange(w, dtype=np.float32)[None, :]
    ecx, ecy = (fx0 + fx1) / 2, fy0 + fh * .42
    d = ((xx - ecx) / (fw * .86)) ** 2 + ((yy - ecy) / (fh * .98)) ** 2
    p *= np.clip((1.0 - d) / .08 + .5, 0, 1)
    m = (p > .5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:   # 얼굴과 붙은 덩어리만
        keep = np.unique(lab[fmask > 0]); keep = keep[keep > 0]
        m = np.isin(lab, keep).astype(np.uint8)
    k = max(3, int(fw * .04)) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 3, k * 3)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    # 가장자리: 사진 결을 따라 부드럽게 (가이드 필터)
    alpha = cv2.ximgproc.guidedFilter(crop, (m * 255).astype(np.uint8), int(fw * .02) + 2, 1e-2 * 255 * 255)
    alpha = np.clip(alpha.astype(np.float32) / 255, 0, 1)
    alpha = np.clip((alpha - .5) * 1.6 + .5, 0, 1) * (cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0)
    if not (alpha > 0).any(): raise RuntimeError(f'{name} {kind}: 머리 모양을 못 만들었어요')

    rgb = retouch(crop, fmask, alpha, pts, fw)
    cheeks = []
    if pts is not None and kind == 'front':
        cheeks = [(pts[i, 0], pts[i, 1] + fh * .02, fw * .12) for i in CHEEK]
    elif pts is not None:
        i = CHEEK[0] if pts[CHEEK[0], 0] > pts[CHEEK[1], 0] else CHEEK[1]   # 보이는 볼 (귀 쪽)
        cheeks = [(pts[i, 0], pts[i, 1] + fh * .02, fw * .14)]
    else:   # 옆얼굴, 기준점 없음: 코 쪽 = side_dir
        nose_left = info.get('side_dir', 'L') == 'L'
        cheeks = [(fx0 + (fx1 - fx0) * (.50 if nose_left else .50), fy0 + fh * .64, fw * .16)]
    rgb = add_blush(rgb, cheeks, fmask)
    out = dict(rgba=np.dstack([rgb, (alpha * 255).astype(np.uint8)]), face=(cx, cy, fw), chin=chin)
    # 머리 둘레만 남기고 (얼굴 폭 420px 까지) 줄여 둠 — 뒤 단계가 빨라지고, 도감 그림엔 이 정도면 충분히 또렷함
    ys, xs = np.nonzero(out['rgba'][..., 3] > 0)
    bx0, by0 = max(0, xs.min() - 8), max(0, ys.min() - 8)
    r = out['rgba'][by0:ys.max() + 9, bx0:xs.max() + 9]
    cx, cy = cx - bx0, cy - by0
    sc = min(1, 420 / fw)
    if sc < 1:
        a = r.astype(np.float32); al = a[..., 3:] / 255
        pm = cv2.resize(np.dstack([a[..., :3] * al, a[..., 3]]), None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        al = pm[..., 3:] / 255
        r = np.dstack([np.where(al > 0, pm[..., :3] / np.maximum(al, 1e-3), 0), pm[..., 3]]).clip(0, 255).astype(np.uint8)
        cx, cy, fw = cx * sc, cy * sc, fw * sc
    out = dict(rgba=r, face=(cx, cy, fw))
    h, w = r.shape[:2]
    if kind == 'side' and info.get('side_dir', 'L') == 'R':
        out['rgba'] = out['rgba'][:, ::-1].copy()
        out['face'] = (w - 1 - cx, cy, fw)
    return out

def retouch(rgb, fmask, alpha, pts, fw):
    """가벼운 보정 — 사람이 달라 보이지 않게.
    밝기: 얼굴 피부 밝기를 맞춤 (반만) · 흰색: 머리카락 · 피부 기준 색 치우침을 반만 덜어냄 · 피부만 살짝 매끈 · 아주 조금 또렷하게."""
    x = rgb.astype(np.float32)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    skin = fmask > 0
    Lm = np.median(lab[..., 0][skin])
    lab[..., 0] = np.clip(lab[..., 0] + (172 - Lm) * .5, 0, 255)               # 피부 L ≈ 67%
    am, bm = np.median(lab[..., 1][skin]), np.median(lab[..., 2][skin])
    lab[..., 1] -= (am - 141) * .4                                               # 피부 붉은기 / 노란기 치우침 조금만
    lab[..., 2] -= (bm - 146) * .4
    x = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    # 피부 매끈: 이목구비 (눈 · 눈썹 · 입 · 콧볼) 는 빼고, 가장자리는 살림
    sm = cv2.bilateralFilter(x.astype(np.uint8), 0, 18, max(3, fw * .012)).astype(np.float32)
    w = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), fw * .02)
    if pts is not None:
        keep = np.zeros(skin.shape, np.uint8)
        for g in (EYE_L, EYE_R, BROW_L, BROW_R, LIPS, NOSE):
            cv2.fillPoly(keep, [pts[g].astype(np.int32)], 1)
        keep = cv2.dilate(keep, np.ones((int(fw * .05) | 1,) * 2, np.uint8))
        w *= 1 - cv2.GaussianBlur(keep.astype(np.float32), (0, 0), fw * .02)
    w = (w * .55)[..., None]
    x = x * (1 - w) + sm * w
    return np.clip(x, 0, 255).astype(np.uint8)

def add_blush(rgb, cheeks, fmask):
    """볼터치: 분홍 타원을 아주 옅게 (곱하기 + 덮기 섞음) — 피부 위에만."""
    h, w = fmask.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.zeros((h, w), np.float32)
    for cx, cy, r in cheeks:
        k = np.maximum(k, np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / (r * .62)) ** 2) * 1.6))
    k *= cv2.GaussianBlur(fmask.astype(np.float32), (0, 0), 3) * .42
    x = rgb.astype(np.float32)
    mul = x * BLUSH / 255
    tint = x * .45 + mul * .25 + BLUSH * .30
    x = x * (1 - k[..., None]) + tint * k[..., None]
    return np.clip(x, 0, 255).astype(np.uint8)

# ---------- 스티커 ----------
def sticker(head, face_w_px, rot=0):
    """머리를 face_w_px 폭으로 줄이고 흰 테두리 + 얇은 선. → (RGBA, 얼굴 가운데 (x, y), 그림자용 알파)."""
    rgba = head['rgba']; cx, cy, fw = head['face']
    s = face_w_px / fw
    im = Image.fromarray(rgba)
    w, h = max(8, round(im.width * s)), max(8, round(im.height * s))
    # 알파 곱한 채로 줄여야 가장자리에 검은 테가 안 생김
    a = np.array(im).astype(np.float32)
    pm = Image.fromarray(np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]]).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    pm = np.array(pm).astype(np.float32)
    al = pm[..., 3:] / 255
    rgb = np.where(al > 0, pm[..., :3] / np.maximum(al, 1e-3), 0)
    small = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), pm[..., 3]]).astype(np.uint8))
    small = small.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))
    cx, cy = cx * s, cy * s
    bw = max(4, round(face_w_px * .045))      # 흰 테두리 두께
    lw = max(2, round(face_w_px * .014))      # 바깥 선
    pad = bw + lw + 4
    big = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    big.alpha_composite(small, (pad, pad))
    cx, cy = cx + pad, cy + pad
    A = np.array(big)[..., 3].astype(np.float32) / 255
    hard = (A > .35).astype(np.uint8)
    def grow(r):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        g = cv2.dilate(hard, k)
        g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), max(1, r * .35))
        return np.clip((g - .5) * 3 + .5, 0, 1)
    white, ink = grow(bw), grow(bw + lw)
    base = np.zeros((*A.shape, 4), np.float32)
    base[..., :3] = np.where(white[..., None] > 0, 255, INK) * 1.0
    base[..., :3] = INK * (1 - white[..., None]) + 255 * white[..., None]
    base[..., 3] = ink
    top = np.array(big).astype(np.float32)
    ta = top[..., 3:] / 255
    out = base.copy()
    out[..., :3] = top[..., :3] * ta + base[..., :3] * (1 - ta)
    out[..., 3] = np.maximum(base[..., 3], top[..., 3] / 255)
    res = Image.fromarray((np.dstack([out[..., :3], out[..., 3] * 255])).clip(0, 255).astype(np.uint8))
    if rot:   # 얼굴 가운데를 축으로 돌림 — 먼저 그 축 둘레로 넉넉히 넓혀서 모서리가 잘리지 않게
        r = int(np.ceil(max(np.hypot(x - cx, y - cy) for x in (0, res.width) for y in (0, res.height)))) + 2
        sq = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
        sq.alpha_composite(res, (round(r - cx), round(r - cy)))
        cx, cy = cx + round(r - cx), cy + round(r - cy)
        res = sq.rotate(rot, Image.BICUBIC, expand=False, center=(cx, cy))
    return res, (cx, cy)

# ---------- 합성 ----------
_size_cache = {}
BODY_MIN = .5   # 포켓몬 몸은 적어도 이만큼 보이게 (자동 크기일 때)

def pick_head(heads, adj):
    """adj → 쓸 사진 (front/side) 과 좌우 뒤집기. 직접 조정한 값 (use, flip) 이 있으면 그것이 먼저."""
    view = adj.get('view', 'front')
    kind = adj.get('use') or ('front' if view == 'front' else 'side')
    if kind not in heads: kind = 'front' if 'front' in heads else next(iter(heads))
    head = heads[kind]
    flip = adj['flip'] if 'flip' in adj else (view == 'right' and kind == 'side')
    if flip:   # 옆얼굴은 왼쪽을 보게 저장됨 → 뒤집으면 오른쪽
        r = head['rgba'][:, ::-1].copy(); cx, cy, fw = head['face']
        head = dict(head, rgba=r, face=(r.shape[1] - 1 - cx, cy, fw))
    return kind, flip, head

def head_target(adj):
    """머리 가운데 (도트 칸 단위). 직접 조정 (cx, cy) 이 있으면 그것, 없으면 얼굴 상자 가운데 + 보정."""
    if 'cx' in adj: return adj['cx'], adj['cy']
    x0, y0, x1, y1 = adj['box']
    return (x0 + x1) / 2 + adj.get('dx', 0) + adj.get('hx', 0), (y0 + y1) / 2 + adj.get('dy', 0) + adj.get('hy', 0)

def measure(st, cx, cy, tx, ty, box, body_a):
    """(얼굴 상자를 덮은 비율, 몸이 보이는 비율)."""
    lay = Image.new('L', (CELL * Z, CELL * Z), 0); lay.paste(st.getchannel('A'), (round(tx - cx), round(ty - cy)))
    L = np.array(lay) > 200
    x0, y0, x1, y1 = box
    A = L[y0 * Z:y1 * Z, x0 * Z:x1 * Z]
    cover = A.mean() if A.size else 1
    bm = body_a > .5
    vis = 1 - (bm & L).sum() / max(1, bm.sum())
    return cover, vis

def compose(sprite, heads, adj):
    body = on_canvas(sprite).resize((CELL * Z, CELL * Z), Image.NEAREST)
    body_a = np.array(body)[..., 3] / 255
    kind, flip, head = pick_head(heads, adj)
    ux, uy = head_target(adj); tx, ty = ux * Z, uy * Z
    box = adj['box']; x0, y0, x1, y1 = box
    rot = adj.get('rot', 0)
    bb = body.getbbox(); S = max(bb[2] - bb[0], bb[3] - bb[1])
    key = (Z, id(heads), kind, flip, tuple(box), rot, ux, uy, adj.get('fw'))
    hit = _size_cache.get(key)   # 반짝이 = 보통과 같은 크기 (다시 찾지 않음)
    if hit:
        face_w, cover, vis = hit
        st, (cx, cy) = sticker(head, face_w, rot)
    elif adj.get('fw'):          # 직접 정한 크기
        face_w = adj['fw'] * Z
        st, (cx, cy) = sticker(head, face_w, rot)
        cover, vis = measure(st, cx, cy, tx, ty, box, body_a)
    else:
        # 자동: 왕머리 (포켓몬 크기의 cap 까지) → 얼굴 상자를 덮을 때까지 키우되, 몸이 절반 넘게 가려지면 멈춤
        want = (x1 - x0) * Z * adj.get('k', .95) * adj.get('hk', HK)
        face_w = min(want, S * adj.get('cap', .36))
        st, (cx, cy) = sticker(head, face_w, rot)
        cover, vis = measure(st, cx, cy, tx, ty, box, body_a)
        while vis < BODY_MIN and face_w > S * .12:            # 처음부터 너무 크면 줄임
            face_w /= 1.06
            st, (cx, cy) = sticker(head, face_w, rot)
            cover, vis = measure(st, cx, cy, tx, ty, box, body_a)
        for _ in range(30):
            if cover >= .995: break
            st2, c2 = sticker(head, face_w * 1.06, rot)
            cov2, vis2 = measure(st2, *c2, tx, ty, box, body_a)
            if vis2 < BODY_MIN: break
            face_w *= 1.06; st, (cx, cy), cover, vis = st2, c2, cov2, vis2
    _size_cache[key] = (face_w, cover, vis)
    compose.last = dict(face_w=face_w / Z, cover=cover, ratio=face_w / S, vis=vis, kind=kind, flip=flip, cx=ux, cy=uy, rot=rot)
    P = 50 * Z
    canvas = Image.new('RGBA', (CELL * Z + 2 * P, CELL * Z + 2 * P), (0, 0, 0, 0))
    canvas.alpha_composite(body, (P, P))
    px, py = round(P + tx - cx), round(P + ty - cy)
    # 그림자: 머리 모양을 아래로 조금 내려 흐리게, 포켓몬 몸 위에만
    sh = Image.new('L', canvas.size, 0)
    sh.paste(st.getchannel('A'), (px + round(face_w * .02), py + round(face_w * .07)))
    sh = sh.filter(ImageFilter.GaussianBlur(face_w * .05))
    body_a = np.zeros(canvas.size[::-1], np.float32)
    body_a[P:P + CELL * Z, P:P + CELL * Z] = np.array(body)[..., 3] / 255
    sa = np.array(sh).astype(np.float32) / 255 * body_a * .38
    c = np.array(canvas).astype(np.float32)
    c[..., :3] *= 1 - sa[..., None]
    canvas = Image.fromarray(c.clip(0, 255).astype(np.uint8))
    canvas.alpha_composite(st, (px, py))
    bb = canvas.getbbox()
    canvas = canvas.crop(bb)
    side = max(canvas.size) + 24
    sq = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    sq.alpha_composite(canvas, ((side - canvas.width) // 2, side - canvas.height - 12))
    if side > OUT_MAX:
        sq = sq.resize((OUT_MAX, OUT_MAX), Image.LANCZOS)
    return sq

# ---------- 실행 ----------
def checker(size, n=24):
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    v = np.where(((xx // n) + (yy // n)) % 2, 236, 250).astype(np.uint8)
    return Image.fromarray(np.dstack([v, v, v, np.full_like(v, 255)]))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only'); ap.add_argument('--sp'); ap.add_argument('--heads', action='store_true')
    a = ap.parse_args()
    faces = json.load(open(os.path.join(TEACH, 'faces.json'), encoding='utf-8'))
    rows = json.load(open(os.path.join(TEACH, 'teacher_lines.json'), encoding='utf-8'))
    anchors = json.load(open(ANCHORS, encoding='utf-8'))
    outdir = os.path.join(TEACH, 'out_hd'); os.makedirs(outdir, exist_ok=True)
    if a.only: rows = [r for r in rows if r['teacher'] == a.only]
    if a.sp: rows = [r for r in rows if str(r['sp']) in a.sp.split(',')]
    cache = {}
    def heads(name):
        if name not in cache:
            cache[name] = {k: head_cut(name, faces[name], k) for k in ('front', 'side') if faces[name].get(k)}
        return cache[name]
    if a.heads:
        names = sorted({r['teacher'] for r in rows})
        sheet = Image.new('RGBA', (len(names) * 300, 620), (255, 255, 255, 255))
        sheet.alpha_composite(checker(sheet.size))
        for i, n in enumerate(names):
            for j, kind in enumerate(('front', 'side')):
                st, _ = sticker(heads(n)[kind], 150)
                st.thumbnail((290, 300)); sheet.alpha_composite(st, (i * 300 + 5, j * 310 + 5))
        sheet.convert('RGB').save(os.path.join(outdir, 'heads.jpg'), quality=92); print('heads.jpg'); return
    idx = load_index()
    made = []
    for r in rows:
        sp = r['sp']; adj = anchors.get(str(sp))
        if not adj: print(f'  ! 종 {sp} {r["name"]}: anchors 없음 → 건너뜀'); continue
        hs = heads(r['teacher'])
        for shiny in (False, True):
            base = base_sprite(idx, [sp, r.get('form_of')], shiny)
            if base is None: print(f'  ! 종 {sp} {"반짝 " if shiny else ""}그림 없음'); continue
            img = compose(base, hs, adj)
            name = f'{sp}-s' if shiny else f'{sp}'
            img.save(os.path.join(outdir, f'{name}-z.webp'), 'WEBP', quality=86, method=6)
            img.resize((OUT_SMALL, OUT_SMALL), Image.LANCZOS).save(os.path.join(outdir, f'{name}.webp'), 'WEBP', quality=88, method=6)
            if not shiny: made.append((r, img, on_canvas(base))); info = compose.last
        print(f'  {r["teacher"]} → {r["name"]} (종 {sp}, {info["kind"]}{" 뒤집음" if info["flip"] else ""}) 얼굴 {info["face_w"]:.1f}칸 · 덮음 {info["cover"]:.1%} · 몸 보임 {info["vis"]:.0%}')
    if made:   # 한눈에: 원래 (도트) | 새 그림
        T = 360; cols = 4
        rows_n = (len(made) + cols - 1) // cols
        sheet = Image.new('RGBA', (cols * T * 2, rows_n * (T + 22)), (255, 255, 255, 255))
        sheet.alpha_composite(checker(sheet.size))
        d = ImageDraw.Draw(sheet)
        for i, (r, img, base) in enumerate(made):
            x, y = (i % cols) * T * 2, (i // cols) * (T + 22)
            b = base.resize((T, T), Image.NEAREST); bx = anchors[str(r['sp'])]['box']; q = T / CELL
            ImageDraw.Draw(b).rectangle([bx[0] * q, bx[1] * q, bx[2] * q, bx[3] * q], outline=(255, 0, 0, 255), width=2)
            sheet.alpha_composite(b, (x, y + 22))
            sheet.alpha_composite(img.resize((T, T), Image.LANCZOS), (x + T, y + 22))
            d.text((x + 6, y + 5), f'{r["sp"]}', fill=(0, 0, 0, 255))
        sheet.convert('RGB').save(os.path.join(outdir, 'sheet_hd.jpg'), quality=90)
        print(f'완료 {len(made)}종 → {outdir}')

if __name__ == '__main__':
    main()
