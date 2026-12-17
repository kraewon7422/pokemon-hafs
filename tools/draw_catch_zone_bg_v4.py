"""잡기 화면 구역 배경 v4 (2026-12-17) — v3 를 더 다듬음.
- 용의 굴 (dragon): 프로젝트 주인이 직접 그린 용 머리 도트 (STATUE, 40×38) 를 점 하나하나 그대로 4배로 옮기고 돌 색으로 바꾼 석상.
  (예전 코드 용 머리 dragon_head() 는 참고용으로 남겨 두고 안 씀)
- 용암 지대 (lava, v4b): 높이 지도 (원뿔 + V 자 골짜기) 로 칠한 화산 · 골짜기를 따라 흐르고 갈라지는 용암 · 들쭉날쭉한 분화구 입술 ·
  각진 바위 (접지 그림자) · 갈라진 현무암 바닥 + 구불구불한 용암 강. 하늘 · 구름 · 연기는 lava_v4a() 그대로.
- 발전소 (plant): 구리 코일 · 흰 심이 있는 번개 · 창 (달빛) · 따뜻한 색 (주황 등 · 빨간 경고등).
- 눈밭 (snow): 산 능선 · 그림자 · 눈 모자.
- 밤 (night) 은 안 바꿈 (원래 tools/draw_catch_bg.py 그림). night() 는 남아 있지만 main() 에서 안 씀.
외부 그림 없음 (참고 그림은 '모양 · 명암 방식' 만 보고 새로 그림). 지평선 HOR · 포켓몬 자리 SPOT 은 v2 와 같음.
맨 윗줄 · 맨 아랫줄 색 = catch.js EDGE 와 같아야 함 (v3 와 같은 값 → catch.js 는 그대로).
사용법: python tools/draw_catch_zone_bg_v4.py   (v2 · v3 를 다시 돌렸다면 그 뒤에 v4 도)
    미리보기: .work/catch_zone_bg_v4_preview.png (2배)"""
import math
import os
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

import draw_catch_zone_bg as v2
import draw_catch_zone_bg_v3 as v3
from draw_catch_zone_bg import (W, H, HOR, BAYER, hexc, mix, shade, bands, run_shade, paint, blob, in_spot, spot)
from draw_catch_zone_bg_v3 import glow, edges, bolt, ellmask
from draw_catch_zone_bg import capsule, ground_shadow

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAY = np.array(BAYER, dtype=np.float32)


# ═════════════════════════ 도구: 부피 명암 ═════════════════════════
def curve(pts, steps=8, closed=True):
    """Catmull-Rom: 점들을 지나는 매끈한 선 (다각형 꼭짓점 목록)."""
    out = []; n = len(pts)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        for s in range(steps):
            t = s / steps; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    if not closed: out.append(pts[-1])
    return out


def poly(pts, smooth=True):
    """다각형 → bool 배열 (H, W)."""
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(curve(pts) if smooth else pts, fill=255)
    return np.array(m) > 0


def taper(center, w0, w1, steps=10):
    """가운데 선 + 시작 두께 → 끝 두께 로 가늘어지는 모양 (뿔 · 가시)."""
    c = curve(center, steps, closed=False); n = len(c); left, right = [], []
    for i, (x, y) in enumerate(c):
        a = c[max(0, i - 1)]; b = c[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        w = w0 + (w1 - w0) * (i / (n - 1)) ** 0.9
        left.append((x - dy / L * w, y + dx / L * w)); right.append((x + dy / L * w, y - dx / L * w))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(left + right[::-1], fill=255)
    return np.array(m) > 0


def volume(im, m, pal, light=(-0.6, -0.75), outline=None, rim=None, depth=0.5, scales=None, ramp=1.0, tilt=0.35):
    """마스크를 둥근 덩어리처럼 칠함: 가장자리 거리 → 높이 → 법선 → 빛.
    pal = 어두운 → 밝은 (4~6색). 경계는 Bayer 디더링 (도트 느낌). outline = 1px 외곽선 색. rim = 빛 반대쪽 가장자리 반사광.
    scales = (크기, 진하게 할 정도) → 비늘 (육각 격자 칸 경계를 한 단 어둡게 + 칸 윗부분 한 단 밝게)."""
    if not m.any(): return
    D = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    R = max(3.0, float(np.percentile(D[m], 95)) * 1.1)
    h = np.sqrt(np.clip(D / R, 0, 1)) * R * depth
    h = cv2.GaussianBlur(h, (0, 0), 1.2)
    gy, gx = np.gradient(h)
    nz = np.ones_like(h); nl = np.sqrt(gx * gx + gy * gy + nz)
    lx, ly = light; lz = 0.9; L = math.sqrt(lx * lx + ly * ly + lz * lz)
    lum = (-gx * lx - gy * ly + nz * lz) / nl / L
    lum = np.clip((lum - 0.32) / 0.62, 0, 1) ** ramp
    ys, xs = np.nonzero(m)
    k = len(pal) - 1
    v = lum[ys, xs] * k
    y0, y1 = ys.min(), ys.max()
    v = v + (0.5 - (ys - y0) / max(1, y1 - y0)) * k * tilt       # 위 = 밝게, 아래 = 어둡게 (덩어리 전체 기울기)
    thr = BAY[ys & 3, xs & 3] / 16 + 1 / 32
    lvl = np.floor(v) + ((v - np.floor(v)) > thr)
    if scales:
        size, amt = scales
        # 비늘: 흔들린 육각 점들의 보로노이 칸. 칸 경계 = 한 단 어둡게, 칸 빛 쪽 = 한 단 밝게 (디더링 없이 또렷하게)
        rs = np.random.RandomState(int(size * 100 + len(xs)))
        gy_, gx_ = np.mgrid[-size:H + size:size * 0.8, -size:W + size:size]
        gx_ = gx_ + (np.round(gy_ / (size * 0.8)) % 2) * size / 2
        pts = np.stack([gx_.ravel(), gy_.ravel()], 1) + rs.uniform(-size * 0.2, size * 0.2, (gx_.size, 2))
        dist, idx = cKDTree(pts).query(np.stack([xs, ys], 1), k=2)
        edge = (dist[:, 1] - dist[:, 0]) < 1.1
        rel = (np.stack([xs, ys], 1) - pts[idx[:, 0]]) / (size * 0.5)
        dome = -(rel[:, 0] * lx + rel[:, 1] * ly) / math.hypot(lx, ly)
        lvl = lvl + (dome > 0.45) * round(amt) - edge * round(amt)
    lvl = np.clip(lvl, 0, k).astype(int)
    px = im.load()
    for x, y, l in zip(xs.tolist(), ys.tolist(), lvl.tolist()): px[x, y] = pal[l] + (255,)
    er = cv2.erode(m.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)) > 0
    if outline:
        for y, x in zip(*np.nonzero(m & ~er)): px[int(x), int(y)] = outline + (255,)
    if rim:                                                   # 빛 반대쪽 가장자리 (외곽선 바로 안쪽 1px) 반사광
        rx, ry = int(round(np.sign(lx))), int(round(np.sign(ly)))
        sh = np.zeros_like(er); sh[max(0, ry):H + min(0, ry), max(0, rx):W + min(0, rx)] = er[max(0, -ry):H - max(0, ry), max(0, -rx):W - max(0, rx)]
        for y, x in zip(*np.nonzero(er & ~sh)): px[int(x), int(y)] = rim + (255,)

def line(im, pts, col, w=1):
    ImageDraw.Draw(im).line([(round(x), round(y)) for x, y in pts], fill=col + (255,), width=w)


def ell(cx, cy, rx, ry):
    yy, xx = np.mgrid[0:H, 0:W]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


# ═════════════════════════ 용의 굴 ═════════════════════════
# 벽 앞으로 고개를 내민 큰 용 (왼쪽을 봄, 4분의 3 옆모습). 바깥 외곽선 + 5단 명암 + 비늘 + 뿔 2개 + 눈썹 가시 + 볼 지느러미 + 목 가시.
DRAG = [hexc('120e2e'), hexc('1f1f52'), hexc('2e3478'), hexc('414ea4'), hexc('5c6ec8'), hexc('8698e6')]   # 몸 (푸른 보라)
HORN = [hexc('140a26'), hexc('24133e'), hexc('3a2060'), hexc('56338a'), hexc('7a52b4'), hexc('a888de')]   # 뿔 · 목 가시 (보라)
SPIK = [hexc('2a2c60'), hexc('5a62a8'), hexc('8e98d8'), hexc('c4ccf4'), hexc('eef0ff')]                  # 눈썹 가시 (밝은 하늘색)
BELLY = [hexc('2a2050'), hexc('4a3a78'), hexc('6e5aa0'), hexc('9a86c8'), hexc('c4b4e4')]                 # 목 앞 배 비늘 (연보라)
INK = hexc('07051a')


def dragon_head(im, rnd):
    d = ImageDraw.Draw(im)
    # 뒤쪽 뿔 (어둡게, 먼저)
    volume(im, taper([(150, 76), (166, 52), (184, 30), (204, 16), (222, 12)], 8, 1), HORN[:5], outline=INK)
    # 목: 머리 뒤에서 오른쪽 아래로 (계단 뒤로 사라짐)
    neck = poly([(150, 118), (176, 92), (206, 96), (226, 124), (236, 160), (238, 200), (236, 222), (150, 222), (152, 190), (160, 158)])
    # 목 가시 (목 등을 따라 오른쪽으로)
    for (bx, by, tx, ty, w) in ((204, 98, 226, 76, 6), (218, 112, 244, 98, 6), (228, 134, 254, 124, 6), (234, 158, 260, 152, 5), (237, 184, 262, 182, 5)):
        volume(im, taper([(bx, by), ((bx + tx) / 2 + 2, (by + ty) / 2 - 2), (tx, ty)], w, 0.6), HORN, outline=INK, light=(-0.3, -0.9))
    volume(im, neck, DRAG, outline=INK, scales=(9, 1), light=(-0.7, -0.5), depth=0.6)
    # 목 앞 배 비늘 (가로 띠)
    belly = poly([(156, 150), (172, 150), (170, 180), (168, 222), (150, 222), (152, 186)]) & neck
    volume(im, belly, BELLY, outline=None, light=(-0.8, -0.3))
    for y in range(156, 222, 6): line(im, [(150, int(y + 2)), (172, y)], BELLY[0])
    # 볼 지느러미 (머리 뒤 부채꼴 가시, 막 포함)
    fr_tips = [(214, 82), (230, 100), (234, 122), (226, 142)]
    memb = poly([(186, 98)] + fr_tips + [(188, 136)], smooth=False)
    volume(im, memb, HORN[1:5], outline=INK, light=(-0.5, -0.8))
    for (tx, ty) in fr_tips:
        volume(im, taper([(188, 116), ((188 + tx) / 2, (116 + ty) / 2 - 2), (tx, ty)], 3.5, 0.5), SPIK[:4], outline=INK)
    # 입: 앞쪽이 벌어진 쐐기 (입 속 어둡게 + 혀 + 보랏빛 숨)
    px = im.load()
    mouth = poly([(44, 140), (110, 138), (186, 136), (110, 150), (52, 160)], smooth=False)
    for y, x in zip(*np.nonzero(mouth)): px[int(x), int(y)] = hexc('1c0828') + (255,)
    tongue = poly([(60, 154), (84, 148), (110, 146), (100, 152), (74, 156)])
    volume(im, tongue, [hexc('5a1838'), hexc('8a2a50'), hexc('b84a6a'), hexc('e07a8e')], light=(-0.4, -1))
    glow(im, 84, 148, 40, 9, hexc('c060ff'), 0.5)
    # 목 위 턱 그림자 (턱이 목 위에 떠 보이게)
    sh = poly([(150, 160), (196, 146), (206, 168), (184, 186), (152, 188)]) & neck
    for y, x in zip(*np.nonzero(sh)):
        if BAYER[y & 3][x & 3] < 11: px[int(x), int(y)] = shade(px[int(x), int(y)][:3], 0.62) + (255,)
    # 아래턱 (앞쪽이 아래로 벌어짐)
    jaw = poly([(52, 158), (80, 154), (112, 150), (150, 144), (186, 138), (196, 150), (184, 168), (152, 178), (114, 178), (80, 172), (58, 168)])
    volume(im, jaw, DRAG, outline=INK, scales=(8, 1), light=(-0.6, -0.8), depth=0.5)
    jaw_belly = poly([(62, 168), (98, 174), (140, 178), (176, 170), (172, 178), (140, 184), (96, 180), (62, 172)]) & jaw
    volume(im, jaw_belly, BELLY[:4], light=(-0.6, 0.6))
    for x in range(72, 176, 8): line(im, [(x, 172 + (x - 72) * 0.04), (x + 1, 180)], BELLY[0])
    # 머리 (긴 주둥이 + 솟은 눈두덩 + 넓은 머리통)
    head = poly([(38, 136), (40, 126), (48, 118), (62, 114), (82, 110), (100, 104), (114, 94), (128, 86), (148, 74), (170, 70), (190, 78),
                 (202, 96), (202, 118), (194, 132), (180, 136), (150, 138), (110, 139), (70, 141), (44, 142)])
    volume(im, head, DRAG, outline=INK, rim=hexc('6a5ad8'), scales=(9, 1), light=(-0.5, -0.9), depth=0.55, tilt=0.5)
    # 콧등 능선 (위쪽 밝은 선 + 바로 아래 그늘)
    line(im, [(48, 119), (64, 114), (84, 109), (102, 103), (114, 95)], DRAG[5])
    line(im, [(50, 121), (66, 116), (86, 111), (104, 105)], DRAG[3])
    # 눈두덩 그늘 (눈썹 밑 → 눈 둘레를 어둡게)
    sock = poly([(114, 104), (124, 96), (142, 94), (156, 100), (156, 110), (144, 118), (126, 118), (114, 112)]) & head
    for y, x in zip(*np.nonzero(sock)):
        q = math.hypot((x - 136) / 22, (y - 106) / 12)
        if q < 1 and BAYER[y & 3][x & 3] < 16 * (1.1 - q): px[int(x), int(y)] = DRAG[0 if q < 0.75 else 1] + (255,)
    # 광대 능선 (눈 아래 → 턱 경첩)
    line(im, [(112, 126), (142, 118), (172, 122), (192, 132)], DRAG[0])
    line(im, [(112, 125), (142, 117), (172, 121)], DRAG[5])
    # 앞쪽 큰 뿔 (머리 위 → 뒤로 휘어 올라감, 마디 줄)
    horn = taper([(160, 78), (186, 58), (210, 40), (234, 30), (256, 30)], 10, 1.2)
    volume(im, horn, HORN, outline=INK, light=(-0.4, -0.9), depth=0.7)
    for t in np.linspace(0.12, 0.85, 7):
        c = curve([(160, 78), (186, 58), (210, 40), (234, 30), (256, 30)], 10, closed=False); i = int(t * (len(c) - 1)); x, y = c[i]
        w = 10 + (1.2 - 10) * t ** 0.9
        line(im, [(x - 0.3 * w, y - 0.9 * w), (x + 0.3 * w, y + 0.9 * w)], HORN[1])
    # 턱 뒤 작은 뿔
    volume(im, taper([(192, 144), (210, 154), (226, 156)], 5, 0.8), HORN, outline=INK)
    # 눈썹 가시 (눈 위, 위 → 뒤로)
    for (bx, by, tx, ty, w) in ((108, 98, 112, 76, 4.5), (120, 90, 128, 66, 5), (134, 82, 146, 60, 5), (148, 76, 162, 58, 4)):
        volume(im, taper([(bx, by), ((bx + tx) / 2 + 2, (by + ty) / 2), (tx, ty)], w, 0.6), SPIK, outline=INK, light=(-0.7, -0.6))
    # 눈 (빨간 홍채 + 세로 동공 + 빛) + 그늘진 눈두덩
    glow(im, 136, 106, 22, 12, hexc('ff2a5a'), 0.45)
    eye = poly([(122, 108), (130, 100), (142, 100), (150, 106), (142, 112), (130, 112)], smooth=True)
    for y, x in zip(*np.nonzero(eye)):
        q = math.hypot((x - 137) / 12, (y - 106) / 6)
        px[int(x), int(y)] = (hexc('ffd0d8') if q < 0.25 else hexc('ff3a5a') if q < 0.6 else hexc('d0123a') if q < 0.85 else hexc('7a0a26')) + (255,)
    d.line((137, 101, 137, 111), fill=INK + (255,), width=2)                     # 세로 동공
    d.point((134, 103), fill=(255, 255, 255, 255)); d.point((135, 103), fill=(255, 255, 255, 255))
    er = cv2.erode(eye.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for y, x in zip(*np.nonzero(eye & ~er)): px[int(x), int(y)] = INK + (255,)
    brow = poly([(116, 100), (130, 92), (150, 94), (158, 102), (148, 100), (130, 98)], smooth=False)
    volume(im, brow, DRAG[1:], outline=INK, light=(-0.5, -1))
    # 콧구멍 + 연기 한 줄
    d.polygon([(44, 125), (52, 120), (57, 120), (50, 126)], fill=INK + (255,)); d.line((45, 127, 52, 124), fill=DRAG[4] + (255,))
    for k in range(10):
        x = 40 - k * 2 + int(2 * math.sin(k)); y = 118 - k
        if BAYER[y & 3][x & 3] < 10 - k: px[x, y] = mix(px[x, y][:3], hexc('9a8ac8'), 0.6) + (255,)
    # 이빨: 윗니 (아래로) · 아랫니 (위로) — 크기 들쭉날쭉 + 앞 송곳니
    def mline(x, y0x, y0, y1x, y1):                         # 입 선 위의 y
        return y0 + (y1 - y0) * (x - y0x) / (y1x - y0x)
    for x, L in ((50, 11), (60, 6), (70, 5), (80, 7), (92, 5), (104, 6), (118, 4), (132, 5), (148, 4), (164, 3)):
        y = mline(x, 44, 141, 186, 136)
        d.polygon([(x - 2, y), (x + 3, y), (x + 1, y + L)], fill=hexc('f2eeff') + (255,), outline=INK + (255,))
    for x, L in ((58, 9), (68, 5), (78, 6), (90, 4), (102, 5), (116, 4), (132, 3)):
        y = mline(x, 52, 158, 186, 138)
        d.polygon([(x - 2, y), (x + 3, y), (x + 1, y - L)], fill=hexc('d8d0f0') + (255,), outline=INK + (255,))


# 용 석상: 사용자가 직접 그린 용 (40×38 도트) 을 점 하나하나 그대로 옮기고 색만 돌 색으로 바꿈 (2026-12-18 요청).
# 글자 → 색: o 외곽선 · p 그늘 (원래 보라) · r 몸 (원래 빨강) · l 뿔 그늘 · w 뿔 · 이빨 · 눈 (원래 흰색) · b · c 목 앞 (원래 주황 2단).
STATUE = """
..............oooooo....................
.......oooooooolllloo...................
.......owwwwwwwoollllo..................
........owwwwwwwoollllo.................
.........oowwwwwwwollllo................
..........ooowwwwwwollllo...............
..........oooowwwwwwoolllo..............
.........opppoooooooooollloo............
........opppppoorrrrrrroopppo...........
.......oppprrporrrrrrrrrropppo..........
......opprrrrorrrrrrrrrrrropppo.........
.....opprrrrrorrrrrrrrrrrrropppo........
....oppprrrrporrrrrrrrrrrrrrppppo.......
...oppprrrrrorrrrrrroooorrrrppppo.......
...oppprrrrporrrrrrroowworrrpppoo.......
..oppporrrorrrrrrrrrpowwwprrpppoo.......
..oppoorrrorrrrrrrrrrpowwprrrrppo.......
..opoporroorrrrrrprrrrpoorrrrrrppo......
.ooopporoporrrrrprrrrrrrrrrrrrrrrpo.....
.oppppooproorrrrprrrrooorrrrrrrrrppo....
.opppporrrporrrrpprrrooworrrrrppppppo...
.opppprrrrroorrrpprrroowworrrprrrrppoooo
oopppprrrrrpoorrporrrpoowworrrpoorpprrro
opppporrrorroooppporrrpowwworrpoorrroopo
opppoorroporooooppoorrrowowworropprpoppo
oppoporoprpooccbooooorrowoowwoppppppppo.
opoppooprrrocccbbboooorrowoowwooooooooo.
.opppoprrrroccbbbbo..oorrowoowwwwllo....
.oppporrrrroocbbooo...oorrowloowwllo....
.ooppprorrrocoooboo....oorrollllppo.....
..opppoorrrocbbbbbo.....oorrrrpppo......
..oppopporrocbbbbbo......oorrrppo.......
..oporrrporocccbbooo......oppppo........
...oorrrrpooooooobbbo.....ooooo.........
.....oorrrpocccbbbbbo...................
.......oorpooccbbbboo...................
........oooooccccboo....................
..........oooooooo......................
"""
STONE = {'o': hexc('17121f'), 'p': hexc('4a4260'), 'r': hexc('7a7389'), 'l': hexc('9a93ad'), 'w': hexc('c4bdcc'), 'b': hexc('645a68'), 'c': hexc('8e8490')}   # 방 보랏빛을 조금 받은 돌 (그늘 = 더 보라, 밝은 곳 = 회백)


def statue(im, x0, y0, k=4):
    """석상을 k 배 크기로 (도트 하나 = k×k 칸 그대로). 먼저 벽에 드리운 그림자."""
    rows = [r for r in STATUE.strip('\n').split('\n')]
    px = im.load()
    for j, row in enumerate(rows):                            # 그림자 (오른쪽 아래로 5px, 벽만 어둡게)
        for i, ch in enumerate(row):
            if ch == '.': continue
            for dy in range(k):
                for dx in range(k):
                    x, y = x0 + i * k + dx + 5, y0 + j * k + dy + 4
                    if 0 <= x < W and 0 <= y < HOR - 22: px[x, y] = shade(px[x, y][:3], 0.55) + (255,)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.': continue
            for dy in range(k):
                for dx in range(k): px[x0 + i * k + dx, y0 + j * k + dy] = STONE[ch] + (255,)
    return len(rows[0]) * k, len(rows) * k


def dragon():
    rnd = random.Random(51)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    bands(im, 0, HOR, [hexc('0e0a1a'), hexc('140f24'), hexc('18122c'), hexc('1c1634'), hexc('221a3e')])
    # 안쪽 벽 (돌 블록 · 위아래 엇갈림 · 블록 윗선 밝게)
    for x in range(W):
        yt = int(40 + 10 * math.sin(x / 31) + 5 * math.sin(x / 9))
        for y in range(yt, HOR):
            r = (y - yt) // 14; c = hexc('221a3a')
            if (y - yt) % 14 == 0 or (x + r * 13) % 28 == 0: c = hexc('16122a')
            elif (y - yt) % 14 == 1 or (x + r * 13) % 28 == 1: c = hexc('2e2650')
            elif ((x + r * 13) // 28 + r) % 3 == 0: c = hexc('1e1834')
            px[x, y] = c + (255,)
        px[x, yt] = hexc('3c3060') + (255,)
    # 용 뒤에서 비치는 보랏빛 (어둠 속에서 떠오르게)
    glow(im, 150, 120, 130, 100, hexc('6a3ac0'), 0.32)
    glow(im, 120, 130, 70, 50, hexc('9a60f0'), 0.2)
    sw_, sh_ = statue(im, (W - 160) // 2, HOR - 22 - 152)     # 4배 = 160×152, 맨 위 계단 위에 섬
    # ── 양쪽 기둥 + 화로 (보랏빛 불꽃), 용 앞에 ──
    PIL_ = [hexc('0a0716'), hexc('2a2248'), hexc('40366a'), hexc('5c5092'), hexc('8478be')]
    for cx in (20, 250):
        col = {(x, y) for x in range(cx - 11, cx + 12) for y in range(70, HOR)}
        paint(im, run_shade(col, PIL_, light=(1, 0) if cx > 135 else (-1, -1)))
        for y in range(86, HOR, 24): d.line((cx - 11, y, cx + 11, y), fill=PIL_[1] + (255,)); d.line((cx - 11, y + 1, cx + 11, y + 1), fill=PIL_[3] + (255,))
        d.rectangle((cx - 15, 62, cx + 15, 70), fill=PIL_[3] + (255,), outline=PIL_[0] + (255,))
        d.line((cx - 14, 63, cx + 14, 63), fill=PIL_[4] + (255,))
        d.polygon([(cx - 12, 62), (cx + 12, 62), (cx + 8, 54), (cx - 8, 54)], fill=hexc('3a2a24') + (255,), outline=hexc('120a08') + (255,))
        glow(im, cx, 42, 30, 30, hexc('b070ff'), 0.4)
        for k in range(80):                                    # 불꽃 (위로 갈수록 좁고 밝게)
            t = rnd.random(); y = int(54 - t * 28); x = int(cx + rnd.uniform(-8, 8) * (1 - t) ** 0.8)
            c = hexc('ffffff') if t < 0.25 and abs(x - cx) < 3 else hexc('e0b0ff') if t < 0.5 else hexc('a050f0') if t < 0.8 else hexc('6a28c0')
            if 0 <= x < W: px[x, y] = c + (255,)
    # 종유석
    ST = [hexc('0c0818'), hexc('241c40'), hexc('362a5a'), hexc('4c3e78'), hexc('6a5aa0')]
    x = -3
    while x < W:
        wdt = rnd.choice((5, 7, 9, 13)); ln = int(wdt * rnd.uniform(2.2, 4.2)) + (rnd.randint(8, 22) if rnd.random() < 0.25 else 0)
        m = set()
        for y in range(ln):
            half = (wdt / 2) * (1 - y / ln) ** 0.8
            for xx in range(int(-half), int(half) + 1): m.add((xx, y))
        if not (40 < x < 230 and ln > 26): paint(im, run_shade(m, ST, light=(1, 0)), x + wdt // 2, 0)
        x += wdt + rnd.randint(0, 5)
    for xx in range(W):
        yb = int(6 + 3 * math.sin(xx / 13) + 2 * math.sin(xx / 4.1))
        for y in range(yb): px[xx, y] = (hexc('0e0a1a') if y < yb - 1 else hexc('3c3060')) + (255,)
    # 계단 (용 목 앞)
    for i, (y0, w) in enumerate(((HOR - 22, 76), (HOR - 14, 90), (HOR - 6, 104))):
        d.rectangle((135 - w, y0, 135 + w, y0 + 7), fill=(hexc('3a3062') if i % 2 == 0 else hexc('342c58')) + (255,), outline=hexc('0e0a1a') + (255,))
        d.line((136 - w, y0 + 1, 134 + w, y0 + 1), fill=hexc('5a4e8a') + (255,))
        for xx in range(140 - w, 134 + w, 17): d.line((xx, y0 + 2, xx, y0 + 6), fill=hexc('2a224a') + (255,))
    # ── 바닥: v3 와 같음 (돌 바닥 + 빛 + 금 + 자갈 + 수정 + 안개) ──
    floor = v3.dragon()
    im.paste(floor.crop((0, HOR + 1, W, H)), (0, HOR + 1))
    edges(im, 'dragon')
    return im


# ═════════════════════════ 용암 지대 ═════════════════════════
# 하늘: 위 검붉음 → 지평선 주황 (디더링 띠) + 아랫면이 붉게 비치는 재 구름 겹 · 먼 산 2겹 (명암) · 큰 화산 (골짜기 면 · 분화구 테두리 · 용암 줄기) · 앞 바위 덩어리
LV = [hexc('ffe27a'), hexc('ffa63a'), hexc('e8541e'), hexc('8a2416')]


def sky_grad(im, y0, y1, stops):
    """여러 색 사이를 디더링으로 부드럽게 (띠 사이 계단이 안 보이게)."""
    px = im.load(); n = len(stops) - 1
    for y in range(y0, y1):
        f = (y - y0) / max(1, y1 - y0 - 1) * n; i = min(n - 1, int(f)); t = f - i
        for x in range(W):
            px[x, y] = (stops[i + 1] if t > (BAYER[y & 3][x & 3] + 0.5) / 16 else stops[i]) + (255,)


def lava_v4a():
    rnd = random.Random(41)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    sky_grad(im, 0, HOR, [hexc('160c12'), hexc('221018'), hexc('34141c'), hexc('4e1a1e'), hexc('702622'), hexc('9a3a26'), hexc('c45a2c'), hexc('e07a34')])
    # 별처럼 날리는 불티 (먼 하늘)
    for _ in range(40):
        x, y = rnd.randrange(W), rnd.randrange(8, 120)
        px[x, y] = (hexc('ffb040') if rnd.random() < 0.5 else hexc('ff7030')) + (255,)
    # 재 구름: 덩어리마다 명암 (위 = 어둡게, 아랫면 = 화산 불빛에 주황)
    CL = [hexc('1a0e14'), hexc('2a141a'), hexc('3e1c20'), hexc('5e2824'), hexc('8e3c28'), hexc('c86a34')]
    for (cx, cy, wdt, ry) in ((30, 30, 52, 9), (128, 20, 40, 7), (226, 34, 60, 10), (70, 66, 44, 8), (214, 74, 50, 9), (16, 104, 30, 6), (256, 112, 28, 6)):
        m = np.zeros((H, W), bool)
        n = max(3, wdt // 12)
        for j in range(n):                                    # 둥근 덩어리 여러 개 (가운데가 높게)
            f = j / (n - 1) - 0.5
            m |= ell(cx + f * wdt + rnd.randint(-2, 2), cy - (1 - abs(f) * 2) * ry * 0.7 + rnd.randint(-1, 1), wdt / n * 0.95 + rnd.randint(0, 3), ry * (1 - abs(f) * 0.6))
        base = cy + ry * 0.45
        for x in range(W):                                    # 아랫면 살짝 물결
            m[int(base + 1.5 * math.sin(x / 5 + cx)):, x] = False
        volume(im, m, CL, light=(0.2, 1.0), depth=0.4, tilt=-0.55, outline=hexc('140a0e'))
    # 먼 산 2겹 (뒤 = 어둡고 흐림, 앞 = 조금 밝음 · 왼쪽 면 빛)
    for (pts, pal) in (([(-10, 236), (-10, 150), (14, 138), (36, 156), (56, 146), (80, 172), (96, 236)], [hexc('2a121a'), hexc('34161c'), hexc('421c20'), hexc('542424')]),
                       ([(176, 236), (196, 162), (220, 140), (238, 150), (256, 134), (280, 150), (280, 236)], [hexc('2a121a'), hexc('34161c'), hexc('421c20'), hexc('542424')]),
                       ([(-10, 236), (-10, 182), (20, 170), (44, 188), (70, 178), (100, 236)], [hexc('1e0e12'), hexc('2e161a'), hexc('442222'), hexc('62302a')]),
                       ([(190, 236), (214, 176), (240, 168), (262, 182), (280, 176), (280, 236)], [hexc('1e0e12'), hexc('2e161a'), hexc('442222'), hexc('62302a')])):
        volume(im, poly(pts, smooth=False), pal, light=(-0.8, -0.4), depth=0.4, outline=hexc('140a0e'))
    # ── 큰 화산 ──
    VC, VT = 148, 96
    cone = poly([(VC - 22, VT + 2), (VC - 30, VT + 18), (VC - 46, VT + 44), (VC - 58, VT + 70), (VC - 74, VT + 96), (VC - 98, VT + 124), (VC - 112, HOR), (VC - 150, HOR + 90),
                 (VC + 156, HOR + 90), (VC + 118, HOR), (VC + 102, VT + 120), (VC + 82, VT + 92), (VC + 60, VT + 62), (VC + 44, VT + 34), (VC + 30, VT + 14), (VC + 22, VT + 2)], smooth=False)
    VOL = [hexc('170c0e'), hexc('24141a'), hexc('36201f'), hexc('4c2c26'), hexc('68402e'), hexc('8c5634')]
    # 연기 기둥 (화산 뒤): 위로 갈수록 커지는 둥근 연기 덩어리 (아랫면 = 불빛)
    SM = [hexc('1a0e12'), hexc('2a1618'), hexc('3c2020'), hexc('5a2c26'), hexc('8a4028')]
    srnd = random.Random(7)
    for k in range(9, -1, -1):
        y = VT - 16 - k * 10; r = 7 + k * 2.3
        m = np.zeros((H, W), bool)
        for j in range(3 + k // 3):
            ox = srnd.uniform(-1, 1) * r * 0.9 + 7 * math.sin(k / 1.7); oy = srnd.uniform(-0.5, 0.4) * r
            m |= ell(VC + ox, y + oy, r * srnd.uniform(0.55, 0.85), r * srnd.uniform(0.45, 0.65))
        volume(im, m, SM, light=(0.3, 1.0), depth=0.45, tilt=-0.35 + k * 0.04)
    glow(im, VC, VT - 4, 46, 26, hexc('ff8a30'), 0.28)
    volume(im, cone, VOL, light=(-1.0, -0.25), depth=0.9, tilt=0.25, outline=hexc('120808'))
    # 골짜기 (분화구에서 아래로 갈라지는 줄: 오른쪽 = 그늘, 왼쪽 = 빛) → 면이 나뉜 산
    gl = []
    for (x0, x1, bend) in ((-14, -70, -8), (-6, -34, 6), (4, 12, -6), (12, 52, 8), (18, 92, -6)):
        pts = [(VC + x0 + (x1 - x0) * t ** 1.15 + bend * math.sin(t * 3.1) + 2.5 * math.sin(t * 17 + x1), VT + 6 + (HOR - VT - 8) * t) for t in np.linspace(0, 1, 22)]
        gl.append(pts)
        for i, (x, y) in enumerate(pts[:-1]):
            x2, y2 = pts[i + 1]
            for yy in range(int(y), int(y2) + 1):
                xx = int(x + (x2 - x) * (yy - y) / max(1, y2 - y))
                if cone[yy, xx]:
                    for k in range(1, 5):
                        if xx + k < W and cone[yy, xx + k] and BAYER[yy & 3][(xx + k) & 3] < 14 - k * 3: px[xx + k, yy] = shade(px[xx + k, yy][:3], 0.7) + (255,)
                    px[xx, yy] = VOL[0] + (255,)
                    if xx - 1 >= 0: px[xx - 1, yy] = VOL[4] + (255,)
    # 바위 결 (짧은 가로 금, 위쪽만 밝게)
    for _ in range(140):
        x, y = rnd.randrange(VC - 100, VC + 110), rnd.randrange(VT + 14, HOR - 4)
        if cone[y, x] and cone[y, min(W - 1, x + 5)]:
            c = px[x, y][:3]
            for k in range(rnd.randint(2, 5)): px[x + k, y] = shade(c, 0.72) + (255,)
            px[x, y - 1] = mix(c, VOL[5], 0.5) + (255,)
    # 분화구: 들쭉날쭉한 테두리 + 안쪽 불빛
    rim = poly([(VC - 24, VT + 2), (VC - 16, VT - 4), (VC - 6, VT - 2), (VC + 2, VT - 6), (VC + 12, VT - 3), (VC + 24, VT + 2), (VC + 14, VT + 7), (VC - 14, VT + 7)], smooth=False)
    volume(im, rim, [hexc('2a1410'), hexc('6a2a1a'), hexc('c4501e'), hexc('ff9a3a')], light=(0, 1), depth=0.3, outline=hexc('120808'))
    d.ellipse((VC - 16, VT - 1, VC + 16, VT + 5), fill=hexc('ffb040') + (255,)); d.ellipse((VC - 10, VT, VC + 10, VT + 4), fill=hexc('fff0a0') + (255,))
    # 분출: 큰 덩어리 (위로 솟음) + 불티
    for k in range(90):
        a = rnd.uniform(-0.9, 0.9); r = rnd.uniform(4, 46) ** 1.0
        x = int(VC + math.sin(a) * r * 0.9); y = int(VT - 3 - math.cos(a) * r * 1.15 + (r / 46) ** 2 * 10)
        if 0 <= x < W - 1 and 0 <= y < H:
            c = hexc('fff4b0') if r < 12 else hexc('ffc040') if r < 26 else hexc('ff7a30') if r < 38 else hexc('c4401e')
            px[x, y] = c + (255,)
            if r < 22: px[x + 1, y] = c + (255,)
    # 용암 줄기: 골짜기 몇 개를 따라 (가운데 노랑 → 빨강 → 검붉은 굳은 껍질 조각)
    for gi, w in ((0, 2.2), (2, 1.6), (4, 2.6)):
        pts = gl[gi]
        for i, (x, y) in enumerate(pts[:-1]):
            x2, y2 = pts[i + 1]
            for yy in range(int(y), int(y2) + 1):
                t = (yy - VT) / (HOR - VT); xc = x + (x2 - x) * (yy - y) / max(1, y2 - y) - 2; ww = w * (0.55 + 0.6 * t) * (1 + 0.35 * math.sin(yy / 6 + gi))
                for xx in range(int(xc - ww - 2), int(xc + ww + 3)):
                    if not (0 <= xx < W and 0 <= yy < HOR) or not cone[yy, xx]: continue
                    q = abs(xx - xc) / (ww + 0.01)
                    if q > 1.4: continue
                    c = LV[0] if q < 0.3 else LV[1] if q < 0.7 else LV[2] if q < 1.0 else LV[3]
                    if q < 1.0 and ((yy * 7 + xx * 3) % 23 == 0 or (t > 0.55 and (yy + xx) % 17 == 0)): c = hexc('3a1410')   # 굳은 껍질
                    px[xx, yy] = c + (255,)
        for (x, y) in pts[3::3]: glow(im, x, y, 14, 10, hexc('ff7a30'), 0.22, avoid=lambda xx, yy: not cone[yy, xx] if 0 <= yy < H and 0 <= xx < W else True)
    # ── 앞 바위 덩어리 (지평선, 화산 발치) ──
    ROCKP = [hexc('0e0809'), hexc('1c1214'), hexc('2c1e1e'), hexc('44302c'), hexc('6a4434'), hexc('a0603a')]
    for (cx, cy, rx, ry, seed) in ((14, 226, 24, 16, 1), (48, 230, 20, 10, 2), (232, 222, 28, 18, 3), (262, 228, 16, 12, 4), (196, 232, 14, 7, 5), (90, 233, 10, 5, 6)):
        m = np.zeros((H, W), bool)
        for (x, y) in blob(cx, cy, rx, ry, seed + 300, 0.25):
            if 0 <= x < W and 0 <= y <= HOR: m[y, x] = True
        m[HOR + 1:, :] = False
        volume(im, m, ROCKP, light=(0.5, -0.8), depth=0.5, outline=hexc('0a0506'), rim=hexc('c4602e'))
    # ── 땅: v3 와 같음 ──
    floor = v3.lava()
    im.paste(floor.crop((0, HOR + 1, W, H)), (0, HOR + 1))
    edges(im, 'lava')
    return im


# ── 용암 지대 v4b (2026-12-18): 조사한 원칙대로 다시 ──
# · 실루엣: 위는 가파르고 아래로 퍼지는 오목한 성층 화산 + 한쪽이 무너진 분화구 + 오른쪽 어깨 능선
# · 명암: 높이 지도 (원뿔 + 방사형 골짜기 + 지층) → 빛 (왼쪽 위 + 용암 불빛) → 색상 이동 단계 (그늘 = 보라빛 고동, 밝은 면 = 황토)
# · 덩어리: 디더링 대신 큰 덩어리 + 외톨이 점 지우기
# · 용암: 분화구에서 '골짜기를 따라' 내려가게 (높이 지도에서 낮은 쪽으로) → 저절로 굽고 갈라짐. 노란 심 → 주황 → 빨강 → 검은 껍질, 옆 바위에 불빛
VPAL = [hexc('1a0c14'), hexc('2a1320'), hexc('3e1d28'), hexc('57292c'), hexc('743a30'), hexc('97543a'), hexc('bd7442')]
LAVA_C = [hexc('fff6c0'), hexc('ffd24a'), hexc('ff9a2a'), hexc('e8541e'), hexc('a02a18'), hexc('4a1a14')]


def tidy(im, mask, passes=1):
    """외톨이 점 지우기: 상하좌우 4칸이 모두 같은 다른 색이면 그 색으로."""
    px = im.load()
    for _ in range(passes):
        ys, xs = np.nonzero(mask)
        ch = []
        for y, x in zip(ys.tolist(), xs.tolist()):
            if 0 < x < W - 1 and 0 < y < H - 1:
                n = [px[x - 1, y], px[x + 1, y], px[x, y - 1], px[x, y + 1]]
                if n[0] == n[1] == n[2] == n[3] and n[0] != px[x, y]: ch.append((x, y, n[0]))
        for x, y, c in ch: px[x, y] = c


def crater_rim(im, cx, cy, rnd):
    """분화구: 들쭉날쭉한 테두리 (뒤 입술 높고 어둡게 · 앞 입술 밝고 용암이 넘친 홈 3곳) + 안쪽 용암 (뜬 껍질 조각 · 뜨거운 금)."""
    px = im.load()
    glow(im, cx + 3, cy - 4, 30, 14, hexc('ff8a30'), 0.3)
    RX, RY = 18, 5.2
    r = random.Random(77)
    ang = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    rad = [1 + 0.16 * math.sin(a * 3 + 1) + 0.1 * math.sin(a * 7 + 2) + r.uniform(-0.08, 0.08) for a in ang]
    outer = [(cx + math.cos(a) * RX * k, cy + math.sin(a) * RY * k) for a, k in zip(ang, rad)]
    inner = [(cx + math.cos(a) * RX * k * 0.72, cy + 0.6 + math.sin(a) * RY * k * 0.62) for a, k in zip(ang, rad)]
    om = poly(outer, smooth=False); imk = poly(inner, smooth=False)
    notches = [cx + u * 16 for u in (-0.42, 0.02, 0.48)]          # 용암 줄기가 시작하는 자리 = 앞 입술 홈
    ys, xs = np.nonzero(om & ~imk)
    for y, x in zip(ys.tolist(), xs.tolist()):
        front = y >= cy + 0.5
        if front and any(abs(x - n) < 2.2 for n in notches):
            px[x, y] = LAVA_C[1 if abs(x - min(notches, key=lambda n: abs(x - n))) < 1.2 else 2] + (255,); continue
        if front:                                                # 앞 입술: 용암 불빛을 위에서 받아 밝음
            k = (y - cy) / RY
            px[x, y] = (VPAL[6] if k < 0.35 else VPAL[5] if k < 0.7 else VPAL[4]) + (255,)
        else:                                                    # 뒤 입술: 안쪽 벽 = 불빛에 붉게
            px[x, y] = (hexc('c4562a') if y > cy - RY * 0.55 else VPAL[4]) + (255,)
    # 테두리 바깥 외곽선 (뒤쪽만 = 하늘과 구분)
    er = cv2.erode(om.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for y, x in zip(*np.nonzero(om & ~er)):
        if y < cy: px[int(x), int(y)] = VPAL[0] + (255,)
    # 뒤 입술 위 들쭉날쭉한 바위 이빨 (분화구 실루엣이 매끈한 타원으로 안 보이게)
    for (dx, h, w) in ((-17, 3, 3), (-13, 6, 4), (-8, 4, 3), (-3, 7, 4), (2, 3, 3), (7, 5, 4), (12, 2, 3), (16, 4, 3)):
        x0 = cx + dx; yb = int(cy - RY * 0.75 + abs(dx) / 18 * 3)
        tooth = [(x0 - w / 2, yb + 1), (x0 + rnd.uniform(-1, 1), yb - h), (x0 + w / 2, yb + 1)]
        tm = poly(tooth, smooth=False)
        for y, x in zip(*np.nonzero(tm)):
            px[int(x), int(y)] = (VPAL[2] if x < x0 else VPAL[1]) + (255,)
        er2 = cv2.erode(tm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        for y, x in zip(*np.nonzero(tm & ~er2)):
            if y < yb: px[int(x), int(y)] = VPAL[0] + (255,)
    # 안쪽 용암: 가운데 하얗게 뜨겁고 가장자리 주황 · 둥둥 뜬 검은 껍질 조각 · 뜨거운 금
    for y, x in zip(*np.nonzero(imk)):
        q = math.hypot((x - cx) / (RX * 0.72), (y - cy - 0.6) / (RY * 0.62))
        c = LAVA_C[0] if q < 0.3 else LAVA_C[1] if q < 0.6 else LAVA_C[2] if q < 0.85 else LAVA_C[3]
        px[int(x), int(y)] = c + (255,)
    for (dx, dy, w) in ((-8, 0, 3), (5, 1, 2), (9, -1, 2), (-3, 2, 2)):
        for k in range(w):
            x, y = cx + dx + k, cy + dy
            if imk[y, x]: px[x, y] = LAVA_C[4 if k == 0 else 5] + (255,)


def lava():
    rnd = random.Random(41)
    base = lava_v4a()                                          # 하늘 · 구름 · 연기 · 먼 산 은 그대로 가져옴 (화산 뒤 배경)
    im = base.copy(); px = im.load(); d = ImageDraw.Draw(im)
    VC, VT = 146, 80
    # 하늘 · 먼 산만 남기려고 예전 화산 자리를 먼저 덮음: 예전 화산 (VT 96) 보다 새 화산이 크므로 새 실루엣으로 그대로 덮임
    def halfw(y, x_side):
        t = max(0.0, (y - VT) / (HOR - VT))
        w = 16 + 120 * t ** 1.7 + 26 * t                      # 오목한 비탈 (위 가파르고 아래 퍼짐)
        if x_side > 0: w += 14 * math.exp(-((t - 0.42) / 0.16) ** 2)   # 오른쪽 어깨
        return w
    cone = np.zeros((H, W), bool)
    edge_noise = [2.0 * math.sin(y / 3.3) + 1.4 * math.sin(y / 1.7 + 1) for y in range(H)]
    for y in range(VT, H):
        for side in (-1, 1):
            w = halfw(y, side) + edge_noise[y] * (0.4 + 0.6 * min(1, (y - VT) / 40))
            xs_ = range(VC, int(VC + w) + 1) if side > 0 else range(int(VC - w), VC + 1)
            for x in xs_:
                if 0 <= x < W: cone[y, x] = True
    # 분화구 테두리: 왼쪽 높고 오른쪽 무너짐 (V 자 홈)
    for x in range(VC - 20, VC + 21):
        u = (x - VC) / 20
        top = VT - 5 * max(0, 1 - abs(u + 0.45) * 2.2) - 2 * max(0, 1 - abs(u - 0.5) * 3) + (4 if 0.05 < u < 0.35 else 0)
        for y in range(int(top), VT + 2):
            if 0 <= y < H: cone[y, x] = True
    # 높이 지도: 원뿔 단면 + 방사형 골짜기 (위에서 아래로 갈수록 깊고 넓게, 살짝 휨) + 지층
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((yy - VT) / (HOR - VT), 0, 1)
    hw = 16 + 120 * t ** 1.7 + 26 * t
    u = (xx - VC) / np.maximum(hw, 1)
    ang = np.arctan2(xx - VC, (yy - VT + 18))                 # 꼭대기에서 퍼지는 각도
    wob = 0.10 * np.sin(yy / 19.0) + 0.05 * np.sin(yy / 7.0 + 1.3)          # 골짜기가 곧지 않게 살짝 휨
    gul = -1.0 * np.abs(np.sin(ang * 5.5 + 0.4 + wob * 6)) - 0.45 * np.abs(np.sin(ang * 13.0 + 1.1 + wob * 9))   # V 자 골 (날카로운 바닥 · 둥근 등성이)
    hmap = np.sqrt(np.clip(1 - u * u, 0, 1)) * 26 + gul * (1.5 + 5.5 * t)
    gy, gx = np.gradient(cv2.GaussianBlur(hmap, (0, 0), 0.9))
    L = np.array([-0.75, -0.45, 0.55]); L = L / np.linalg.norm(L)
    nl = np.sqrt(gx * gx + gy * gy + 1)
    lum = (-gx * L[0] - gy * L[1] + L[2]) / nl
    lum = np.clip((lum - 0.15) / 0.8, 0, 1) - 0.18 * t        # 아래로 갈수록 조금 어둡게 (안개 · 그림자)
    lvl = np.clip(np.round(lum * (len(VPAL) - 2)), 0, len(VPAL) - 2).astype(int)
    ys, xs = np.nonzero(cone)
    for y, x in zip(ys.tolist(), xs.tolist()): px[x, y] = VPAL[lvl[y, x]] + (255,)
    tidy(im, cone, 2)
    # 지층 (짧은 가로 금 · 덩어리, 밝은 면에서만 한 단 어둡게) + 바위 결 반짝임
    for _ in range(260):
        x, y = rnd.randrange(VC - 150, VC + 150), rnd.randrange(VT + 12, HOR - 2)
        if 0 <= x < W - 6 and cone[y, x] and lvl[y, x] >= 3:
            n = rnd.randint(2, 6)
            for k in range(n):
                if cone[y, x + k]: px[x + k, y] = VPAL[max(0, lvl[y, x + k] - 1)] + (255,)
            if rnd.random() < 0.5 and cone[y - 1, x + 1]: px[x + 1, y - 1] = VPAL[min(len(VPAL) - 1, lvl[y, x] + 1)] + (255,)
    # 외곽선 (아래 3분의 1 은 지평선 안개로 흐리게 — 외곽선 없음)
    er = cv2.erode(cone.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)) > 0
    for y, x in zip(*np.nonzero(cone & ~er)):
        if y < HOR - 40: px[int(x), int(y)] = VPAL[0] + (255,)
    # 분화구 안 (불빛) + 테두리 빛
    glow(im, VC + 4, VT - 2, 40, 22, hexc('ff8a30'), 0.4)
    crater_rim(im, VC + 1, VT, rnd)
    # ── 용암 줄기: 골짜기를 따라 아래로 (높이 지도에서 낮은 쪽 + 관성) ──
    flows = []
    for (u0, wmax, seed) in ((-0.42, 3.2, 1), (0.48, 3.6, 2), (0.02, 2.2, 3), (-0.85, 1.6, 4), (0.86, 1.8, 5)):
        r = random.Random(seed); uu = u0; vu = 0.0; path = []
        for y in range(VT + 3, HOR + 1):
            w_ = 16 + 120 * ((y - VT) / (HOR - VT)) ** 1.7 + 26 * (y - VT) / (HOR - VT)
            x = VC + uu * w_; xi = int(round(x))
            if not (2 <= xi < W - 2) or abs(uu) > 0.97: break
            g = (gul[y, xi + 1] - gul[y, xi - 1]) / 2            # 골짜기 쪽 (낮은 쪽) 으로 끌림
            vu = vu * 0.82 - g * 2.2 / w_ + r.uniform(-0.6, 0.6) / w_
            uu += vu
            path.append((VC + uu * w_, y))
        flows.append((path, wmax, seed))
    def draw_flow(path, wmax, seed):
        r = random.Random(seed * 7); n = len(path)
        for i, (x, y) in enumerate(path):
            f = i / max(1, n - 1)
            w = 1.1 + wmax * (0.4 + 0.6 * f) * (1 + 0.2 * math.sin(i / 5.0 + seed))
            xp = path[i - 1][0] if i else x                      # 윗줄과 끊기지 않게: 옆으로 꺾인 만큼 이어서 칠함
            lo, hi = min(x, xp), max(x, xp)
            for xx_ in range(int(lo - w - 3), int(hi + w + 4)):
                if not (0 <= xx_ < W) or y >= HOR or not cone[y, xx_]: continue
                dx_ = 0 if lo <= xx_ <= hi else min(abs(xx_ - lo), abs(xx_ - hi))
                q = dx_ / max(0.6, w)
                if q <= 1.0:
                    k = 0 if q < 0.22 and f < 0.75 else 1 if q < 0.45 else 2 if q < 0.7 else 3 if q < 0.9 else 4
                    if f > 0.35 and q < 0.9 and (i * 3 + xx_ * 5) % 19 == 0: k = 5          # 굳은 껍질 조각
                    if f > 0.7 and k < 2: k = 2                                          # 아래쪽은 식어서 덜 노랗게
                    px[xx_, y] = LAVA_C[k] + (255,)
                elif q <= 1.0 + 3.2 / max(0.6, w):                                      # 옆 바위에 비친 불빛 (2~3px)
                    c = px[xx_, y][:3]
                    if c in VPAL: px[xx_, y] = mix(c, hexc('d8602a'), 0.45 if q < 1 + 1.6 / max(0.6, w) else 0.22) + (255,)
        # 줄기 아래 끝에 고인 용암 웅덩이 빛
        if path: glow(im, path[-1][0], min(HOR - 2, path[-1][1]), 16, 6, hexc('ff8a30'), 0.35)
    for f_ in flows: draw_flow(*f_)
    # 갈래: 큰 줄기 두 개에서 중간에 한 번씩 갈라짐
    for (pi, at, dx, seed) in ((0, 0.45, -1, 11), (1, 0.5, 1, 12)):
        path = flows[pi][0]
        if len(path) < 20: continue
        i0 = int(len(path) * at); x, y0 = path[i0]; r = random.Random(seed); bp = []
        vx = dx * 0.9
        for y in range(int(y0), HOR + 1):
            vx = vx * 0.9 + dx * 0.08 + r.uniform(-0.15, 0.15); x += vx
            if not (0 <= int(x) < W) or not cone[min(H - 1, y), int(x)]: break
            bp.append((x, y))
        draw_flow(bp, 2.6, seed)
    # 분출 알갱이 (위로)
    for k in range(70):
        a_ = rnd.uniform(-0.8, 0.8); rr = rnd.uniform(3, 40)
        x = int(VC + 2 + math.sin(a_) * rr * 0.9); y = int(VT - 4 - math.cos(a_) * rr * 1.1 + (rr / 40) ** 2 * 8)
        if 0 <= x < W - 1 and 0 <= y < H:
            c = LAVA_C[0] if rr < 10 else LAVA_C[1] if rr < 22 else LAVA_C[2] if rr < 32 else LAVA_C[3]
            px[x, y] = c + (255,)
            if rr < 18: px[x + 1, y] = c + (255,)
    # 지평선 안개 (화산 발치를 뒤 하늘 색으로 살짝 — 깊이감)
    lava_floor(im, rnd)
    # ── 화산 발치 돌무더기 띠: 지평선 일자 경계를 들쭉날쭉하게 (산 쪽은 두껍게) · 용암 줄기는 띠를 뚫고 바닥까지 ──
    rf = random.Random(19)
    prof = [0.0] * W
    for (cx_, a_, w_) in [(rf.uniform(0, W), rf.uniform(2, 5), rf.uniform(6, 20)) for _ in range(26)]:
        for x in range(W): prof[x] += a_ * math.exp(-((x - cx_) / w_) ** 2)
    lava_cols = {x for x in range(W) if px[x, HOR][:3] in LAVA_C}
    hw0 = halfw(HOR, 1)
    for x in range(W):
        cen = max(0.0, 1 - abs(x - VC) / (hw0 + 30))                  # 화산 가운데일수록 치마가 길게 퍼짐
        depth = int(2 + 16 * cen ** 1.3 + prof[x] * (0.8 + cen))
        depth = min(depth, 26)
        src = px[x, HOR][:3]
        for y in range(HOR + 1, HOR + 1 + depth):
            if y >= H - 1 or in_spot(x, y, 2): continue
            k = (y - HOR) / max(1, depth)
            if x in lava_cols or (x - 1 in lava_cols and x + 1 in lava_cols):
                px[x, y] = LAVA_C[2 if k < 0.6 else 3] + (255,); continue
            if BAYER[y & 3][x & 3] < (k - 0.6) * 40: continue                   # 맨 아래만 바닥과 성기게 섞임
            lv = lvl[min(H - 1, y), x] - int(k * 2.2)                           # 화산 명암 지도를 그대로 아래로 이어 감 (점점 어둡게)
            c = VPAL[max(1, min(len(VPAL) - 2, lv))]
            px[x, y] = c + (255,)
        yb = HOR + 1 + depth                                                     # 치마 끝 아래 그림자 한 줄
        if yb < H - 1 and not in_spot(x, yb, 2) and px[x, yb][:3] not in LAVA_C: px[x, yb] = shade(px[x, yb][:3], 0.72) + (255,)
    # 발치 안개: 지평선을 가운데로 위아래 모두 서서히 (일자 띠 없이)
    for y in range(HOR - 26, HOR + 22):
        k = 1 - abs(y - HOR) / (26 if y <= HOR else 22)
        for x in range(W):
            if px[x, y][:3] in VPAL and BAYER[y & 3][x & 3] < k * 8: px[x, y] = mix(px[x, y][:3], hexc('8a3a2a'), 0.32) + (255,)
    # 흩어진 돌멩이 (띠 아래 몇 개)
    for _ in range(40):
        x, y = rf.randrange(2, W - 3), HOR + rf.randrange(6, 22)
        if not in_spot(x, y, 3) and px[x, y][:3] not in LAVA_C:
            px[x, y] = VPAL[3] + (255,); px[x + 1, y] = VPAL[2] + (255,); px[x, y + 1] = hexc('140a0c') + (255,); px[x + 1, y + 1] = hexc('140a0c') + (255,)
    # ── 앞 바위: 바닥을 그린 뒤 얹고, 아래쪽은 땅에 묻힌 채 접지 그림자 ──
    ROCKP = [hexc('0e0809'), hexc('1c1214'), hexc('2c1e1e'), hexc('44302c'), hexc('6a4434'), hexc('a0603a')]
    for (cx, cy, rx, ry, seed) in ((12, 232, 24, 14, 1), (46, 238, 18, 9, 2), (236, 230, 28, 15, 3), (266, 236, 14, 10, 4), (196, 240, 13, 6, 5), (92, 240, 9, 5, 6)):
        base = cy + int(ry * 0.55)                              # 바위 밑동 (땅에 묻히는 줄)
        for y in range(base - 2, base + 5):                      # 접지 그림자: 밑동 아래 납작한 타원, 바닥만 어둡게
            for x in range(cx - rx - 4, cx + rx + 5):
                if 0 <= x < W and HOR < y < H - 1:
                    q = ((x - cx) / (rx + 4)) ** 2 + ((y - base - 1) / 3.2) ** 2
                    if q < 1: px[x, y] = shade(px[x, y][:3], 0.55 if q < 0.6 else 0.75) + (255,)
        # 각진 바위: 꼭짓점 몇 개짜리 다각형 (둥근 빵 모양 X) · 빛은 왼쪽 위 · 용암 불빛은 윗면 가장자리에만
        rr = random.Random(seed + 900); n = 7
        pts_ = []
        for k in range(n + 1):
            t_ = k / n; xk = cx - rx + 2 * rx * t_
            top_ = math.sin(math.pi * t_) ** 0.6 * (ry * 2.0) * rr.uniform(0.75, 1.1)
            pts_.append((xk + rr.uniform(-2, 2), base - top_))
        pts_ += [(cx + rx, base), (cx - rx, base)]
        m = poly(pts_, smooth=False); m[base + 1:, :] = False
        volume(im, m, ROCKP, light=(-0.6, -0.8), depth=0.35, outline=hexc('0a0506'), tilt=0.6)
        for x in range(W):                                      # 윗면 가장자리 = 뒤쪽 용암 불빛 (1px)
            col = np.nonzero(m[:, x])[0]
            if len(col): y0 = col.min(); px[x, y0 + 1] = mix(px[x, y0 + 1][:3], hexc('e0703a'), 0.6) + (255,)
        # 면 나누는 금 (꼭짓점에서 아래로 짧게) → 깎인 돌 느낌
        for (xk, yk) in pts_[2:n - 1:2]:
            for k in range(int(ry * 0.9)):
                x, y = int(xk + k * 0.3), int(yk + 2 + k)
                if 0 <= x < W and m[y, x]: px[x, y] = ROCKP[1] + (255,)
        for x in range(W):                                      # 밑동 줄: 외곽선 대신 땅과 맞닿은 어두운 줄
            if m[base, x]: px[x, base] = hexc('140a0c') + (255,)
    edges(im, 'lava')
    spot(im, hexc('241618'), hexc('4a3230'), hexc('5a3c36'), hexc('140c0e'))
    return im


def lava_floor(im, rnd):
    """땅: 갈라진 현무암 (비튼 보로노이 틈 · 일부만 · 틈 깊이 · 얼룩 색) + 구불구불한 용암 강 (매끈한 곡선, 폭은 원근) + 틈 사이 불빛."""
    px = im.load()
    G = [hexc('2a1a1c'), hexc('342224'), hexc('3c2828'), hexc('442e2c'), hexc('4e3430')]
    sky_grad(im, HOR + 1, H, [hexc('4a2a24'), hexc('402626'), hexc('3c2828'), hexc('3a2a2a')])
    # 갈라진 현무암: 보로노이 칸 경계를 잡음으로 비틀어 (곧은 변 X) · 일부만 남겨 (닫힌 타일 X) · 틈마다 깊이 (어두운 속 + 아래 밝은 턱)
    def noise(sx, sy, seed):
        r = np.random.RandomState(seed).rand(sy, sx).astype(np.float32)
        return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC) * 2 - 1
    n1, n2, n3, n4 = noise(14, 30, 1), noise(14, 30, 2), noise(7, 14, 3), noise(9, 20, 4)
    fine = noise(60, 110, 5)
    pts = []
    y = HOR + 2.0; step = 4.5
    while y < H + 20:
        for x in np.arange(-20, W + 20, step * 2.6): pts.append((x + rnd.uniform(-step, step), y + rnd.uniform(-step * 0.4, step * 0.4)))
        y += step; step *= 1.15
    pts = np.array(pts); tree = cKDTree(pts * [1, 2.3])
    ys, xs = np.mgrid[HOR + 1:H - 1, 0:W]
    persp = 0.3 + 0.7 * (ys - HOR) / (H - HOR)
    wx = xs + (n1[ys, xs] * 4 + fine[ys, xs] * 1.2) * persp * 2
    wy = (ys + (n2[ys, xs] * 2 + fine[ys, xs] * 0.6) * persp) * 2.3
    dist, idx = tree.query(np.stack([wx.ravel(), wy.ravel()], 1), k=2)
    gap = (dist[:, 1] - dist[:, 0]).reshape(ys.shape)
    thick = 1.2 + 2.2 * persp                                   # 가까울수록 굵은 틈
    keep = n3[ys, xs] > -0.45                                    # 일부 경계는 지워서 칸이 이어짐 (타일처럼 안 보이게)
    crack = (gap < thick) & keep
    tone = np.clip(((n4[ys, xs] + fine[ys, xs] * 0.35) * 1.6 + 2).round(), 0, 4).astype(int)
    hot = n3[ys, xs] + n1[ys, xs] * 0.5 > 0.55                   # 속에서 불빛이 새는 틈
    Hh, Ww = ys.shape
    for j in range(Hh):
        y = HOR + 1 + j
        for x in range(Ww):
            if in_spot(x, y, 2): continue
            if crack[j, x]:
                core = gap[j, x] < thick[j, x] * 0.45
                if hot[j, x]: c = hexc('ff8a2a') if core and persp[j, x] > 0.45 else hexc('c4401e')
                else: c = hexc('120a0c') if core else hexc('1e1214')
            elif j > 0 and crack[j - 1, x]:
                c = mix(G[min(4, tone[j, x] + 1)], hexc('8a3a2a'), 0.35 if hot[j - 1, x] else 0.0)   # 틈 바로 아래 = 빛 받는 턱
            else:
                c = G[tone[j, x]]
            px[x, y] = c + (255,)
    # 먼 땅은 지평선 안개로 살짝 밝게 (깊이감)
    for y in range(HOR + 1, HOR + 30):
        k = 1 - (y - HOR) / 30
        for x in range(W):
            if BAYER[y & 3][x & 3] < k * 10 and not in_spot(x, y, 2): px[x, y] = mix(px[x, y][:3], hexc('6a3a2c'), 0.35) + (255,)
    # 구불구불한 용암 강 (곡선 · 폭 원근)
    def river(ctrl, w0, w1):
        c = curve(ctrl, 14, closed=False)
        for (x0, y0), (x1, y1) in zip(c, c[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
            for k in range(n):
                tt = k / n; x = x0 + (x1 - x0) * tt; y = y0 + (y1 - y0) * tt
                p_ = (y - HOR) / (H - HOR); w = w0 + (w1 - w0) * p_; hh = max(1.2, w * 0.42)
                for yy_ in range(int(y - hh - 3), int(y + hh + 4)):
                    for xx_ in range(int(x - w - 4), int(x + w + 5)):
                        if not (0 <= xx_ < W and HOR < yy_ < H - 1) or in_spot(xx_, yy_, 2): continue
                        e2 = ((xx_ - x) / w) ** 2 + ((yy_ - y) / hh) ** 2
                        if e2 < 1:
                            lv = 0 if e2 < 0.12 else 1 if e2 < 0.35 else 2 if e2 < 0.6 else 3 if e2 < 0.85 else 4
                            cur = px[xx_, yy_][:3]
                            if cur in LAVA_C and LAVA_C.index(cur) <= lv: continue
                            px[xx_, yy_] = LAVA_C[lv] + (255,)
                        elif e2 < 2.0:
                            cur = px[xx_, yy_][:3]
                            if cur not in LAVA_C: px[xx_, yy_] = mix(cur, hexc('b8482a'), 0.45 if e2 < 1.4 else 0.2) + (255,)
    river([(-12, 258), (22, 262), (52, 276), (48, 296), (18, 314), (-14, 330)], 4, 15)
    river([(284, 246), (244, 256), (214, 272), (226, 296), (256, 318), (248, 360), (226, 400), (240, 440), (284, 470)], 3.5, 17)
    river([(194, 236), (200, 244), (206, 254), (212, 264), (220, 276)], 3.6, 5.5)      # 화산 오른쪽 줄기 → 오른쪽 큰 강으로 이어짐
    # 굳은 껍질 조각 (강 위 검은 점 덩어리, 흐름 방향)
    ys2, xs2 = np.nonzero(np.array([[px[x, y][:3] in LAVA_C[:3] for x in range(W)] for y in range(H)]))
    crng = random.Random(5)
    for k in crng.sample(range(len(ys2)), max(1, len(ys2) // 70)):
        x, y = int(xs2[k]), int(ys2[k])
        if y > HOR + 10 and x + 3 < W:
            for dx in range(1 + (y - HOR) // 50):
                if x + dx < W and px[x + dx, y][:3] in LAVA_C: px[x + dx, y] = LAVA_C[4 if dx == 0 else 5] + (255,)
    ROCK = [hexc('140c0e'), hexc('2c1e20'), hexc('46302e'), hexc('6a4a40'), hexc('a05a3a')]
    v2.rock(im, 222, 330, 13, 9, ROCK, 42); v2.rock(im, 34, 440, 15, 10, ROCK, 43); v2.rock(im, 84, 300, 6, 4, ROCK, 44); v2.rock(im, 238, 456, 9, 6, ROCK, 45)
    for _ in range(60):
        x, y = rnd.randrange(W), rnd.randrange(HOR + 4, H - 4)
        if not in_spot(x, y, 2): px[x, y] = (hexc('ffd060') if rnd.random() < 0.4 else hexc('ff7a30')) + (255,)


# ═════════════════════════ 발전소 ═════════════════════════
# v3 발전소를 바탕으로: 창 (달 · 별 · 창틀 입체) · 테슬라 코일 (애자 · 구리 감은선 · 둥근 고리 명암) · 굵은 번개 (흰 심 + 가지) · 구리 배관 · 빨간 경고등 · 주황 등
def plant():
    rnd = random.Random(67)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    bands(im, 0, HOR, [hexc('10161e'), hexc('141c26'), hexc('18222e'), hexc('1c2834'), hexc('202e3a')])
    # 높은 창 4개: 밤하늘 (디더링 그라데이션) + 별 + 달 (두 번째 창) + 먼 송전탑 실루엣 + 창틀 입체 (안쪽 위 밝게 · 아래 어둡게) + 창턱
    srnd = random.Random(3)
    for wi, wx in enumerate((14, 80, 146, 212)):
        for y in range(16, 76):
            t = (y - 16) / 60
            for x in range(wx, wx + 44):
                c = hexc('0f1e38') if t < 0.33 else hexc('16305a') if t < 0.66 else hexc('234a7a')
                f = (t * 3) % 1
                if t < 0.99 and f > 0.6 and BAYER[y & 3][x & 3] < (f - 0.6) * 40:
                    c = hexc('16305a') if t < 0.33 else hexc('234a7a') if t < 0.66 else hexc('2f6094')
                px[x, y] = c + (255,)
        for _ in range(7):
            x, y = wx + srnd.randrange(2, 42), srnd.randrange(18, 56)
            px[x, y] = (hexc('ffffff') if srnd.random() < 0.4 else hexc('9ab8e0')) + (255,)
        if wi == 1:                                           # 달 (빛무리)
            glow(im, wx + 31, 30, 14, 14, hexc('c8dcff'), 0.35)
            m = ell(wx + 31, 30, 6, 6)
            volume(im, m, [hexc('8a9ab8'), hexc('c4d0e4'), hexc('eef2fa'), hexc('ffffff')], light=(-0.8, -0.6), depth=0.6)
            for (cx, cy) in ((wx + 30, 31), (wx + 33, 28)): px[cx, cy] = hexc('a8b4cc') + (255,)
        for x in range(wx, wx + 44):                          # 먼 송전탑 · 산 실루엣 (창 아래쪽)
            yt = int(68 + 3 * math.sin(x / 9 + wi) + 2 * math.sin(x / 3.7))
            for y in range(yt, 76): px[x, y] = hexc('0c1828') + (255,)
        tx = wx + 10 + wi * 7 % 20
        d.line((tx, 52, tx - 4, 70), fill=hexc('0c1828') + (255,)); d.line((tx, 52, tx + 4, 70), fill=hexc('0c1828') + (255,))
        d.line((tx - 5, 56, tx + 5, 56), fill=hexc('0c1828') + (255,)); d.line((tx - 3, 62, tx + 3, 62), fill=hexc('0c1828') + (255,))
        px[tx, 51] = hexc('ff4a3a') + (255,)
        for k in range(3):                                    # 유리 반사 (굵은 빗금 2개, 디더링)
            for y in range(18, 74):
                x = wx + 6 + k * 14 + (74 - y) // 2
                for xx in (x, x + 1, x + 2):
                    if wx <= xx < wx + 44 and BAYER[y & 3][xx & 3] < 6 and k != 1: px[xx, y] = mix(px[xx, y][:3], hexc('a8d4f4'), 0.35) + (255,)
        FR = hexc('0a0f14')
        d.rectangle((wx - 3, 13, wx + 46, 78), outline=FR + (255,), width=3)
        d.line((wx - 3, 13, wx + 46, 13), fill=hexc('4a6276') + (255,)); d.line((wx - 3, 13, wx - 3, 78), fill=hexc('34485a') + (255,))
        d.line((wx + 22, 16, wx + 22, 76), fill=FR + (255,), width=2); d.line((wx + 21, 16, wx + 21, 76), fill=hexc('2a3a4a') + (255,))
        for y in (35, 56): d.line((wx, y, wx + 43, y), fill=FR + (255,), width=2); d.line((wx, y - 1, wx + 43, y - 1), fill=hexc('2a3a4a') + (255,))
        d.rectangle((wx - 5, 79, wx + 48, 82), fill=hexc('3a4e60') + (255,), outline=FR + (255,))
        d.line((wx - 4, 80, wx + 47, 80), fill=hexc('6a8498') + (255,))
        glow(im, wx + 22, 98, 34, 20, hexc('5a90c8'), 0.2)
    # 기둥 (I 빔) 3개 + 천장 트러스
    BEAM = [hexc('080c10'), hexc('1a2430'), hexc('2a3846'), hexc('3e5262')]
    for bx in (66, 132, 198):
        m = {(x, y) for x in range(bx - 4, bx + 5) for y in range(8, HOR)}
        paint(im, run_shade(m, BEAM, light=(1, 0)))
        for y in range(20, HOR, 22): px[bx - 2, y] = hexc('5a7488') + (255,); px[bx + 2, y] = hexc('5a7488') + (255,)
    d.rectangle((0, 0, W, 9), fill=hexc('0a0e14') + (255,))
    for x in range(-12, W + 12, 24):
        d.line((x, 9, x + 12, 1), fill=hexc('26323e') + (255,)); d.line((x + 12, 1, x + 24, 9), fill=hexc('26323e') + (255,))
    d.line((0, 9, W, 9), fill=hexc('34465a') + (255,))
    # 통로 (catwalk) + 난간 + 아래 등불
    d.rectangle((0, 108, W, 114), fill=hexc('2a3846') + (255,)); d.line((0, 108, W, 108), fill=hexc('5c7488') + (255,))
    d.line((0, 115, W, 115), fill=hexc('0a0e14') + (255,))
    for x in range(0, W, 3):
        if (x // 3) % 2 == 0: px[x, 111] = hexc('1e2a36') + (255,)
    d.line((0, 92, W, 92), fill=hexc('5c7488') + (255,)); d.line((0, 93, W, 93), fill=hexc('1a2430') + (255,))
    d.line((0, 100, W, 100), fill=hexc('3e5262') + (255,))
    for x in range(4, W, 12): d.line((x, 93, x, 107), fill=hexc('3e5262') + (255,)); px[x + 1, 94] = hexc('1a2430') + (255,)
    for lx in (34, 100, 170, 236):
        d.rectangle((lx - 5, 115, lx + 5, 117), fill=hexc('2a3846') + (255,), outline=hexc('0a0e14') + (255,))
        d.rectangle((lx - 3, 118, lx + 3, 119), fill=hexc('ffcf6a') + (255,)); px[lx - 1, 118] = hexc('fff6d0') + (255,)
        for y in range(119, 150):
            sp = (y - 119) * 0.55
            for x in range(int(lx - 3 - sp), int(lx + 4 + sp)):
                if 0 <= x < W and BAYER[y & 3][x & 3] < max(0, 8 - (y - 119) // 5): px[x, y] = mix(px[x, y][:3], hexc('ffb85a'), 0.26) + (255,)
    # 뒤 벽 계기판 (작은 램프 줄) — 통로 아래
    for bx0 in (4, 206):
        d.rectangle((bx0, 156, bx0 + 58, 206), fill=hexc('16202a') + (255,), outline=hexc('0a0e14') + (255,))
        for i in range(5):
            for j in range(3):
                c = ('6aff8a', 'ffd23f', '4ac8ff', 'ff5a4a')[(i * 3 + j * 7) % 4]
                px[bx0 + 7 + i * 11, 164 + j * 8] = hexc(c) + (255,); px[bx0 + 8 + i * 11, 164 + j * 8] = hexc(c) + (255,)
        d.rectangle((bx0 + 6, 190, bx0 + 52, 200), fill=hexc('0e2a22') + (255,))
        for x in range(bx0 + 7, bx0 + 52):
            y = 195 + int(3 * math.sin((x - bx0) / 3.0)); px[x, y] = hexc('6aff8a') + (255,)
    # ── 가운데 터빈 발전기 (옆으로 누운 원통) ──
    GX0, GX1, GY0, GY1 = 58, 212, 150, 222
    glow(im, 135, 186, 118, 64, hexc('ffd860'), 0.26)
    body = set()
    for y in range(GY0, GY1):
        ry = (GY1 - GY0) / 2; cy = (GY0 + GY1) / 2; k = math.sqrt(max(0, 1 - ((y - cy) / ry) ** 2))
        for x in range(int(GX0 + 12 * (1 - k)), int(GX1 - 12 * (1 - k)) + 1): body.add((x, y))
    CY = [hexc('0a0e12'), hexc('24303a'), hexc('3c4e5a'), hexc('5e7684'), hexc('9ab4c0')]
    for (x, y) in body:
        t = (y - GY0) / (GY1 - GY0)                          # 원통: 위가 밝고 아래로 어두움
        c = CY[4] if 0.12 < t < 0.18 else CY[3] if t < 0.34 else CY[2] if t < 0.7 else CY[1]
        if (x - GX0) % 14 == 0: c = shade(c, 0.7)             # 골 (세로 줄)
        elif (x - GX0) % 14 == 1: c = mix(c, hexc('ffffff'), 0.12)
        px[x, y] = c + (255,)
    for (x, y) in body:
        if any((x + a, y + b) not in body for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): px[x, y] = CY[0] + (255,)
    # 코일 창 (빛나는 띠) + 안의 번개
    for y in range(176, 198):
        for x in range(84, 187):
            q = abs(y - 187) / 11
            c = hexc('fffbe0') if q < 0.25 else hexc('ffe76a') if q < 0.55 else hexc('ffbf2a') if q < 0.85 else hexc('c8781a')
            if (x - 84) % 9 == 0: c = shade(c, 0.78)
            px[x, y] = c + (255,)
    d.rectangle((83, 175, 187, 198), outline=hexc('0a0e12') + (255,))
    bolt(im, [(88, 187), (120, 182), (150, 192), (182, 186)], hexc('ffffff'), hexc('7ad8ff'), rnd, 3)
    # 번개 표시 판 (위) · 받침 (경고 줄무늬)
    d.rectangle((122, 156, 148, 170), fill=hexc('1a2228') + (255,), outline=hexc('0a0e12') + (255,))
    d.polygon([(138, 158), (128, 165), (134, 165), (131, 170), (142, 162), (136, 162)], fill=hexc('ffd23f') + (255,))
    for y in range(222, HOR):
        for x in range(46, 225):
            px[x, y] = ((hexc('e8c040') if ((x + y) // 5) % 2 else hexc('1e2226')) if y < HOR - 3 else hexc('0e1216')) + (255,)
    d.line((46, 221, 224, 221), fill=hexc('6a7c8a') + (255,))
    # ── 구리 배관 (뒤 벽 → 발전기, 밸브 바퀴 빨강) ──
    PIPE = [hexc('2a1408'), hexc('6a3818'), hexc('a8622c'), hexc('d89048'), hexc('ffd09a')]
    for (pts, r) in ((((58, 126), (58, 176), (62, 176)), 3), (((212, 126), (212, 176), (208, 176)), 3), (((52, 126), (218, 126)), 2)):
        m = np.zeros((H, W), bool)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            mm = set(); capsule(mm, x0, y0, x1, y1, r)
            for (x, y) in mm:
                if 0 <= x < W and 0 <= y < H: m[y, x] = True
        volume(im, m, PIPE, light=(-0.5, -0.9), depth=0.8, outline=hexc('140a04'))
    for x in range(76, 200, 40):                              # 배관 이음매
        d.rectangle((x, 125, x + 2, 131), fill=hexc('d89048') + (255,), outline=hexc('140a04') + (255,))
    for (vx, vy) in ((58, 158), (212, 158)):
        d.ellipse((vx - 5, vy - 5, vx + 5, vy + 5), outline=hexc('2a0808') + (255,), width=3); d.ellipse((vx - 4, vy - 4, vx + 4, vy + 4), outline=hexc('e03a2a') + (255,))
        d.line((vx - 4, vy, vx + 4, vy), fill=hexc('e03a2a') + (255,)); d.line((vx, vy - 4, vx, vy + 4), fill=hexc('e03a2a') + (255,))
    # ── 빨간 경고등 (발전기 위 양쪽 + 벽) ──
    for (bx, by) in ((70, 150), (200, 150), (4, 86), (266, 86)):
        glow(im, bx, by, 16, 12, hexc('ff3a2a'), 0.4)
        d.rectangle((bx - 3, by, bx + 3, by + 3), fill=hexc('2a3038') + (255,), outline=hexc('0a0e12') + (255,))
        d.ellipse((bx - 3, by - 5, bx + 3, by + 1), fill=hexc('ff3a2a') + (255,), outline=hexc('5a0a08') + (255,)); px[bx - 1, by - 3] = hexc('ffd0c8') + (255,)
    # ── 테슬라 코일 2개: 받침 → 하얀 애자 (층층) → 구리 감은선 (빽빽한 가로줄 + 세로 빛) → 둥근 고리 (도넛, 명암) ──
    INS = [hexc('2a2e36'), hexc('8a92a0'), hexc('c4ccd8'), hexc('eef2f8')]
    COIL = [hexc('3a1a08'), hexc('7a3e16'), hexc('b86a2a'), hexc('e89a4a'), hexc('ffd8a0')]
    TOR = [hexc('0a1018'), hexc('3a4a58'), hexc('6e8496'), hexc('a8bccc'), hexc('dce8f2'), hexc('ffffff')]
    for tx in (28, 242):
        d.rectangle((tx - 11, HOR - 8, tx + 11, HOR - 1), fill=hexc('2a323a') + (255,), outline=hexc('0a0e12') + (255,))
        d.line((tx - 10, HOR - 7, tx + 10, HOR - 7), fill=hexc('5a6a78') + (255,))
        for i, y in enumerate(range(HOR - 10, 196, -6)):     # 애자 (위로 갈수록 작게)
            m = ell(tx, y, 9 - i * 0.6, 3)
            volume(im, m, INS, light=(-0.7, -0.7), depth=0.6, outline=hexc('14181e'))
        coil = np.zeros((H, W), bool); coil[130:196, tx - 6:tx + 7] = True
        volume(im, coil, COIL, light=(-1, 0), depth=1.0, tilt=0.0, outline=hexc('1a0a04'))
        for y in range(131, 195, 2):                          # 감은선
            for x in range(tx - 5, tx + 6):
                px[x, y] = shade(px[x, y][:3], 0.6) + (255,)
        tor = ell(tx, 124, 19, 8)
        volume(im, tor, TOR, light=(-0.6, -0.9), depth=0.7, outline=hexc('06090e'))
        hole = ell(tx, 122, 8, 2)
        for y, x in zip(*np.nonzero(hole)): px[int(x), int(y)] = hexc('141c26') + (255,)
        glow(im, tx, 124, 40, 34, hexc('6ad8ff'), 0.3)

    def zap(pts, rnd, jag=5, branches=2, w=2):
        # 굵은 번개: 바깥 보랏빛 번짐 → 하늘색 테두리 → 흰 심 + 짧은 가지
        path = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 6))
            for k in range(n):
                t = k / n; path.append((x0 + (x1 - x0) * t + (rnd.uniform(-jag, jag) if k else 0), y0 + (y1 - y0) * t + (rnd.uniform(-jag, jag) if k else 0)))
        path.append(pts[-1])
        for (x, y) in path[1:-1:2]: glow(im, x, y, 10, 10, hexc('8a7aff'), 0.18)
        d.line([(round(x), round(y)) for x, y in path], fill=hexc('3aa0ff') + (255,), width=w + 2)
        d.line([(round(x), round(y)) for x, y in path], fill=hexc('9ae8ff') + (255,), width=w)
        d.line([(round(x), round(y)) for x, y in path], fill=hexc('ffffff') + (255,), width=1)
        for _ in range(branches):
            i = rnd.randrange(1, len(path) - 1); x, y = path[i]
            bp = [(x, y)]
            for k in range(3): x += rnd.uniform(-7, 7); y += rnd.uniform(2, 7); bp.append((x, y))
            d.line([(round(a), round(b)) for a, b in bp], fill=hexc('3aa0ff') + (255,), width=2)
            d.line([(round(a), round(b)) for a, b in bp], fill=hexc('dff8ff') + (255,), width=1)
    zap([(44, 126), (60, 134), (72, 150), (84, 156)], rnd, 4, 2)
    zap([(226, 126), (210, 136), (200, 150), (188, 156)], rnd, 4, 2)
    zap([(16, 124), (8, 110), (14, 96)], rnd, 3, 1, 1)
    zap([(254, 124), (262, 108), (256, 98)], rnd, 3, 1, 1)
    # ── 바닥: 금속 판 (원근 격자) + 미끄럼 방지 점 + 빛 반사 + 케이블 ──
    bands(im, HOR, H, [hexc('222c36'), hexc('28323e'), hexc('2e3a46'), hexc('34404e'), hexc('3a4654'), hexc('3e4a58')])
    VX, VY = W / 2, HOR - 140
    ys = []; y = HOR + 3.0; gap = 5.0
    while y < H - 1: ys.append(int(y)); y += gap; gap *= 1.2
    for yi in ys:
        for x in range(W):
            if not in_spot(x, yi, 2): px[x, yi] = mix(px[x, yi][:3], hexc('141a20'), 0.6) + (255,)
            if yi + 1 < H - 1 and not in_spot(x, yi + 1, 2): px[x, yi + 1] = mix(px[x, yi + 1][:3], hexc('7a8c9a'), 0.22) + (255,)
    for k in range(-12, 13):
        xb = W / 2 + k * 34
        for yy in range(HOR, H - 1):
            x = int(VX + (xb - VX) * (yy - VY) / (H - VY))
            if 0 <= x < W and not in_spot(x, yy, 2): px[x, yy] = mix(px[x, yy][:3], hexc('141a20'), 0.5) + (255,)
    for yy in range(HOR + 6, H - 2, 6):                       # 미끄럼 방지 무늬 (짧은 빗금, 멀수록 촘촘)
        for x in range((yy * 3) % 8, W, 8):
            if not in_spot(x, yy, 4): px[x, yy] = mix(px[x, yy][:3], hexc('5a6a78'), 0.35) + (255,)
    for y in range(HOR + 1, H - 1):                           # 발전기 · 코일 빛 반사 (세로로 길게)
        f = (y - HOR) / (H - HOR)
        for cx, wd, col, a in ((135, 54, hexc('ffd860'), 0.34), (28, 12, hexc('6ad8ff'), 0.3), (242, 12, hexc('6ad8ff'), 0.3)):
            w2 = wd * (1 - f * 0.4)
            for x in range(int(cx - w2), int(cx + w2) + 1):
                if 0 <= x < W and not in_spot(x, y, 3) and BAYER[y & 3][x & 3] < max(0, 9 - int(f * 14)) * (1 - abs(x - cx) / (w2 + 1)):
                    px[x, y] = mix(px[x, y][:3], col, a) + (255,)
    for x in range(W):                                        # 바닥 케이블 2줄
        for base, amp, per in ((H - 46, 5, 24), (H - 30, 4, 31)):
            yy = int(base + amp * math.sin(x / per + base))
            if not in_spot(x, yy, 4): px[x, yy] = hexc('0c1014') + (255,); px[x, yy + 1] = hexc('26323c') + (255,)
    BOX = [hexc('1e1608'), hexc('7a5a24'), hexc('a07a30'), hexc('c8a048')]
    for bx, by, bw, bh in ((10, 330, 30, 22), (232, 314, 26, 18), (228, 452, 34, 24)):
        pix = run_shade({(x, y) for x in range(bw) for y in range(bh)}, BOX, light=(1, 0))
        for x in range(bw): pix[(x, 4)] = BOX[0]
        ground_shadow(im, bx + bw // 2 + 3, by, bw // 2 + 3, 3, 0.75)
        paint(im, pix, bx, by - bh)
        for x in range(bx + 4, bx + bw - 4, 6): px[x, by - bh + 11] = hexc('e8c040') + (255,)
    edges(im, 'plant')
    spot(im, hexc('263240'), hexc('44546a'), hexc('526478'), hexc('161e26'))
    return im


# ═════════════════════════ 밤 · 눈밭 ═════════════════════════

def night():
    """밤 (풀밭): draw_catch_bg.night() (CC0 하늘 · 달 · 산) 위에 — 맨 위 하늘 계단 → 디더링, 풀 포기 (달빛 끝), 달빛 길, 반딧불."""
    import draw_catch_bg as cb
    im = cb.night(); px = im.load()
    bot = px[0, H - 1]
    top = cb.load(cb.DUSK, 'parallax-mountain-bg.png').getpixel((W // 2, 0))
    y1 = HOR - 170
    for y in range(y1):                                        # 계단 없는 밤하늘 (같은 두 끝 색)
        f = y / y1 * 6; i = int(f); t = f - i
        for x in range(W):
            k = (i + (1 if t > (BAYER[y & 3][x & 3] + 0.5) / 16 else 0)) / 6
            px[x, y] = (int(22 + (top[0] - 22) * k), int(16 + (top[1] - 16) * k), int(44 + (top[2] - 44) * k), 255)
    for i in range(46):
        x = (i * 97 + 13) % W; y = (i * 53 + 7) % (HOR - 120)
        if y < y1:
            px[x, y] = (255, 250, 220, 255)
            if i % 9 == 0 and x + 1 < W: px[x + 1, y] = (255, 250, 220, 255); px[x, y + 1] = (230, 226, 210, 255)
    rnd = random.Random(88)
    # 달빛 길 (달 아래로, 바닥에 옅게)
    for y in range(HOR + 1, H - 1):
        f = (y - HOR) / (H - HOR); w2 = 22 + f * 40
        for x in range(int(118 - w2), int(118 + w2)):
            if 0 <= x < W and not in_spot(x, y, 3) and BAYER[y & 3][x & 3] < max(0, 5 - f * 6) * (1 - abs(x - 118) / w2):
                px[x, y] = mix(px[x, y][:3], hexc('9ab4d8'), 0.3) + (255,)
    # 풀 포기 (가까울수록 크게): 어두운 잎 + 달빛 받은 끝
    for _ in range(170):
        y = int(HOR + 6 + (rnd.random() ** 0.8) * (H - HOR - 10)); x = rnd.randrange(W)
        if in_spot(x, y, 10): continue
        f = (y - HOR) / (H - HOR); L = 2 + int(f * 7)
        for b, lean in ((-1, -0.6), (0, 0.1), (1, 0.6)):
            for t in range(L if b == 0 else L - 1):
                xx = int(x + b * 1.5 + lean * t); yy = y - t
                if 0 <= xx < W and HOR < yy < H - 1:
                    px[xx, yy] = (hexc('b4d4e0') if t == (L if b == 0 else L - 1) - 1 else hexc('1c3a3e') if t < L / 2 else hexc('2e5a5a')) + (255,)
    # 반딧불 (빛 번짐 + 밝은 점)
    for _ in range(16):
        x, y = rnd.randrange(8, W - 8), rnd.randrange(HOR - 30, H - 30)
        if in_spot(x, y, 14): continue
        glow(im, x, y, 7, 7, hexc('d8ff7a'), 0.35)
        px[x, y] = hexc('f8ffc8') + (255,)
        if rnd.random() < 0.5: px[x + 1, y] = hexc('d8ff7a') + (255,)
    for x in range(W): px[x, H - 1] = bot
    return im


def snow():
    from draw_catch_zone_bg import pine, ripples, rock
    im = Image.new('RGBA', (W, H)); px = im.load()
    bands(im, 0, HOR, [hexc('a9c3e0'), hexc('b5cce4'), hexc('c2d5e8'), hexc('cfdeec'), hexc('dce6f0'), hexc('e6edf4'), hexc('eef2f6')])
    for y in range(40, 100):                                 # 옅은 해 (구름 뒤)
        for x in range(170, 240):
            r = math.hypot(x - 204, y - 70)
            if r < 9: px[x, y] = hexc('f8f8f2') + (255,)
            elif r < 26 and BAYER[y & 3][x & 3] < (26 - r) / 2.2: px[x, y] = mix(px[x, y][:3], hexc('f4f4ee'), 0.5) + (255,)

    def mountain(peaks, base, col, shadowc, snowc, snowline, seed):
        """설산 줄 (v4): 실루엣 (봉우리 · 잔 능선) → 왼쪽 면 = 빛 · 오른쪽 면 = 그늘 → 위 = 눈 (아래 끝 들쭉날쭉) · 아래 = 드러난 바위 → 골짜기 줄."""
        r = random.Random(seed)
        top = []
        for x in range(W):
            yt = min(base - max(0, hgt - abs(x - cx) * sl) for cx, hgt, sl in peaks)
            top.append(yt + 2.2 * math.sin(x / 3.1 + seed) * (1 if yt < base - 4 else 0) + 1.5 * math.sin(x / 7.7))
        ROCKC = [shade(shadowc, 0.74), shade(shadowc, 0.88), shadowc, col]
        for x in range(W):
            yt = int(top[x]); near = min(peaks, key=lambda p: base - max(0, p[1] - abs(x - p[0]) * p[2]))
            right = x > near[0]
            dist = abs(x - near[0]) / max(1, near[1] / near[2])
            sl = snowline * (1 - dist * 0.35) + 5 * math.sin(x / 4.3 + seed) + 3 * math.sin(x / 1.7)
            for y in range(yt, base):
                if y - yt < sl:                                # 눈
                    if right: c = mix(snowc, shadowc, 0.42) if (y - yt) > 2 else mix(snowc, shadowc, 0.25)
                    else: c = snowc if (y - yt) > 1 else hexc('ffffff')
                    if right and BAYER[y & 3][x & 3] < 2 and y - yt > sl - 3: c = mix(snowc, shadowc, 0.6)
                else:                                          # 바위 (아래로 갈수록 눈 얼룩)
                    k = 0 if right else 2
                    c = ROCKC[k + (1 if (y - yt - sl) < 3 or BAYER[y & 3][x & 3] < 2 else 0)]
                    if y > base - 6: c = mix(c, snowc, 0.45 + (y - base + 6) * 0.08)
                px[x, y] = c + (255,)
            if yt < base: px[x, yt] = (hexc('ffffff') if not right else mix(snowc, shadowc, 0.2)) + (255,)
        # 골짜기 줄 (봉우리에서 비스듬히 아래로: 그늘 선 + 옆 빛 선)
        for (cx, hgt, sl) in peaks:
            ytop = base - hgt
            for side in (-1, 1):
                for j in range(2):
                    x0 = cx + side * (6 + j * 12); y0 = ytop + 8 + j * 10
                    for t in range(int(hgt * 0.55)):
                        x = int(x0 + side * t * 0.55 + 1.5 * math.sin(t / 3 + j)); y = y0 + t
                        if 0 <= x < W and top[x] + 2 < y < base - 2:
                            px[x, y] = shade(px[x, y][:3], 0.8) + (255,)
                            if 0 <= x - side < W and top[x - side] < y: px[x - side, y] = mix(px[x - side, y][:3], (255, 255, 255), 0.35) + (255,)
    mountain([(60, 92, 1.15), (150, 70, 1.0), (240, 104, 1.2)], HOR - 14, hexc('9cb0c8'), hexc('7a8eaa'), hexc('eef4fa'), 40, 1)
    mountain([(20, 40, 0.9), (110, 48, 0.85), (200, 36, 0.8)], HOR - 6, hexc('b4c4d6'), hexc('94a8c0'), hexc('f2f6fa'), 20, 2)
    for y in range(HOR - 6, HOR + 1):
        for x in range(W): px[x, y] = hexc('dce6f0') + (255,)
    TP = [hexc('24403e'), hexc('2e5450'), hexc('3c6a62'), hexc('4e8074'), hexc('4a3a30')]
    bands(im, HOR + 1, H, [hexc('cdd9e6'), hexc('d8e2ee'), hexc('e2eaf3'), hexc('eaf0f7'), hexc('eef4fa')])
    for x in range(-2, W + 4, 7): pine(im, x + (x * 13) % 4, HOR + 2, 10 + (x * 7) % 6, TP)
    # 눈더미 (밝은 윗면 · 그늘진 아랫면)
    for cxd, cyd, rx, ry in ((40, 300, 60, 10), (230, 280, 70, 9), (30, 452, 90, 18), (250, 440, 80, 16), (140, 262, 40, 5)):
        for y in range(cyd - ry, cyd + ry):
            for x in range(cxd - rx, cxd + rx):
                u, v = (x - cxd) / rx, (y - cyd) / ry
                if 0 <= x < W and u * u + v * v < 1 and v < 0.6 and not in_spot(x, y, 4):
                    c = hexc('fbfdff') if (u * 0.6 + v) < -0.35 else hexc('eef4fa') if v < 0.2 else hexc('d2deea')
                    px[x, y] = c + (255,)
    ripples(im, HOR + 20, H - 2, hexc('d4dfec'), 13, density=0.6, avoid=lambda x, y: in_spot(x, y))
    pine(im, 236, 302, 36, TP); pine(im, 22, 290, 26, TP); pine(im, 48, 456, 46, TP)
    ROCK = [hexc('4a5668'), hexc('6a788c'), hexc('8c9aae'), hexc('b4c0d0')]
    rock(im, 204, 448, 10, 7, ROCK, 21)
    for i in range(-7, 8): px[204 + i, 440 + (i * i) // 20] = hexc('f8fbff') + (255,)
    rnd = random.Random(31)                                   # 떨어지는 눈
    for _ in range(140):
        x, y = rnd.randrange(W), rnd.randrange(H)
        if in_spot(x, y, 2): continue
        px[x, y] = hexc('ffffff') + (255,)
        if y > HOR and rnd.random() < 0.5 and x + 1 < W: px[x + 1, y] = hexc('f0f6fc') + (255,)
    for x in range(W): px[x, 0] = hexc('a9c3e0') + (255,); px[x, H - 1] = hexc('eef4fa') + (255,)
    spot(im, hexc('b8c8da'), hexc('dbe5f0'), hexc('e8eff7'), hexc('98aac0'))
    return im


# ═════════════════════════ main ═════════════════════════
def main():
    out = os.path.join(ROOT, 'web', 'img', 'catch')
    made = {}
    for key, fn in (('dragon', dragon), ('lava', lava), ('plant', plant), ('snow', snow)):   # 밤 (night) 은 원래 그림 그대로 (2026-12-18 요청) — night() 는 남겨 두지만 안 씀
        im = fn(); im.convert('RGB').save(os.path.join(out, key + '.png')); made[key] = im
        print(key, 'top', im.getpixel((0, 0))[:3], 'bottom', im.getpixel((0, H - 1))[:3])
    sheet = Image.new('RGB', (len(made) * (W + 6), H), 'white')
    for i, im in enumerate(made.values()): sheet.paste(im.convert('RGB'), (i * (W + 6), 0))
    os.makedirs(os.path.join(ROOT, '.work'), exist_ok=True)
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(ROOT, '.work', 'catch_zone_bg_v4_preview.png'))


if __name__ == '__main__':
    main()
