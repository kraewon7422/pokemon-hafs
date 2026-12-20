# build_city v1 (2026-12-20) — 합스 시티 (사파리존 남쪽 출구 너머 도시) 지도 그림 + 칸 자료 만들기
#   python tools/build_city.py           → web/img/city/<지도>-0.png · -1.png (물 · 꽃 2장) · -over.png (사람 위에 덮는 윗부분)
#                                          web/img/city/npcs.png (사람 19명) · web/js/safari-city.js (칸 · 문 · 자리 이름)
#   python tools/build_city.py --preview → .work/r70/prev-<지도>.png (칸 눈금 + 막힌 칸 표시) 도 같이
# 땅 (풀 · 나무 · 물 · 모랫길 · 울타리 · 꽃) = 사파리존 타일 (web/img/safari-tiles.png) · 돌길 · 건물 · 사람 = tools/city_assets.py (직접 찍은 도트 + 도시 그림에서 정리한 조각)
# 칸 글자: . 풀  p 돌길  s 모랫길 (광장)  a 바닷가 모래  ~ 물  T 나무  F 울타리  f 꽃  b 덤불  S 표지판  L 가로등  X 건물 (막힘)  D 문  o 소품 (막힘)  r 물속 바위
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_assets
import city_draw
import build_gyms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS = 16
TI = json.loads(re.search(r'\{.*\}', open(os.path.join(ROOT, 'web', 'img', 'safari-tiles.js'), encoding='utf-8').read(), re.S).group(0))
SHEET = Image.open(os.path.join(ROOT, 'web', 'img', 'safari-tiles.png')).convert('RGBA')
TILES, SP = city_assets.gather()
SP['brock'] = None  # 아래에서 채움
SOLID = set('~TFbSLXDor')


def st(name):
    x, y, w, h = TI[name]
    return SHEET.crop((x, y, x + w, y + h))


# 돌길 타일에서 풀색을 빼 둠 (사파리존 풀 위에 얹음)
def _nograss(im):
    a = np.asarray(im.convert('RGBA')).copy()
    g = (a[..., 1].astype(int) > a[..., 0].astype(int) + 20) & (a[..., 1] > a[..., 2])
    a[..., 3] = np.where(g, 0, 255)
    return Image.fromarray(a, 'RGBA')
PT = {k: _nograss(v) for k, v in TILES.items() if k.startswith('p')}
SP['brock'] = st('brock')


def _schoolcap():
    """학교 원본은 건물 위쪽이 잘려 있어, 같은 색으로 처마 (12px · 양쪽 2px 내밀기) 를 얹음."""
    w = 180
    im = Image.new('RGBA', (w, 12)); px = im.load()
    OUT, HI, CR, CS, OR = (66, 73, 107, 255), (240, 238, 222, 255), (222, 219, 198, 255), (165, 170, 123, 255), (206, 113, 41, 255)
    for x in range(w):
        for y in range(12):
            if y >= 10:
                if 2 <= x < w - 2:
                    px[x, y] = OUT if x in (2, w - 3) else OR
            else:
                px[x, y] = OUT if y in (0, 9) or x in (0, w - 1) else HI if y < 3 else CR if y < 7 else CS
    return im
SP['schoolcap'] = _schoolcap()


def _cliff(wpx, hpx=54, seed=7):
    """학교 뒤 바위 벼랑 (학교 원본 귀퉁이 바위의 5색으로 찍은 돌 층): 줄마다 크기가 다른 돌덩이 · 왼쪽 위 밝은 모 · 오른쪽 아래 그늘."""
    import random
    rnd = random.Random(seed)
    BASE, ALT, DK, HI, TOP, LN = (132, 89, 90, 255), (156, 113, 115, 255), (99, 65, 82, 255), (189, 146, 140, 255), (222, 178, 165, 255), (66, 49, 66, 255)
    im = Image.new('RGBA', (wpx, hpx), DK); d = ImageDraw.Draw(im)
    y = 3; r = 0
    while y < hpx - 1:
        bh = (9, 8, 10, 9, 8, 10)[r % 6]
        x = -rnd.randint(0, 9)
        while x < wpx:
            bw = rnd.randint(9, 17)
            c = ALT if rnd.random() < 0.3 else BASE
            x0, y0, x1, y1 = x, y, x + bw - 2, min(hpx - 2, y + bh - 2)
            d.rectangle([x0, y0, x1, y1], fill=c)
            d.line([x0, y0, x1 - 1, y0], fill=HI if c == BASE else TOP); d.line([x0, y0, x0, y1 - 1], fill=HI if c == BASE else TOP)
            d.point([(x0, y0), (x1, y0), (x0, y1), (x1, y1)], fill=DK)                                     # 모서리를 둥글게
            if bw > 12:
                d.line([x0 + 4, y0 + (y1 - y0) // 2 + 1, x0 + bw // 2, y0 + (y1 - y0) // 2 + 1], fill=DK)   # 갈라진 금
            x += bw
        y += bh; r += 1
    d.rectangle([0, 0, wpx - 1, 0], fill=LN); d.rectangle([0, 1, wpx - 1, 2], fill=TOP); d.rectangle([0, hpx - 1, wpx - 1, hpx - 1], fill=LN)
    d.rectangle([0, 0, 0, hpx - 1], fill=LN); d.rectangle([wpx - 1, 0, wpx - 1, hpx - 1], fill=LN)
    return im


def _school_norock(im):
    """학교 원본 귀퉁이의 바위 픽셀을 투명하게 — 뒤에 깐 벼랑이 이어져 보이게."""
    ROCK = {(132, 89, 90), (99, 65, 82), (222, 178, 165), (156, 113, 115), (189, 146, 140)}
    im = im.copy(); px = im.load()
    for y in range(0, 44):
        for x in list(range(0, 34)) + list(range(206, 240)):
            if px[x, y][:3] in ROCK:
                px[x, y] = (0, 0, 0, 0)
    return im
SP['school'] = _school_norock(SP['school'])
SP['schoolgate'] = SP['school'].crop((72, 146, 168, 160))


# ── 학교 원본 그림 (art/city-src/n22.png) 에서 그대로 잘라 오는 것: 침엽수 기둥 · 바위 ──────────────────
_N22 = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'city-src', 'n22.png')).convert('RGB')
_N22_GRASS = {(115, 195, 165), (165, 211, 198), (66, 178, 132)}


def _pine_parts():
    """원본 왼쪽 가장자리의 침엽수 (16px 폭): 꼭대기 (41~58행) · 반복되는 단 (59~74행) · 밑동 + 그림자 (91~119행)."""
    def cut(y0, y1):
        im = _N22.crop((0, y0, 16, y1 + 1)).convert('RGBA'); px = im.load()
        for y in range(im.height):
            for x in range(16):
                if px[x, y][:3] in _N22_GRASS:
                    px[x, y] = (0, 0, 0, 0)
        return im
    return cut(41, 58), cut(59, 74), cut(91, 119)


_PINE = _pine_parts()


def pine(k):
    """세로로 k칸 이어진 나무 기둥 한 줄 (높이 16k+15: 꼭대기가 맨 위 칸 위로 15px 올라옴) — 원본과 같은 쌓임."""
    cap, mid, base = _PINE
    k = max(2, k)
    im = Image.new('RGBA', (16, 16 * k + 15))
    im.alpha_composite(cap, (0, 0))
    for i in range(k - 2):
        im.alpha_composite(mid, (0, 18 + 16 * i))
    im.alpha_composite(base, (0, 18 + 16 * (k - 2)))
    return im


def _searock(left, small=False):
    """원본 위쪽 모서리의 바위를 그대로 (큰 것 32×33 · 작은 것은 그 가운데 16×17): 모서리를 깎고 짙은 테 + 물 그림자만 더함.
    left=왼쪽 모서리 것, 아니면 오른쪽 것."""
    if small:
        W, H = 16, 17
        x0 = 9 if left else 215                              # 어두운 면 + 밝은 윗면이 반씩 걸치는 자리
        src = _N22.crop((x0, 6, x0 + W, 6 + H)).convert('RGBA')
        cutL, cutB = [6, 4, 3, 2, 1, 1, 0], [5, 3, 2, 1, 0]
    else:
        W, H = 32, 33
        src = _N22.crop((0, 0, 32, 33) if left else (208, 0, 240, 33)).convert('RGBA')
        cutL = [12, 9, 7, 6, 5, 4, 3, 2, 2, 1, 1, 0]         # 위쪽 모서리를 얼마나 깎는지 (행별) — 둥근 바위 윤곽
        cutB = [10, 7, 5, 4, 3, 2, 1, 1, 0]                  # 아래쪽 (밑에서부터 거꾸로)
    inside = [[False] * W for _ in range(H)]
    for y in range(H):
        c = cutL[y] if y < len(cutL) else (cutB[H - 1 - y] if H - 1 - y < len(cutB) else 0)
        for x in range(c, W - c):
            inside[y][x] = True
    out = Image.new('RGBA', (W + 2, H + 4)); po = out.load(); ps = src.load()
    edge = (66, 56, 49, 255)
    for y in range(H):
        for x in range(W):
            if inside[y][x]:
                po[x + 1, y + 1] = ps[x, y]
    for y in range(-1, H + 1):                              # 1px 테
        for x in range(-1, W + 1):
            if 0 <= y < H and 0 <= x < W and inside[y][x]:
                continue
            if any(0 <= y + dy < H and 0 <= x + dx < W and inside[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                po[x + 1, y + 1] = edge
    for x in range(W + 2):                                  # 물에 비친 그림자 2px
        for y in range(H + 1, 0, -1):
            if po[x, y][3]:
                for d in (1, 2):
                    if not po[x, y + d][3]:
                        po[x, y + d] = (32, 72, 168, 150)
                break
    return out


SP['searockL'], SP['searockR'] = _searock(True), _searock(False)
SP['searockSL'], SP['searockSR'] = _searock(True, True), _searock(False, True)

class Map:
    def __init__(self, id_, name, w, h, fill='.'):
        self.id, self.name, self.w, self.h = id_, name, w, h
        self.g = [[fill] * w for _ in range(h)]
        self.objs = []          # (sprite, px, py, over_rows_px)  py = 위쪽
        self.doors, self.pts, self.signs, self.warps = {}, {}, {}, {}
        self.windows = []       # 밤에 불이 켜지는 창 [x, y, w, h] (픽셀)
        self.under = {}         # 건물 · 소품 밑 바닥 (칸 → 글자)
        self.npcs = []          # 사람 자리 이름 (길을 막지 않는지 확인)

    def at(self, x, y):
        return self.g[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def fill(self, x0, y0, x1, y1, ch, only=None):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                if only is None or self.g[y][x] in only:
                    self.put(x, y, ch)

    def put(self, x, y, ch):
        old = self.g[y][x]
        if ch in 'XDoLSbT' and old in 'psa':
            self.under[(x, y)] = old
        elif ch not in 'XDoLSbT':
            self.under.pop((x, y), None)
        self.g[y][x] = ch

    def place(self, sprite, tx, by, door=None, name=None, wt=None, solid_rows=None, dx=0, dy=0):
        """sprite 를 칸 (tx … tx+wt-1) 가운데, 아랫변 = by 칸 아래쪽에 놓음. door = 문 칸 x (by 줄). 발 디딜 수 없는 칸 = X."""
        im = SP[sprite]
        wt = wt or -(-im.width // TS)
        px = tx * TS + (wt * TS - im.width) // 2 + dx
        if door is not None and sprite in city_draw.DOORX:      # 문 그림의 가운데를 문 칸 가운데에 맞춤
            px = door * TS + 8 - int(round(city_draw.DOORX[sprite]))
            if px < tx * TS - 8 or px + im.width > (tx + wt) * TS + 8:
                print('  !! sprite wider than its solid tiles', sprite, px, im.width, tx, wt)
        py = (by + 1) * TS - im.height + dy
        rows = solid_rows or max(1, (im.height - 5) // TS)
        top = by - rows + 1
        self.fill(tx, top, tx + wt - 1, by, 'X')
        self.objs.append((sprite, px, py, top * TS))
        if door is not None:
            self.put(door, by, 'D'); self.doors[f'{door},{by}'] = name or sprite
        if name:
            self.pts[name] = [door if door is not None else tx, by]
        return px, py

    def prop(self, sprite, x, y, ch='o', dx=0, dy=0, name=None):
        """한 칸짜리 소품 (아랫변 = 그 칸 아래쪽, 가운데)."""
        im = SP[sprite]
        self.put(x, y, ch)
        self.objs.append((sprite, x * TS + (TS - im.width) // 2 + dx, (y + 1) * TS - im.height + dy, y * TS))
        if name:
            self.pts[name] = [x, y]

    def deco(self, sprite, px, py):
        """막지 않는 그림 (물 위 배 등 — 칸은 따로 채움)."""
        self.objs.append((sprite, px, py, -1))

    def sign(self, x, y, name):
        self.prop('sign', x, y, 'S'); self.signs[f'{x},{y}'] = name

    def pt(self, name, x, y):
        assert self.g[y][x] not in SOLID, (self.id, name, x, y, self.g[y][x])
        self.pts[name] = [x, y]

    def npc(self, name, x, y):
        self.pt(name, x, y); self.npcs.append(name)

    # ── 그리기 ──
    def render(self, f):
        W, H = self.w * TS, self.h * TS
        im = Image.new('RGBA', (W, H))
        g = self.g

        def same(x, y, test, out=True):
            c = self.at(x, y)
            return out if c is None else test(c)

        def mask(x, y, test, out=True):
            return (1 if same(x, y - 1, test, out) else 0) | (2 if same(x + 1, y, test, out) else 0) | (4 if same(x, y + 1, test, out) else 0) | (8 if same(x - 1, y, test, out) else 0)

        def corners(x, y, mk, test, out=True):
            r = []
            if (mk & 9) == 9 and not same(x - 1, y - 1, test, out): r.append('nw')
            if (mk & 3) == 3 and not same(x + 1, y - 1, test, out): r.append('ne')
            if (mk & 12) == 12 and not same(x - 1, y + 1, test, out): r.append('sw')
            if (mk & 6) == 6 and not same(x + 1, y + 1, test, out): r.append('se')
            return r
        isW = lambda c: c in '~r'
        isS = lambda c: c in 's'
        isP = lambda c: c in 'pD'
        isF = lambda c: c == 'F'
        isA = lambda c: c == 'a'
        under = self.under
        for y in range(self.h):
            for x in range(self.w):
                c = g[y][x]; X, Y = x * TS, y * TS
                if c in 'XDoLSbT' and (x, y) in under:
                    c = under[(x, y)]
                if isW(c):
                    im.alpha_composite(city_draw.water_tile(f), (X, Y))
                    self._bank(im, x, y, isW)
                    continue
                if c == 'a':
                    im.alpha_composite(st('bsand1' if (x * 7 + y * 3) % 5 == 0 else 'bsand0'), (X, Y))
                    continue
                im.alpha_composite(TILES['grass%d' % ((x * 7 + y * 13 + (x * y) % 5) % 3)], (X, Y))
                if c == 's':
                    self._sand(im, x, y, under)
                elif c == 'p':
                    self._cobble(im, x, y, under)
                elif c == 'f':
                    im.alpha_composite(st(f"flower{'B' if (x + y) & 1 else 'A'}{(f + x) & 1}"), (X, Y))
                elif c == 'F':
                    mk = mask(x, y, isF, False)
                    if mk & 5:                               # 위 · 아래로 이어짐 = 세로 기둥
                        im.alpha_composite(TILES['fenceV'], (X, Y))
                    if (mk & 10) or not (mk & 5):            # 좌 · 우로 이어짐 (또는 홀로) = 가로 조각
                        im.alpha_composite(TILES['fenceH'], (X, Y))
        # 나무 (위 줄부터) · 덮개 층
        over = Image.new('RGBA', (W, H))
        # 숲: 원본의 침엽수 기둥 (pine) — 세로로 이어진 나무 칸마다 한 줄씩. 맨 아래 칸 위쪽은 사람 위로 그려짐
        for x in range(self.w):
            y = 0
            while y < self.h:
                if g[y][x] != 'T':
                    y += 1; continue
                y0 = y
                while y < self.h and g[y][x] == 'T':
                    y += 1
                k = y - y0
                tree = pine(k)
                tx, ty = x * TS, y * TS - tree.height + 4          # 밑동 그림자가 맨 아래 칸 안에 들어오게
                self._paste(im, tree, tx, ty)
                self._paste(over, tree.crop((0, 0, 16, tree.height - TS)), tx, ty)
        for (sprite, px, py, top) in sorted(self.objs, key=lambda o: o[2] + SP[o[0]].height):
            s = SP[sprite]
            if top == -2:                    # 덮개 층에만 (아래로 지나가는 문 지붕)
                self._paste(over, s, px, py); continue
            self._paste(im, s, px, py)
            if top >= 0 and py < top:        # 막힌 칸보다 위로 솟은 부분 → 덮개 층 (그 뒤를 걸으면 가려짐)
                self._paste(over, s.crop((0, 0, s.width, top - py)), px, py)
        return im, over

    def _sand(self, im, x, y, under):
        """광장 모래 칸: 크림 모래 + 풀과 맞닿는 변은 풀이 톱니처럼 살짝 넘어옴 (원본의 들쭉날쭉한 풀 가장자리)."""
        def S(xx, yy):
            c = self.at(xx, yy)
            if c is None:
                return True
            if c in 'XDoLSbT':
                c = under.get((xx, yy), 'x')
            return c in 'sap' or c == 'x'
        X, Y = x * TS, y * TS
        im.alpha_composite(city_draw.sand_tile(x, y), (X, Y))
        px = im.load(); G, GD = city_draw.GRASS, city_draw.GRASS_D
        teeth = lambda k: 2 if k % 4 in (1, 2) else 1
        if not S(x, y - 1):
            for i in range(16):
                for d in range(teeth(X + i)): px[X + i, Y + d] = G
                px[X + i, Y + teeth(X + i)] = GD
        if not S(x, y + 1):
            for i in range(16):
                for d in range(teeth(X + i + 2)): px[X + i, Y + 15 - d] = G
                px[X + i, Y + 15 - teeth(X + i + 2)] = GD
        if not S(x - 1, y):
            for j in range(16):
                for d in range(teeth(Y + j)): px[X + d, Y + j] = G
                px[X + teeth(Y + j), Y + j] = GD
        if not S(x + 1, y):
            for j in range(16):
                for d in range(teeth(Y + j + 2)): px[X + 15 - d, Y + j] = G
                px[X + 15 - teeth(Y + j + 2), Y + j] = GD

    def _bank(self, im, x, y, isW):
        """물 칸의 뭍 쪽 가장자리: 원본처럼 풀 끝 → 갈색 벼랑 (8px · 비스듬한 줄무늬) → 짙은 물 그림자 (3px)."""
        px = im.load(); X, Y = x * TS, y * TS
        land = lambda dx, dy: (self.at(x + dx, y + dy) is not None) and not isW(self.at(x + dx, y + dy))
        N, E, S_, W_ = land(0, -1), land(1, 0), land(0, 1), land(-1, 0)
        def dist(i, j):                       # 가장 가까운 뭍까지 (px) — 변 · 모서리
            d = 99
            if N: d = min(d, j)
            if S_: d = min(d, 15 - j)
            if W_: d = min(d, i)
            if E: d = min(d, 15 - i)
            for (dx, dy, ci, cj) in ((-1, -1, 0, 0), (1, -1, 15, 0), (-1, 1, 0, 15), (1, 1, 15, 15)):
                if land(dx, dy):
                    d = min(d, max(abs(i - ci), abs(j - cj)))
            return d
        if not (N or E or S_ or W_ or land(-1, -1) or land(1, -1) or land(-1, 1) or land(1, 1)):
            return
        LINE, HI, MID, LO = city_draw.CLIFF
        for j in range(16):
            for i in range(16):
                d = dist(i, j)
                if d == 0 or d == 8:
                    px[X + i, Y + j] = LINE
                elif d < 8:
                    k = (X + i + Y + j) % 6
                    px[X + i, Y + j] = HI if k < 2 else LO if k == 5 else MID
                elif d < 12:
                    px[X + i, Y + j] = city_draw.SEA_SH

    @staticmethod
    def _paste(dst, s, px, py):
        x0, y0 = max(0, -px), max(0, -py)
        x1, y1 = min(s.width, dst.width - px), min(s.height, dst.height - py)
        if x1 > x0 and y1 > y0:
            dst.alpha_composite(s.crop((x0, y0, x1, y1)), (px + x0, py + y0))

    def _cobble(self, im, x, y, under):
        def P(xx, yy):
            c = self.at(xx, yy)
            if c is None:
                return True
            if c in 'XDoLSbT':
                c = under.get((xx, yy), '.')
            return c == 'p'
        N, E, S_, W_ = P(x, y - 1), P(x + 1, y), P(x, y + 1), P(x - 1, y)
        quad = {
            'tl': (N, W_, P(x - 1, y - 1), 'pN', 'pW', 'pNW', 'pInNW', (0, 0)),
            'tr': (N, E, P(x + 1, y - 1), 'pN', 'pE', 'pNE', 'pInNE', (8, 0)),
            'bl': (S_, W_, P(x - 1, y + 1), 'pS', 'pW', 'pSW', 'pInSW', (0, 8)),
            'br': (S_, E, P(x + 1, y + 1), 'pS', 'pE', 'pSE', 'pInSE', (8, 8)),
        }
        for (v, hz, dg, tv, th, tc, ti, (ox, oy)) in quad.values():
            # v = 세로 이웃 (위/아래) 이 길 · hz = 가로 이웃이 길
            name = 'pC' if (v and hz and dg) else ti if (v and hz) else tc if (not v and not hz) else tv if (not v) else th
            im.alpha_composite(PT[name].crop((ox, oy, ox + 8, oy + 8)), (x * TS + ox, y * TS + oy))

    def rows(self):
        return [''.join(r) for r in self.g]

    def check(self):
        for k in self.warps:
            x, y = map(int, k.split(','))
            assert self.g[y][x] not in SOLID, (self.id, 'warp on solid', k)
        # 닿음: 첫 warp 에서 모든 문 앞 · 자리 · 다른 warp
        start = next(iter(self.warps))
        sx, sy = map(int, start.split(','))
        seen = {(sx, sy)}; q = [(sx, sy)]
        people = {tuple(self.pts[n]) for n in self.npcs}
        while q:
            x, y = q.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n in seen or self.at(*n) is None or self.at(*n) in SOLID or n in people:
                    continue
                seen.add(n); q.append(n)
        bad = []
        for k in self.warps:
            if tuple(map(int, k.split(','))) not in seen: bad.append(('warp', k))
        for k, v in self.doors.items():
            x, y = map(int, k.split(','))
            if (x, y + 1) not in seen: bad.append(('door', v, k))
        for k, v in self.signs.items():
            x, y = map(int, k.split(','))
            if not any((x + dx, y + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): bad.append(('sign', v, k))
        for n, (x, y) in self.pts.items():
            if self.g[y][x] in SOLID or n in self.npcs:
                if not any((x + dx, y + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): bad.append(('pt', n))
            elif (x, y) not in seen: bad.append(('pt', n))
        self.bad = bad
        return seen


# ───────────────────────── 1. 항구 마을 (도시 그림 B) ─────────────────────────
def harbor():
    m = Map('cityHarbor', '합스 시티 · 항구 마을', 40, 60)
    F = m.fill
    # 바다: 왼쪽 가장자리 · 오른쪽 항구
    F(0, 4, 0, 59, '~'); F(1, 9, 1, 19, '~')
    F(35, 0, 39, 13, '~'); F(32, 9, 39, 11, '~')
    F(23, 15, 39, 59, '~')
    # 숲 (위쪽 · 사파리존에서 내려오는 길 양옆)
    F(0, 0, 14, 4, 'T'); F(1, 5, 12, 5, 'T'); F(1, 6, 3, 8, 'T')
    F(22, 0, 34, 4, 'T'); F(24, 5, 34, 5, 'T'); F(33, 6, 34, 8, 'T')
    F(15, 0, 15, 3, 'T'); F(21, 0, 21, 3, 'T')
    # 큰길
    F(17, 0, 19, 59, 'p')
    F(8, 12, 30, 14, 'p')
    F(9, 15, 11, 27, 'p')
    F(4, 19, 19, 20, 'p')
    F(3, 26, 22, 27, 'p')
    # 체육관 1 (돔) · 울타리 · 덤불
    m.place('gym', 8, 11, door=10, name='gym1')
    for y in (9, 10, 11):
        m.prop('bush', 7, y, 'b'); m.prop('bush', 13, y, 'b')
    F(4, 7, 6, 7, 'F'); F(4, 8, 4, 13, 'F'); F(14, 7, 16, 7, 'F')
    m.sign(7, 12, 'gym1')
    # 롤콜 천막 (사파리존 쪽 입구) — 천막 밑은 돌길
    F(20, 3, 25, 6, '.')
    m.place('awning', 20, 6, wt=5, solid_rows=2, name='tent')
    # 체육관 2 (주황 지붕 큰 건물)
    m.place('hall', 24, 11, door=27, name='gym2', wt=8, dx=-5)
    m.sign(23, 11, 'gym2')
    F(31, 12, 34, 14, '.'); F(32, 12, 39, 14, '~', only='~')
    # 센터 · 집
    m.place('center', 20, 18, door=22, name='center1', wt=5, dx=-3)
    m.place('house', 3, 17, door=5, name='house1', wt=5, dx=8)
    m.sign(8, 17, 'ja')                     # 일본어 표지판
    F(1, 19, 2, 20, 'F', only='.')
    # 초록 지붕 집 · 마트
    m.place('greenhouse', 2, 25, door=4, name='house2', wt=6)
    m.place('mart', 12, 25, door=13, name='mart1', wt=5)
    m.sign(8, 25, 'zh')                     # 중국어
    m.sign(15, 21, 'town')
    # 급식실 섬 (청록 건물) — 다리 길 · 둘레 돌길
    F(25, 20, 37, 29, 'p'); F(23, 26, 24, 27, 'p')
    F(27, 22, 35, 27, '.')
    m.place('teal', 28, 26, door=31, name='cafeteria', wt=7)
    for y in (24, 25):
        m.prop('bush', 27, y, 'b'); m.prop('bush', 35, y, 'b')
    m.sign(26, 26, 'cafeteria')
    F(30, 27, 32, 28, 'p')
    # 창고 · 나룻배 · 부두
    F(20, 30, 22, 38, '.'); F(20, 39, 36, 46, 'p'); F(33, 32, 38, 33, 'p')
    F(23, 30, 32, 38, 'p')
    F(33, 34, 34, 38, 'p')                  # 부두 잔교 (창고 오른쪽) 가 아래 부두와 이어지게
    m.place('warehouse', 24, 38, door=27, name='warehouse', wt=9, dx=8)
    m.place('boat', 20, 35, wt=3, solid_rows=2)
    m.sign(23, 38, 'de')                    # 독일어
    F(22, 30, 22, 33, 'F')
    # 부두 집 두 채
    m.place('houseS', 20, 43, door=21, name='house3', wt=4, solid_rows=3, dx=1)
    m.place('houseW', 24, 43, door=None, name=None, wt=6, solid_rows=3, dx=1)
    # 돛단배 (물 위 · 그림만)
    for (bx, by) in ((36, 8), (26, 16), (30, 16), (36, 35)):       # 사방이 물인 자리만 (tools 로 확인)
        m.deco('sail', bx * TS + 2, by * TS + 1)
    # 바다 바위 (학교 원본의 바위 그대로). 큰 것 (2×2칸) 은 둘레 한 칸까지 물인 넓은 곳에만, 좁은 물길에는 작은 것을 물길 가운데에
    for i, (rx, ry) in enumerate(((37, 1), (36, 5), (35, 16), (37, 56))):
        for dx in (-1, 0, 1, 2):
            for dy in (-1, 0, 1, 2):
                assert m.at(rx + dx, ry + dy) in ('~', 'r', None), (rx, ry, dx, dy, m.at(rx + dx, ry + dy))
        for dx in (0, 1):
            for dy in (0, 1):
                m.put(rx + dx, ry + dy, 'r')
        m.objs.append(('searockL' if i % 2 else 'searockR', rx * TS - 1, ry * TS - 3, -1))
    # 작은 바위: (왼쪽 칸, 줄, 칸 안에서 오른쪽으로 민 px) — 둑 (물 쪽으로 8px) 에 닿지 않게 동쪽 물길은 오른쪽, 서쪽 물길은 왼쪽으로 붙임
    for i, (rx, ry, off) in enumerate(((38, 22, 12), (38, 28, 12), (38, 41, 12), (38, 52, 12), (0, 12, 2), (0, 17, 2), (33, 10, 7), (33, 18, 7))):
        assert m.at(rx, ry) in '~r' and m.at(rx + 1, ry) in '~r', (rx, ry)
        m.put(rx, ry, 'r'); m.put(rx + 1, ry, 'r')
        m.objs.append(('searockSL' if i % 2 else 'searockSR', rx * TS + off, ry * TS - 3, -1))
    # 등대 조각상 광장
    F(20, 47, 22, 49, 'p'); F(20, 50, 36, 54, 'p'); F(27, 48, 36, 49, 'p'); F(31, 55, 34, 56, 'p')
    F(30, 51, 33, 53, '.')
    m.place('statue', 31, 53, wt=2, solid_rows=2, name='statue')
    m.sign(29, 52, 'es')                    # 스페인어
    # 시장 (돌바닥 · 울타리 · 파란 천막 6 · 바구니 · 상자)
    F(2, 32, 14, 54, 'p')
    F(2, 31, 6, 31, 'F'); F(12, 31, 14, 31, 'F'); F(14, 32, 14, 49, 'F'); F(2, 32, 2, 54, 'F', only='p')
    F(7, 28, 11, 31, 'p'); F(14, 50, 16, 51, 'p')
    m.objs.append(('awning', 7 * TS + 8, 28 * TS + 4, 30 * TS)); m.put(7, 30, 'o'); m.put(11, 30, 'o')
    for i, (sx, sy) in enumerate(((3, 40), (9, 40), (3, 44), (9, 44), (3, 48), (9, 48))):
        m.objs.append(('stall', sx * TS + 8, sy * TS - 16, sy * TS)); F(sx, sy, sx + 4, sy + 1, 'X')
    for (x, y, s) in ((4, 34, 'crate'), (5, 34, 'bkG'), (6, 35, 'bkF'), (5, 36, 'bkO'), (10, 34, 'crate'), (11, 35, 'bkG'), (10, 36, 'bkF'), (12, 36, 'bkO'),
                      (5, 52, 'bkF'), (6, 52, 'bkO'), (7, 52, 'crate'), (10, 52, 'bkG'), (11, 52, 'bkF')):
        m.prop(s, x, y, 'o')
    m.sign(13, 51, 'market')
    for y in range(29, 53, 2):
        m.put(15, y, 'f'); m.put(16, y + 1 if y < 49 else y, 'f')
    F(23, 28, 24, 29, '.')
    # 아래 모래사장 · 남쪽 출구
    F(1, 55, 16, 59, 'a'); F(20, 55, 30, 59, 'a'); F(20, 57, 36, 59, 'a'); F(31, 57, 34, 59, 'a')
    F(0, 56, 2, 59, '~'); F(35, 55, 39, 59, '~', only='a')
    # 자리
    m.npc('rollcall', 21, 7)
    for i, (x, y) in enumerate(((32, 27), (33, 28), (34, 28), (35, 28), (36, 28))):
        m.npc(f'lunch{i}', x, y)
    m.npc('booth', 5, 46); m.npc('seller', 11, 42); m.npc('granny', 8, 37)
    m.npc('fisher', 30, 46); m.npc('sailor', 35, 40); m.npc('kid', 13, 16)
    m.npc('trainer1', 10, 23); m.npc('trainer2', 24, 52); m.npc('giver1', 12, 21)
    m.warps = {'17,0': 'north', '18,0': 'north', '19,0': 'north', '17,59': 'south', '18,59': 'south', '19,59': 'south'}
    return m


# ───────────────────────── 2. 시가지 (도시 그림 A 의 건물) ─────────────────────────
def downtown():
    m = Map('cityDown', '합스 시티 · 시가지', 40, 52)
    F = m.fill
    F(0, 0, 39, 1, 'T'); F(0, 2, 1, 51, 'T'); F(38, 2, 39, 51, 'T'); F(0, 50, 39, 51, 'T')
    F(17, 0, 19, 51, 'p')
    # 시청 (큰 건물) · 체육관 3
    F(2, 14, 37, 16, 'p')
    m.place('grand', 3, 13, door=8, name='cityhall', wt=11)
    m.put(9, 13, 'D'); m.doors['9,13'] = 'cityhall'            # 아치 문이 둘 (한 칸 간격)
    F(7, 14, 9, 14, 'p')
    m.place('gymA', 24, 13, door=27, name='gym3', wt=6, dx=10)
    m.sign(23, 13, 'gym3')
    F(31, 4, 36, 12, '.'); F(32, 5, 36, 6, 'f'); F(32, 9, 36, 10, 'f')
    for x in (15, 21):
        for y in (4, 8, 12):
            m.prop('lamp', x, y, 'L')
    m.sign(14, 13, 'fr')                    # 프랑스어
    # 분수 광장
    F(10, 17, 26, 27, 'p')
    m.place('fountain', 17, 23, wt=3, solid_rows=3, name='fountain')
    for (x, y) in ((11, 18), (25, 18), (11, 26), (25, 26)):
        m.prop('lamp', x, y, 'L')
    for (x, y) in ((13, 20), (23, 20), (13, 24), (23, 24)):
        m.prop('bush', x, y, 'b')
    # 왼쪽 큰 집 · 오른쪽 창문 건물 (밤에 창이 깜빡임)
    F(2, 28, 37, 30, 'p')
    m.place('tanbig', 3, 26, door=7, name='apart1', wt=9, solid_rows=5)
    F(6, 27, 8, 27, 'p')
    px, py = m.place('greytall', 30, 26, door=32, name='morse', wt=5, solid_rows=6, dx=4)
    F(31, 27, 33, 27, 'p')
    m.morse = {'x': px, 'y': py, 'wins': city_draw.MORSE_WINS}
    m.sign(29, 26, 'morse')
    # 아래 주택가
    F(2, 39, 37, 41, 'p')
    m.place('grey', 3, 38, door=5, name='house4', wt=5, solid_rows=4, dx=-1)
    m.place('tansmall', 9, 38, door=11, name='house5', wt=6, solid_rows=4, dx=-4)
    m.place('center', 22, 38, door=24, name='center2', wt=5, dx=-3)
    m.place('house', 28, 38, door=30, name='house6', wt=5, dx=8)
    m.place('houseS', 33, 38, door=34, name='house7', wt=4, solid_rows=3, dx=1)
    F(2, 31, 16, 33, '.'); F(20, 31, 37, 33, '.')
    # 공원 (아래 왼쪽) — 철 울타리 · 꽃
    F(3, 43, 15, 48, '.'); F(4, 44, 7, 45, 'f'); F(11, 46, 14, 47, 'f')
    for x in (3, 9, 15):
        m.put(x, 43, 'T') if x != 9 else None
    m.objs.append(('ifence', 21 * TS, 43 * TS - 4, 43 * TS)); F(21, 43, 34, 43, 'X')
    F(21, 44, 36, 48, '.'); F(23, 45, 26, 46, 'f'); F(30, 46, 33, 47, 'f')
    for (x, y) in ((16, 34), (20, 34), (16, 44), (20, 44)):
        m.prop('lamp', x, y, 'L')
    m.sign(20, 42, 'park')
    # 사람
    m.npc('lore', 15, 25); m.npc('oldman', 21, 19); m.npc('girl', 12, 22)
    m.npc('trainer3', 22, 29); m.npc('trainer4', 8, 40); m.npc('giver2', 27, 45)
    m.npc('clerk', 10, 15); m.npc('walker', 30, 16)
    m.warps = {'17,0': 'north', '18,0': 'north', '19,0': 'north', '17,51': 'south', '18,51': 'south', '19,51': 'south'}
    return m


# ───────────────────────── 3. 학교 앞 거리 (직접 찍은 도트: 체육관 · 집 · 센터 · 학교) ─────────────────────────
def school():
    m = Map('citySchool', '합스 시티 · 학교 앞 거리', 40, 58)
    F = m.fill
    F(0, 0, 39, 1, 'T'); F(0, 2, 1, 57, 'T'); F(38, 2, 39, 57, 'T'); F(0, 56, 39, 57, 'T')
    F(17, 0, 19, 36, 'p')
    gyms = [('gym4', 6, 9), ('gym5', 28, 9), ('gym6', 6, 21), ('gym7', 28, 21), ('gym8', 6, 33)]
    for (name, x, by) in gyms:
        F(3, by + 1, 36, by + 3, 'p')
        m.place('gym', x, by, door=x + 2, name=name)
        for y in (by - 2, by - 1, by):
            m.prop('bush', x - 1, y, 'b'); m.prop('bush', x + 5, y, 'b')
        m.sign(x - 2 if x < 20 else x + 6, by, name)
    m.place('center', 28, 33, door=30, name='center3', wt=5, dx=-3)
    # 집 (사이사이)
    m.place('house', 12, 9, door=14, name='house8', wt=5, dx=8)
    m.place('houseS', 22, 9, door=23, name='house9', wt=4, solid_rows=3, dx=1)
    m.place('houseW', 21, 21, door=None, wt=6, solid_rows=3, dx=1)
    m.place('house', 11, 21, door=13, name='house10', wt=5, dx=8)
    m.place('houseS', 22, 33, door=23, name='house11', wt=4, solid_rows=3, dx=1)
    for (x, y) in ((16, 5), (20, 5), (16, 17), (20, 17), (16, 29), (20, 29)):
        m.prop('lamp', x, y, 'L')
    F(3, 14, 15, 15, 'f', only='.'); F(21, 26, 36, 27, 'f', only='.')
    # 학교 (원본 그림 15×10 칸) — 길은 왼쪽으로 돌아 남쪽 정문으로
    SX, SY = 12, 42
    F(3, 37, 5, 54, 'p'); F(3, 52, 36, 54, 'p'); F(34, 37, 36, 54, 'p')
    F(6, 38, 33, 40, 'T')
    F(SX, SY, SX + 14, SY + 9, 'X')
    # 학교는 바위 벼랑에 기대어 서 있음 (원본 귀퉁이의 바위를 양옆으로 이어 줌) — 벼랑 위는 숲
    SP['cliff'] = _cliff((34 - 6) * TS)
    m.objs.append(('cliff', 6 * TS, SY * TS - 16, -1))
    full = Image.new('RGBA', (240, 172)); full.alpha_composite(SP['school'], (0, 12)); full.alpha_composite(SP['schoolcap'], (30, 0))
    SP['schoolfull'] = full                                     # 학교 + 처마 (벼랑보다 나중에 그려지도록 한 장으로)
    m.objs.append(('schoolfull', SX * TS, SY * TS - 12, SY * TS))
    m.objs.append(('schoolgate', SX * TS + 72, SY * TS + 146, -2))
    F(SX, SY - 1, SX + 14, SY - 1, 'X')
    for y in range(SY + 4, SY + 10):                  # 그림 안에서 걸을 수 있는 칸: 현관 · 잔디 · 벽돌길
        for x in range(SX + 5, SX + 10):
            if (y == SY + 4 and x not in (SX + 6, SX + 7, SX + 8)) or (y == SY + 9 and x not in (SX + 6, SX + 7, SX + 8)):
                continue
            m.g[y][x] = '.'
    m.put(SX + 7, SY + 3, 'D'); m.doors[f'{SX + 7},{SY + 3}'] = 'school'; m.pts['school'] = [SX + 7, SY + 3]
    m.school = [SX, SY]
    F(SX + 6, SY + 10, SX + 8, SY + 11, 'p')
    F(6, 45, 11, 51, 'T'); F(27, 45, 33, 51, 'T')
    F(6, SY - 1, 11, SY + 2, 'X'); F(27, SY - 1, 33, SY + 2, 'X')          # 벼랑
    F(8, 50, 11, 51, '.'); F(27, 50, 30, 51, '.')
    m.sign(SX + 10, SY + 10, 'school'); m.sign(SX + 4, SY + 10, 'letter')
    m.npc('grad', 23, 53); m.npc('freshman', 16, 53); m.npc('guard', SX + 9, SY + 8)
    m.npc('trainer5', 12, 11); m.npc('trainer6', 25, 23); m.npc('trainer7', 13, 35); m.npc('giver3', 24, 11)
    m.npc('jogger', 4, 45); m.npc('artist', 35, 47)
    m.warps = {'17,0': 'north', '18,0': 'north', '19,0': 'north'}
    return m


def write_map(m, preview):
    out = os.path.join(ROOT, 'web', 'img', 'city')
    os.makedirs(out, exist_ok=True)
    seen = m.check()
    b0, ov = m.render(0)
    b1, _ = m.render(1)
    b0.convert('RGB').save(os.path.join(out, f'{m.id}-0.png'), optimize=True)
    b1.convert('RGB').save(os.path.join(out, f'{m.id}-1.png'), optimize=True)
    ov.save(os.path.join(out, f'{m.id}-over.png'), optimize=True)
    if preview:
        p = b0.copy(); p.alpha_composite(ov)
        p = p.resize((p.width * 2, p.height * 2), Image.NEAREST).convert('RGB')
        d = ImageDraw.Draw(p, 'RGBA')
        for y in range(m.h):
            for x in range(m.w):
                c = m.g[y][x]
                if c in SOLID:
                    d.rectangle([x * 32, y * 32, x * 32 + 31, y * 32 + 31], outline=(255, 0, 0, 110), fill=(255, 0, 0, 40) if c in 'XoD' else None)
                elif (x, y) not in seen:
                    d.rectangle([x * 32 + 8, y * 32 + 8, x * 32 + 23, y * 32 + 23], fill=(0, 0, 255, 90))
                if c == 'D':
                    d.rectangle([x * 32 + 4, y * 32 + 4, x * 32 + 27, y * 32 + 27], outline=(255, 255, 0, 255), width=2)
        for n, (x, y) in m.pts.items():
            d.ellipse([x * 32 + 10, y * 32 + 10, x * 32 + 21, y * 32 + 21], fill=(255, 0, 255, 220))
        for x in range(0, m.w, 5):
            for y in range(0, m.h, 5):
                d.text((x * 32 + 2, y * 32 + 2), f'{x},{y}', fill=(255, 255, 0, 255))
        pd = os.path.join(ROOT, '.work', 'r70')
        for i, y0 in enumerate(range(0, m.h, 20)):
            p.crop((0, y0 * 32, p.width, min(m.h, y0 + 21) * 32)).save(os.path.join(pd, f'prev-{m.id}-{i}.png'))
    return {'name': m.name, 'kind': 'city', 'zone': None, 'art': m.id, 'rows': m.rows(), 'warps': m.warps, 'doors': m.doors, 'signs': m.signs, 'pts': m.pts, 'morse': getattr(m, 'morse', None)}


def main():
    preview = '--preview' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    maps = {}
    for fn in (harbor, downtown, school):
        m = fn()
        if only and m.id not in only:
            continue
        maps[m.id] = write_map(m, preview)
        print(m.id, m.w, 'x', m.h, 'doors', len(m.doors), 'pts', len(m.pts), 'BAD' if m.bad else 'ok', m.bad)
        assert preview or not m.bad
    out = os.path.join(ROOT, 'web', 'img', 'city')
    if not only:
        maps.update(build_gyms.build(out))
        sheet = Image.new('RGBA', (19 * 16, 24))          # 사람 19명 (직접 찍은 도트) — 16×24 칸, 발을 아래에 맞춤
        for i in range(19):
            n = SP[f'npc{i}']
            sheet.alpha_composite(n, (i * 16 + (16 - n.width) // 2, 24 - n.height))
        sheet.save(os.path.join(out, 'npcs.png'), optimize=True)
    with open(os.path.join(ROOT, 'web', 'js', 'safari-city.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// tools/build_city.py 가 만듦 — 손으로 고치지 말 것. 합스 시티 지도 (칸 · 문 · 표지판 · 자리 이름). 대사 · 사람 = safari-city-data.js\n')
        f.write('export const CITY = ' + json.dumps(maps, ensure_ascii=False, indent=1) + ';\n')


if __name__ == '__main__':
    main()
