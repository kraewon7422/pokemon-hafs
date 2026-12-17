"""잡기 화면 구역 배경 v3 (2026-12-17) — 발전소 (plant) · 용암 지대 (lava) · 용의 굴 (dragon) 다시 그림 + 동굴 (cave) 덧그림.
v2 (draw_catch_zone_bg.py) 의 그 셋은 밋밋했음 (빈 벽 + 작은 발전기 · 줄무늬 화산 · 선으로만 그린 용). 나머지 (해변 · 사막 · 동굴 · 눈밭) 는 v2 그대로.
외부 그림 없음 — 전부 이 스크립트에서 도트로 그림 (v2 의 도구 함수를 씀). 지평선 HOR · 포켓몬 자리 SPOT 은 v2 와 같음.
맨 윗줄 · 맨 아랫줄 색 = catch.js EDGE (plant · lava · dragon) 와 같아야 함 → 아래 TOP / BOT.
사용법: python tools/draw_catch_zone_bg_v3.py   (v2 를 다시 돌렸다면 그 뒤에 꼭 v3 도 — v2 가 plant · lava · dragon · cave 를 옛 그림으로 덮어씀)
    (미리보기: .work/catch_zone_bg_v3_preview.png, 2배)"""
import math
import os
import random
from PIL import Image, ImageDraw

import draw_catch_zone_bg as v2
from draw_catch_zone_bg import (W, H, HOR, SPOT, BAYER, hexc, mix, shade, bands, run_shade, paint, blob, capsule,
                                ground_shadow, spot, in_spot, rock)

TOP = {'plant': '10161e', 'lava': '160c12', 'dragon': '0e0a1a'}
BOT = {'plant': '3e4a58', 'lava': '3a2a2a', 'dragon': '2a2448'}


def polymask(pts):
    """다각형 → 마스크 (set of (x, y))."""
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    px = m.load(); return {(x, y) for y in range(H) for x in range(W) if px[x, y]}


def ellmask(x0, y0, x1, y1):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((x0, y0, x1, y1), fill=255)
    px = m.load(); return {(x, y) for y in range(max(0, int(y0)), min(H, int(y1) + 1)) for x in range(max(0, int(x0)), min(W, int(x1) + 1)) if px[x, y]}


def glow(im, cx, cy, rx, ry, col, a=0.4, avoid=None):
    """디더링 빛 번짐 (가운데 진하고 바깥으로 옅게)."""
    px = im.load()
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if not (0 <= x < W and 0 <= y < H) or (avoid and avoid(x, y)): continue
            q = math.hypot((x - cx) / rx, (y - cy) / ry)
            if q < 1 and (BAYER[y & 3][x & 3] + 0.5) / 16 < (1 - q) ** 1.2 * 1.25:
                px[x, y] = mix(px[x, y][:3], col, a * (1 - q * 0.6)) + (255,)


def bolt(im, pts, core, edge, rnd, jag=4):
    """번개 줄: 점 사이를 지그재그로 (가운데 밝은 줄 + 옆 테두리)."""
    d = ImageDraw.Draw(im); path = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 7))
        for k in range(n):
            t = k / n; path.append((x0 + (x1 - x0) * t + (rnd.uniform(-jag, jag) if k else 0), y0 + (y1 - y0) * t + (rnd.uniform(-jag, jag) if k else 0)))
    path.append(pts[-1])
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): d.line([(x + dx, y + dy) for x, y in path], fill=edge + (255,))
    d.line(path, fill=core + (255,))


def edges(im, key):
    px = im.load()
    for x in range(W): px[x, 0] = hexc(TOP[key]) + (255,); px[x, H - 1] = hexc(BOT[key]) + (255,)


# ═════════════════════════ 발전소 ═════════════════════════
# 큰 터빈 발전기 (가운데 · 노란 코일 창) + 양쪽 테슬라 코일 (번개) + 높은 창 (밤 하늘) + 통로 난간 + 금속 바닥 (빛 반사)
def plant():
    rnd = random.Random(67)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    bands(im, 0, HOR, [hexc('10161e'), hexc('141c26'), hexc('18222e'), hexc('1c2834'), hexc('202e3a')])
    # 높은 창 4개: 밤 하늘 (푸른 띠) + 창살 + 창에서 내려오는 차가운 빛
    for wx in (14, 80, 146, 212):
        for y in range(16, 76):
            for x in range(wx, wx + 44):
                t = (y - 16) / 60; c = mix(hexc('1d3a5e'), hexc('3a6c96'), t)
                if (x - wx + (76 - y)) % 23 in (0, 1, 2) and y < 70: c = mix(c, hexc('8fc4e8'), 0.35)    # 유리 반사 빗금
                px[x, y] = c + (255,)
        d.rectangle((wx - 2, 14, wx + 45, 77), outline=hexc('0a0f14') + (255,), width=2)
        d.line((wx + 22, 16, wx + 22, 76), fill=hexc('0a0f14') + (255,), width=2)
        for y in (35, 56): d.line((wx, y, wx + 43, y), fill=hexc('0a0f14') + (255,), width=2)
        d.line((wx - 2, 78, wx + 45, 78), fill=hexc('3c5468') + (255,))
        glow(im, wx + 22, 96, 34, 22, hexc('6aa8d8'), 0.22)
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
        d.rectangle((lx - 3, 116, lx + 3, 118), fill=hexc('ffe9a0') + (255,))
        for y in range(119, 150):
            sp = (y - 119) * 0.55
            for x in range(int(lx - 3 - sp), int(lx + 4 + sp)):
                if 0 <= x < W and BAYER[y & 3][x & 3] < max(0, 6 - (y - 119) // 6): px[x, y] = mix(px[x, y][:3], hexc('ffd98a'), 0.22) + (255,)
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
    # ── 테슬라 코일 2개 (고리 쌓은 기둥 + 꼭대기 둥근 고리) + 번개 ──
    for tx in (28, 242):
        for y in range(128, HOR):
            r = 5 if y > 140 else 4
            ring = ((y - 128) // 3) % 2
            for x in range(tx - r, tx + r + 1):
                u = (x - tx) / r
                c = (hexc('e8a860') if u < -0.4 else hexc('c07a3a') if u < 0.4 else hexc('7a4420')) if ring else hexc('3a2414')
                if abs(x - tx) == r: c = hexc('140c08')
                px[x, y] = c + (255,)
        tor = ellmask(tx - 15, 116, tx + 15, 130)
        paint(im, run_shade(tor, [hexc('0a0e12'), hexc('5a6e7a'), hexc('a8c0cc'), hexc('e4f2f8'), hexc('ffffff')]))
        glow(im, tx, 122, 34, 30, hexc('6ad8ff'), 0.32)
        d.rectangle((tx - 9, HOR - 6, tx + 9, HOR - 1), fill=hexc('1e2226') + (255,), outline=hexc('0a0e12') + (255,))
    bolt(im, [(40, 120), (60, 134), (74, 150)], hexc('ffffff'), hexc('5ac8ff'), rnd, 4)
    bolt(im, [(230, 120), (212, 138), (198, 152)], hexc('ffffff'), hexc('5ac8ff'), rnd, 4)
    bolt(im, [(22, 118), (14, 104), (18, 92)], hexc('e8fbff'), hexc('3aa0e0'), rnd, 3)
    bolt(im, [(250, 118), (258, 102)], hexc('e8fbff'), hexc('3aa0e0'), rnd, 3)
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


# ═════════════════════════ 용암 지대 ═════════════════════════
# 붉게 달아오른 하늘 + 아래서 비치는 재 구름 + 큰 화산 (분화구 불빛 · 비탈을 흐르는 용암 · 분출) + 먼 산 실루엣. 땅은 v2 와 같은 방식.
LAVA = v2.LAVA


def lava():
    rnd = random.Random(41)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    bands(im, 0, HOR, [hexc('160c12'), hexc('22101a'), hexc('34141e'), hexc('4c1a20'), hexc('6e2422'), hexc('9a3424'), hexc('c4502a')])
    # 재 구름: 뭉친 덩어리 여러 겹 (위 = 어둡게, 아랫단 = 붉게 비침)
    for cy, n, base in ((40, 7, 0), (74, 6, 13), (104, 5, 5)):
        for i in range(n):
            cx = base + i * (W + 40) // n - 10 + rnd.randint(-6, 6); rx = rnd.randint(22, 34); ry = rnd.randint(9, 14)
            m = blob(cx, cy, rx, ry, rnd.randint(0, 999), 0.22)
            for (x, y) in m:
                if not (0 <= x < W and 0 <= y < H): continue
                k = (cy + ry * 0.55 - y) / (ry * 1.5)
                c = hexc('2a161c') if k > 0.6 else hexc('3c1c22') if k > 0.3 else hexc('6a2a24') if k > 0.12 else hexc('a8482a')
                px[x, y] = c + (255,)
    # 먼 산 (양 옆, 어두운 실루엣)
    for x in range(W):
        for (cx, top, slope, col) in ((20, 150, 1.1, '2a141a'), (250, 140, 1.0, '2a141a'), (60, 176, 0.9, '361a1e'), (226, 170, 0.95, '361a1e')):
            yt = int(top + abs(x - cx) * slope + 3 * math.sin(x / 5))
            for y in range(max(0, yt), HOR): px[x, y] = hexc(col) + (255,)
    # 큰 화산 (가운데 약간 오른쪽): 몸통 + 결 + 분화구
    VC, VT = 150, 104
    cone = set()
    for y in range(VT, HOR):
        half = 18 + (y - VT) * 1.05 + 3 * math.sin(y / 6)
        for x in range(int(VC - half), int(VC + half) + 1):
            if 0 <= x < W: cone.add((x, y))
    for (x, y) in cone:
        u = (x - VC) / (18 + (y - VT) * 1.05)
        c = hexc('5a2a26') if u < -0.55 else hexc('44221f') if u < 0.1 else hexc('321a1a') if u < 0.6 else hexc('261416')
        if (y + int(x * 0.4)) % 11 == 0 and abs(u) < 0.9: c = shade(c, 0.75)          # 비탈 결
        px[x, y] = c + (255,)
    for (x, y) in cone:
        if (x - 1, y) not in cone or (x + 1, y) not in cone or (x, y - 1) not in cone: px[x, y] = hexc('1a0c0e') + (255,)
    # 분화구 불빛 + 분출 (불기둥 알갱이) + 연기
    glow(im, VC, VT, 46, 30, hexc('ff8a30'), 0.5)
    d.ellipse((VC - 18, VT - 4, VC + 18, VT + 5), fill=hexc('ffb040') + (255,)); d.ellipse((VC - 12, VT - 2, VC + 12, VT + 3), fill=hexc('fff0a0') + (255,))
    for k in range(70):
        a = rnd.uniform(-1.1, 1.1); r = rnd.uniform(4, 40)
        x = int(VC + math.sin(a) * r * 0.8); y = int(VT - 3 - math.cos(a) * r * 1.1)
        if 0 <= x < W and 0 <= y < H:
            c = hexc('fff4b0') if r < 12 else hexc('ffc040') if r < 24 else hexc('ff7a30')
            px[x, y] = c + (255,)
            if r < 20 and x + 1 < W: px[x + 1, y] = c + (255,)
    for k in range(46):                                       # 연기 기둥 → 구름으로 퍼짐
        y = VT - 30 - k * 2; r = 5 + k // 3
        for dx in range(-r, r + 1):
            x = VC + dx + int(7 * math.sin(k / 5))
            if 0 <= x < W and 0 <= y < H and BAYER[y & 3][x & 3] < 11 - k // 6:
                px[x, y] = mix(px[x, y][:3], hexc('2c1a1e') if dx < r * 0.3 else hexc('4a2a28'), 0.7) + (255,)

    def stream(pts, w):
        """비탈을 흐르는 용암: 가운데 노랑 · 바깥 빨강 + 옆 빛."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n):
                t = k / n; x = x0 + (x1 - x0) * t; y = int(y0 + (y1 - y0) * t)
                ww = w * (0.6 + 0.4 * (y - VT) / (HOR - VT))
                for xx in range(int(x - ww - 1), int(x + ww + 2)):
                    if not (0 <= xx < W and 0 <= y < HOR): continue
                    q = abs(xx - x) / (ww + 0.01)
                    if q <= 1.35: px[xx, y] = (LAVA[0] if q < 0.3 else LAVA[1] if q < 0.7 else LAVA[2] if q < 1.0 else LAVA[3]) + (255,)
    stream([(VC - 8, VT + 3), (VC - 14, 140), (VC - 28, 176), (VC - 30, 206), (VC - 46, HOR - 2)], 2.2)
    stream([(VC + 6, VT + 3), (VC + 12, 132), (VC + 30, 168), (VC + 36, 200), (VC + 58, HOR - 2)], 2.6)
    stream([(VC, VT + 4), (VC + 2, 150), (VC - 6, 190)], 1.4)
    for (gx, gy) in ((VC - 30, 200), (VC + 40, 196), (VC - 46, HOR - 6), (VC + 58, HOR - 6)): glow(im, gx, gy, 18, 12, hexc('ff7a30'), 0.25)
    # 가까운 검은 바위 등성이 (화산 앞은 낮게)
    m = set()
    for x in range(W):
        yt = int(HOR - 16 - 13 * abs(math.sin(x / 23)) - 6 * abs(math.sin(x / 7.3)))
        if 92 < x < 214: yt = HOR - 3 - int(3 * abs(math.sin(x / 9)))
        for y in range(yt, HOR + 1): m.add((x, y))
    paint(im, run_shade(m, [hexc('120c0e'), hexc('22181a'), hexc('34262a'), hexc('5a3a36')], light=(1, 0)))
    # ── 땅 (v2 와 같은 방식: 용암 강 · 빛 번짐 · 금 · 바위 · 불티) ──
    GROUND = [hexc('4a2a24'), hexc('3e2626'), hexc('3a2828'), hexc('3a2a2a')]
    bands(im, HOR + 1, H, GROUND)

    def flow(pts, w0, w1):
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for k in range(0, n + 1, 2):
                t = k / max(1, n); x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
                p = (y - HOR) / (H - HOR); w = w0 + (w1 - w0) * p; hh = max(1.5, w * 0.35)
                for yy in range(int(y - hh - 2), int(y + hh + 3)):
                    for xx in range(int(x - w - 2), int(x + w + 3)):
                        if not (0 <= xx < W and HOR < yy < H - 1) or in_spot(xx, yy, 2): continue
                        q = ((xx - x) / w) ** 2 + ((yy - y) / hh) ** 2
                        lvl = 0 if q < 0.25 else 1 if q < 0.55 else 2 if q < 0.9 else 3 if q < 1.35 else None
                        if lvl is None: continue
                        cur = px[xx, yy][:3]
                        if cur in LAVA and LAVA.index(cur) <= lvl: continue
                        px[xx, yy] = LAVA[lvl] + (255,)
    flow([(-10, 262), (40, 270), (80, 284), (60, 300), (20, 318), (-10, 330)], 5, 16)
    flow([(280, 250), (230, 262), (200, 278), (236, 300), (262, 330), (240, 380), (280, 420)], 4, 18)
    flow([(150, 240), (170, 250), (204, 262)], 2, 5)
    hot = [(x, y) for y in range(HOR + 1, H - 1, 3) for x in range(0, W, 3) if px[x, y][:3] == LAVA[1]]
    for (gx, gy) in hot[::5]:
        for dy in range(-12, 13):
            for dx in range(-16, 17):
                x, y = gx + dx, gy + dy
                if 0 <= x < W and HOR < y < H - 1 and px[x, y][:3] in GROUND and BAYER[y & 3][x & 3] < 4 and dx * dx / 256 + dy * dy / 144 < 1:
                    px[x, y] = mix(px[x, y][:3], hexc('a0402a'), 0.4) + (255,)
    for i in range(22):
        y = rnd.randrange(HOR + 8, H - 6); x = rnd.randrange(W)
        for k in range(10 + (y - HOR) // 6):
            if 0 <= x < W and not in_spot(x, y, 4) and px[x, y][:3] not in LAVA: px[x, y] = hexc('1c1012') + (255,)
            x += rnd.choice((1, 1, -1)); y = max(HOR + 2, min(H - 3, y + rnd.choice((0, 0, 1, -1))))
    ROCK = [hexc('140c0e'), hexc('2c1e20'), hexc('46302e'), hexc('6a4a40'), hexc('a05a3a')]
    rock(im, 222, 318, 13, 9, ROCK, 42); rock(im, 34, 440, 15, 10, ROCK, 43); rock(im, 74, 300, 6, 4, ROCK, 44); rock(im, 238, 456, 9, 6, ROCK, 45)
    for _ in range(80):
        x, y = rnd.randrange(W), rnd.randrange(20, H - 20)
        if not in_spot(x, y, 2): px[x, y] = (hexc('ffd060') if rnd.random() < 0.4 else hexc('ff7a30')) + (255,)
    edges(im, 'lava')
    spot(im, hexc('241618'), hexc('4a3230'), hexc('5a3c36'), hexc('140c0e'))
    return im


# ═════════════════════════ 용의 굴 ═════════════════════════
# 동굴 안 오래된 신전: 벽에 새긴 큰 용 머리 (뿔 · 빛나는 눈 · 입 속 보랏빛 불) + 양쪽 기둥 + 불꽃 화로 + 종유석 + 수정 + 바닥 안개
def dragon():
    rnd = random.Random(51)
    im = Image.new('RGBA', (W, H)); px = im.load(); d = ImageDraw.Draw(im)
    bands(im, 0, HOR, [hexc('0e0a1a'), hexc('140f24'), hexc('18122c'), hexc('1c1634'), hexc('221a3e')])
    # 안쪽 벽 (울퉁불퉁한 돌 · 벽돌 결)
    for x in range(W):
        yt = int(40 + 10 * math.sin(x / 31) + 5 * math.sin(x / 9))
        for y in range(yt, HOR):
            c = hexc('241c3c')
            if (y - yt) % 14 == 0 or (x + ((y - yt) // 14) * 11) % 26 == 0: c = hexc('1a1430')
            elif (y - yt) % 14 == 1: c = hexc('2e2450')
            px[x, y] = c + (255,)
        px[x, yt] = hexc('3c3060') + (255,)
    # 뒤쪽 보랏빛 (용 머리 뒤에서 비침)
    glow(im, 135, 140, 110, 90, hexc('7a4ad0'), 0.28)
    # ── 용 머리 (정면, 돌 부조) ──
    STONE = [hexc('0a0716'), hexc('2e2650'), hexc('4a3e78'), hexc('6e62a4'), hexc('9a90cc')]
    horns = set()
    for side in (-1, 1):                                       # 뿔: 바깥 위로 휘어짐
        for t in range(0, 40):
            f = t / 40; x = 135 + side * (30 + 34 * f + 10 * f * f); y = 96 - 58 * f + 18 * f * f
            r = 7 * (1 - f) + 1.2
            capsule(horns, x, y, x, y, r)
    paint(im, run_shade(horns, STONE[:4] + [STONE[4]]))
    head = polymask([(135, 70), (160, 78), (178, 96), (180, 122), (170, 146), (160, 172), (150, 196), (135, 204), (120, 196), (110, 172),
                     (100, 146), (90, 122), (92, 96), (110, 78)])
    frills = set()
    for side in (-1, 1):                                       # 볼 지느러미
        frills |= polymask([(135 + side * 40, 100), (135 + side * 66, 112), (135 + side * 58, 124), (135 + side * 70, 136), (135 + side * 52, 142), (135 + side * 40, 140)])
    paint(im, run_shade(frills, STONE))
    paint(im, run_shade(head, STONE))
    for y in range(80, 200, 9):                                # 비늘 결 (콧등)
        for x in range(124, 147, 6):
            if (x, y) in head and (x + 3, y + 3) in head: d.arc((x - 3, y - 2, x + 3, y + 4), 20, 160, fill=STONE[1] + (255,))
    # 눈 (빛남) · 눈썹 · 콧구멍
    for side in (-1, 1):
        ex = 135 + side * 24
        d.polygon([(ex - 13 * side, 104), (ex + 10 * side, 98), (ex + 12 * side, 106), (ex - 8 * side, 110)], fill=STONE[0] + (255,))
        glow(im, ex, 112, 20, 14, hexc('5af0ff'), 0.45)
        d.polygon([(ex - 9 * side, 110), (ex + 8 * side, 108), (ex + 6 * side, 116), (ex - 6 * side, 116)], fill=hexc('8af4ff') + (255,))
        d.line((ex - 4 * side, 112, ex + 4 * side, 112), fill=hexc('ffffff') + (255,))
        d.polygon([(ex - 13 * side, 104), (ex + 14 * side, 96), (ex + 16 * side, 100), (ex - 10 * side, 108)], fill=STONE[3] + (255,))
        d.ellipse((135 + side * 10 - 3, 176, 135 + side * 10 + 3, 182), fill=STONE[0] + (255,))
    # 벌린 입 (보랏빛 불꽃 구슬) + 이빨
    d.polygon([(112, 150), (158, 150), (152, 168), (118, 168)], fill=hexc('140a24') + (255,))
    glow(im, 135, 159, 30, 20, hexc('c070ff'), 0.5)
    d.ellipse((126, 151, 144, 167), fill=hexc('b060ff') + (255,)); d.ellipse((130, 154, 140, 164), fill=hexc('f0c8ff') + (255,))
    for x in range(114, 157, 7):
        d.polygon([(x, 150), (x + 5, 150), (x + 2, 156)], fill=hexc('e8e0f8') + (255,))
        d.polygon([(x + 1, 168), (x + 5, 168), (x + 3, 163)], fill=hexc('d0c8e8') + (255,))
    # ── 양쪽 기둥 + 화로 (보랏빛 불꽃) ──
    PIL_ = [hexc('0a0716'), hexc('2a2248'), hexc('40366a'), hexc('5c5092'), hexc('8478be')]
    for cx in (22, 248):
        col = {(x, y) for x in range(cx - 11, cx + 12) for y in range(70, HOR)}
        paint(im, run_shade(col, PIL_, light=(1, 0) if cx > 135 else (-1, -1)))
        for y in range(86, HOR, 24): d.line((cx - 11, y, cx + 11, y), fill=PIL_[1] + (255,))
        d.rectangle((cx - 15, 62, cx + 15, 70), fill=PIL_[3] + (255,), outline=PIL_[0] + (255,))
        d.polygon([(cx - 12, 62), (cx + 12, 62), (cx + 8, 54), (cx - 8, 54)], fill=hexc('3a2a24') + (255,), outline=hexc('120a08') + (255,))
        glow(im, cx, 42, 30, 30, hexc('b070ff'), 0.4)
        for k in range(60):                                    # 불꽃 (위로 갈수록 좁고 밝게)
            t = rnd.random(); y = int(54 - t * 26); x = int(cx + rnd.uniform(-8, 8) * (1 - t) ** 0.8)
            c = hexc('ffffff') if t < 0.25 and abs(x - cx) < 3 else hexc('e0b0ff') if t < 0.5 else hexc('a050f0') if t < 0.8 else hexc('6a28c0')
            if 0 <= x < W: px[x, y] = c + (255,)
    # 종유석 (v2 와 같은 방식)
    ST = [hexc('0c0818'), hexc('241c40'), hexc('362a5a'), hexc('4c3e78'), hexc('6a5aa0')]
    x = -3
    while x < W:
        wdt = rnd.choice((5, 7, 9, 13)); ln = int(wdt * rnd.uniform(2.2, 4.2)) + (rnd.randint(8, 22) if rnd.random() < 0.25 else 0)
        m = set()
        for y in range(ln):
            half = (wdt / 2) * (1 - y / ln) ** 0.8
            for xx in range(int(-half), int(half) + 1): m.add((xx, y))
        if not (110 < x < 160 and ln > 40): paint(im, run_shade(m, ST, light=(1, 0)), x + wdt // 2, 0)
        x += wdt + rnd.randint(0, 5)
    for xx in range(W):
        yb = int(6 + 3 * math.sin(xx / 13) + 2 * math.sin(xx / 4.1))
        for y in range(yb): px[xx, y] = (hexc('0e0a1a') if y < yb - 1 else hexc('3c3060')) + (255,)
    # 계단 (머리 아래, 지평선 쪽)
    for i, (y0, w) in enumerate(((HOR - 22, 70), (HOR - 14, 84), (HOR - 6, 98))):
        d.rectangle((135 - w, y0, 135 + w, y0 + 7), fill=(hexc('3a3062') if i % 2 == 0 else hexc('342c58')) + (255,), outline=hexc('0e0a1a') + (255,))
        d.line((136 - w, y0 + 1, 134 + w, y0 + 1), fill=hexc('5a4e8a') + (255,))
    # ── 바닥: 돌 바닥 + 금 + 자갈 + 수정 + 안개 ──
    bands(im, HOR, H, [hexc('1c1834'), hexc('201c3c'), hexc('242040'), hexc('282246'), hexc('2a2448')])
    for y in range(HOR + 1, H - 1):                            # 머리 빛이 바닥에 비침
        f = (y - HOR) / (H - HOR)
        for x in range(60, 211):
            if BAYER[y & 3][x & 3] < max(0, 6 - int(f * 12)) * (1 - abs(x - 135) / 76) and not in_spot(x, y, 3):
                px[x, y] = mix(px[x, y][:3], hexc('a070ff'), 0.25) + (255,)
    for i in range(18):
        y = rnd.randrange(HOR + 6, H - 8); x = rnd.randrange(W)
        for k in range(12 + (y - HOR) // 5):
            if 0 <= x < W and not in_spot(x, y, 6):
                px[x, y] = hexc('120e22') + (255,)
                if y + 1 < H - 1: px[x, y + 1] = mix(px[x, y + 1][:3], hexc('5a4c8a'), 0.35) + (255,)
            x += 1 if i % 2 else -1; y = max(HOR + 2, min(H - 3, y + rnd.choice((0, 0, 0, 1, -1))))
    PEB = [hexc('0e0a1a'), hexc('2a2448'), hexc('3e3664'), hexc('5a4e88')]
    for i in range(46):
        y = int(HOR + 6 + (rnd.random() ** 1.3) * (H - HOR - 12)); x = rnd.randrange(W)
        if in_spot(x, y, 8): continue
        sz = 1 + int((y - HOR) / (H - HOR) * 4)
        if sz <= 1: px[x, y] = PEB[2] + (255,); continue
        m = blob(0, 0, sz + 0.5, sz * 0.6 + 0.5, i + 100, 0.1); yb = max(yy for _, yy in m); paint(im, run_shade(m, PEB), x, y - yb)

    def crystal(cx, fy, h, col):
        dark, mid, lit, hi = shade(col, 0.45), shade(col, 0.7), col, mix(col, (255, 255, 255), 0.6)
        glow(im, cx, fy - h // 2, h + 10, h + 10, col, 0.3)
        for ox, hh, lean in ((-5, h * 0.55, -1), (5, h * 0.7, 1), (0, h, 0), (9, h * 0.4, 2)):
            m = set(); hh = int(hh); w2 = max(2, int(h * 0.15))
            for y in range(hh):
                half = w2 if y < hh - w2 else (hh - y)
                for xx in range(-half, half + 1): m.add((xx + int(lean * y * 0.25), -y))
            paint(im, run_shade(m, [dark, mid, lit, hi], light=(1, 0)), cx + ox, fy)
    crystal(30, 306, 24, hexc('7ab8ff')); crystal(240, 298, 18, hexc('c08aff')); crystal(246, 458, 22, hexc('9a9aff')); crystal(20, 452, 14, hexc('c08aff'))
    for y in range(HOR + 2, H - 1):                            # 바닥 안개 (옅은 보랏빛 띠, 디더링)
        for x in range(W):
            k = 0.5 + 0.5 * math.sin(x / 19 + y / 7) * math.sin(x / 47 - y / 13)
            if k > 0.72 and BAYER[y & 3][x & 3] < 5 and not in_spot(x, y, 2): px[x, y] = mix(px[x, y][:3], hexc('8a78c8'), 0.25) + (255,)
    for _ in range(46):
        x, y = rnd.randrange(W), rnd.randrange(30, H - 10)
        if not in_spot(x, y, 2): px[x, y] = (hexc('bfe8ff') if rnd.random() < 0.5 else hexc('e0c8ff')) + (255,)
    edges(im, 'dragon')
    spot(im, hexc('1a1630'), hexc('342c58'), hexc('3e3468'), hexc('0e0a1a'))
    return im


# ═════════════════════════ 동굴 (v2 + 덧그림) ═════════════════════════
# v2 동굴은 위쪽 절반이 텅 빈 어둠 → 먼 바위 아치 (수정이 박힘) + 천장 틈으로 내려오는 빛줄기 + 떠다니는 먼지
def cave():
    rnd = random.Random(23)
    im = v2.cave(); px = im.load()
    BG = {hexc(c) for c in ('28414b', '243a44', '20333d', '1c2d36', '1a2a33', '1d2f38', '22363f')}
    bg = lambda x, y: px[x, y][:3] in BG
    # 먼 바위 아치 (배경 위에만)
    ARCH = [hexc('101c22'), hexc('1a2c34'), hexc('22383f'), hexc('2c4650')]
    m = set()
    for x in range(30, W):
        top = int(104 + 26 * ((x - 160) / 120) ** 2 + 3 * math.sin(x / 6) + 2 * math.sin(x / 2.7)); bot = int(top + 30 - 10 * ((x - 160) / 120) ** 2 + 4 * math.sin(x / 11))
        for y in range(top, bot): m.add((x, y))
    for y in range(120, HOR - 18):                             # 아치 다리 (왼쪽, 아래로 넓어짐)
        w = 22 + (y - 120) // 6
        for x in range(28, 28 + w): m.add((x + int(3 * math.sin(y / 9)), y))
    paint(im, {k: v for k, v in run_shade(m, ARCH).items() if bg(*k)})
    # 아치에 박힌 수정 (빛남)
    for cx, cy, col in ((88, 128, '6ee0d8'), (156, 128, '8ab0f0'), (222, 134, '6ee0d8'), (44, 186, '8ab0f0')):
        glow(im, cx, cy, 22, 16, hexc(col), 0.32, avoid=lambda x, y: not bg(x, y) and px[x, y][:3] not in ARCH)
        for k, (dx, hh) in enumerate(((-3, 5), (0, 8), (3, 6))):
            for j in range(hh):
                x, y = cx + dx, cy - j
                if 0 <= x < W: px[x, y] = (hexc('e8fffc') if j > hh - 3 else hexc(col)) + (255,)
    # 천장 틈 → 빛줄기 (비스듬히, 디더링) + 먼지
    for y in range(12, HOR + 40):
        f = (y - 12) / (HOR + 28)
        cx = 186 - f * 50; half = 8 + f * 34
        for x in range(int(cx - half), int(cx + half) + 1):
            if 0 <= x < W and 0 <= y < H - 1 and not in_spot(x, y, 4):
                edge = 1 - abs(x - cx) / half
                if (BAYER[y & 3][x & 3] + 0.5) / 16 < edge * (0.55 - f * 0.4): px[x, y] = mix(px[x, y][:3], hexc('bfe6ee'), 0.22) + (255,)
    for _ in range(40):
        y = rnd.randrange(20, HOR + 30); f = (y - 12) / (HOR + 28); x = int(186 - f * 50 + rnd.uniform(-1, 1) * (8 + f * 34))
        if 0 <= x < W and not in_spot(x, y, 2): px[x, y] = hexc('e8fbff') + (255,)
    edges_c = (hexc('28414b'), hexc('366a84'))
    for x in range(W): px[x, 0] = edges_c[0] + (255,); px[x, H - 1] = edges_c[1] + (255,)
    return im


def main():
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'img', 'catch')
    scenes = (('plant', plant), ('lava', lava), ('dragon', dragon), ('cave', cave))
    sheet = Image.new('RGB', ((W + 4) * len(scenes), H), (255, 0, 255))
    for i, (n, fn) in enumerate(scenes):
        im = fn().convert('RGB')
        im.save(os.path.join(out, f'{n}.png'), optimize=True)
        sheet.paste(im, (i * (W + 4), 0))
        print(n, 'top', im.getpixel((W // 2, 0)), 'bottom', im.getpixel((W // 2, H - 1)), 'colours', len(im.getcolors(1 << 16) or []), os.path.getsize(os.path.join(out, f'{n}.png')), 'bytes')
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(root, '.work'), exist_ok=True)
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(root, '.work', 'catch_zone_bg_v3_preview.png'))


if __name__ == '__main__':
    main()
