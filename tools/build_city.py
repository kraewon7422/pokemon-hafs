# build_city v2 (2026-12-20) — v2: 항구 마을을 원본 (cityB) 칸 배치대로 다시 짬 (얇은 흙 둑 · 흰 부두 돌 · 회색 바위 · 계단 · 시장) · 체육관 8곳 = 돔 / v1: .work/old/build_city_v71.py
# build_city v1 (2026-12-20) — 합스 시티 (사파리존 남쪽 출구 너머 도시) 지도 그림 + 칸 자료 만들기
#   python tools/build_city.py           → web/img/city/<지도>-0.png · -1.png (물 · 꽃 2장) · -over.png (사람 위에 덮는 윗부분)
#                                          web/img/city/npcs.png (사람 19명) · web/js/safari-city.js (칸 · 문 · 자리 이름)
#   python tools/build_city.py --preview → .work/r70/prev-<지도>.png (칸 눈금 + 막힌 칸 표시) 도 같이
# 땅 (풀 · 나무 · 물 · 모랫길 · 울타리 · 꽃) = 사파리존 타일 (web/img/safari-tiles.png) · 돌길 · 건물 · 사람 = tools/city_assets.py (직접 찍은 도트 + 도시 그림에서 정리한 조각)
# 칸 글자 (v2 추가): P 부두 돌길 (흰 돌 테 없음)  Q 풀 + 물 쪽 흰 돌 테  h 돌계단  a 모래사장  (p 돌길은 물 · 모래와 닿는 변에 흰 돌 테가 생김)
# 칸 글자: . 풀  p 돌길  s 모랫길 (광장)  a 바닷가 모래  ~ 물  T 나무  F 울타리  f 꽃  b 덤불  S 표지판  L 가로등  X 건물 (막힘)  D 문  o 소품 (막힘)  r 물속 바위
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_assets
import city_draw
import city_draw3
import build_gyms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS = 16
TI = json.loads(re.search(r'\{.*\}', open(os.path.join(ROOT, 'web', 'img', 'safari-tiles.js'), encoding='utf-8').read(), re.S).group(0))
SHEET = Image.open(os.path.join(ROOT, 'web', 'img', 'safari-tiles.png')).convert('RGBA')
TILES, SP = city_assets.gather()
city_draw3.redraw(SP)
city_draw.DOORX.update(city_draw3.DOORX)
city_draw.DOORX.update({'center': 24, 'house': 25, 'houseS': 24})   # 2026-12-23: 문 그림 가운데 (센터는 11px · 집은 1px 어긋나 엉뚱한 곳에서 들어갔음) — 이 셋은 place() 의 dx 가 무시됨 (DOORX 가 자리를 정함)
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


def _schoolgate():
    """학교 정문: 원본은 그림 맨 아래에서 지붕 윗부분 (8줄) 만 보이고 잘려 있음 → 같은 색으로 처마 · 들보 · 기둥 2개를 이어 그림.
    (지붕 · 들보 = 덮개 층, 기둥 = 바닥 층)  좌표는 학교 그림 기준 x 70.., y 152.."""
    src = SP['school_raw']
    L, M, N, O, PD = (66, 73, 107, 255), (239, 154, 90, 255), (247, 195, 123, 255), (165, 89, 49, 255), (206, 113, 41, 255)
    keep = {L[:3], M[:3], N[:3], O[:3], PD[:3]}
    roof = Image.new('RGBA', (100, 14)); posts = Image.new('RGBA', (100, 56))
    rp, pp = roof.load(), posts.load()
    for y in range(152, 160):
        for x in range(70, 170):
            c = src.getpixel((x, y))
            if c[:3] in keep:
                rp[x - 70, y - 152] = c[:3] + (255,)
    def row(y, runs):
        for (a, b, c) in runs:
            for x in range(a, b + 1):
                rp[x - 70, y - 152] = c
    row(160, [(71, 71, L), (72, 78, N), (79, 83, M), (84, 84, O), (85, 155, PD), (156, 156, N), (157, 160, M), (161, 167, PD), (168, 168, L)])
    row(161, [(70, 169, L)])                                        # 처마 끝
    row(162, [(76, 76, L), (77, 162, O), (163, 163, L)])            # 들보
    row(163, [(76, 76, L), (77, 162, (132, 68, 40, 255)), (163, 163, L)])
    row(164, [(76, 163, L)])
    ST, SH, SD = (222, 219, 198, 255), (176, 172, 160, 255), (120, 118, 122, 255)
    for x0 in (84, 148):                                            # 기둥 8px (왼쪽 밝게 · 오른쪽 어둡게) + 돌 받침
        for y in range(165, 208):                               # 정문답게 긴 기둥 (2칸 더) — 발은 SY+12 줄
            for x in range(x0, x0 + 8):
                i = x - x0
                if y >= 204:
                    c = L if (i in (0, 7) or y == 207) else ST if y == 204 else SH if i < 5 else SD
                elif y in (168, 169):                               # 들보 아래 띠 장식
                    c = L if i in (0, 7) else O
                else:
                    c = L if i in (0, 7) else N if i <= 2 else M if i <= 4 else PD
                pp[x - 70, y - 152] = c
        for x in range(x0 - 1, x0 + 9):                             # 받침은 1px 넓게
            for y in (205, 206, 207):
                i = x - x0
                pp[x - 70, y - 152] = L if (i in (-1, 8) or y == 207) else SH if i < 5 else SD
    return roof, posts


SP['schoolgate'], SP['schoolgateP'] = _schoolgate()


def _schoolbrick(rows=3):
    """정문 아래 벽돌길: 학교 그림의 벽돌길 (x 96~143 · 무늬가 세로 8px 로 되풀이) 을 그대로 아래로 이어 깖."""
    src = SP['school_raw']
    im = Image.new('RGBA', (48, rows * TS)); px = im.load()
    for y in range(rows * TS):
        for x in range(48):
            px[x, y] = src.getpixel((96 + x, 144 + (y % 8)))[:3] + (255,)
    return im


SP['schoolbrick'] = _schoolbrick()
SP['fountain@1'] = city_draw.fountain(1)        # 분수 물은 바다 물결과 같은 박자로 2장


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

def beach_tile(x, y):
    """모래사장 16×16 (원본 색): 밝은 노랑 바탕 + 드문 알갱이."""
    im = Image.new('RGBA', (16, 16), (250, 227, 131, 255)); px = im.load()
    h = (x * 73856093) ^ (y * 19349663)
    for k in range(7):
        h = (h * 1103515245 + 12345) & 0x7fffffff
        i, j = h % 16, (h >> 8) % 16
        px[i, j] = (240, 214, 118, 255) if k % 3 else (252, 238, 150, 255)
    return im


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
        if ch in 'XDoLSbT' and old in 'psaPQh':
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
        STAIRS = city_draw3.stairs_tile()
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
                    self._bank(im, x, y)
                    continue
                if c == 'a':
                    im.alpha_composite(beach_tile(x, y), (X, Y))
                    self._beach_edge(im, x, y)
                    continue
                im.alpha_composite(TILES['grass%d' % ((x * 7 + y * 13 + (x * y) % 5) % 3)], (X, Y))
                if c == 's':
                    self._sand(im, x, y, under)
                elif c in 'pPh':
                    self._cobble(im, x, y, under)
                    if c == 'h':
                        im.alpha_composite(STAIRS, (X, Y))
                elif c == 'f':
                    im.alpha_composite(st(f"flower{'B' if (x + y) & 1 else 'A'}{(f + x) & 1}"), (X, Y))
                elif c == 'F':
                    mk = mask(x, y, isF, False)
                    if mk & 5:                               # 위 · 아래로 이어짐 = 세로 기둥
                        im.alpha_composite(TILES['fenceV'], (X, Y))
                    if (mk & 10) or not (mk & 5):            # 좌 · 우로 이어짐 (또는 홀로) = 가로 조각
                        im.alpha_composite(TILES['fenceH'], (X, Y))
        for y in range(self.h):                              # 부두의 흰 돌 테 (돌길 · Q 칸이 물 · 모래와 닿는 변)
            for x in range(self.w):
                if self.base(x, y) in ('p', 'Q'):
                    self._quay(im, x, y)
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
            s = SP.get(f'{sprite}@{f}', SP[sprite])           # 물결처럼 2장짜리 그림 (분수) 은 장마다 다른 그림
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

    def base(self, x, y):
        """그 칸의 바닥 글자 (소품 · 가로등 · 표지판 밑은 원래 바닥). 지도 밖 = None."""
        c = self.at(x, y)
        if c is not None and c in 'oLSb' and (x, y) in self.under:
            return self.under[(x, y)]
        return c

    def _edge_dist(self, x, y, test):
        """칸 (x, y) 의 각 픽셀에서 test(이웃 바닥) 가 참인 이웃 칸까지의 거리 (px) 표 16×16 (없으면 99)."""
        nb = {(dx, dy): (self.base(x + dx, y + dy) is not None and test(self.base(x + dx, y + dy))) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if not any(nb.values()):
            return None
        out = [[99] * 16 for _ in range(16)]
        for j in range(16):
            for i in range(16):
                d = 99
                if nb[(0, -1)]: d = min(d, j)
                if nb[(0, 1)]: d = min(d, 15 - j)
                if nb[(-1, 0)]: d = min(d, i)
                if nb[(1, 0)]: d = min(d, 15 - i)
                for (dx, dy, ci, cj) in ((-1, -1, 0, 0), (1, -1, 15, 0), (-1, 1, 0, 15), (1, 1, 15, 15)):
                    if nb[(dx, dy)]:
                        d = min(d, max(abs(i - ci), abs(j - cj)))
                out[j][i] = d
        return out

    def _bank(self, im, x, y):
        """물 칸의 뭍 쪽 가장자리: 원본처럼 얇은 갈색 흙 둑 (3px · 비스듬한 줄) → 짙은 선 → 짙은 파랑 물 그림자 (4px).
        모래사장 쪽은 흙 둑 없이 모래 끝선 + 밝은 물결 한 줄."""
        px = im.load(); X, Y = x * TS, y * TS
        dl = self._edge_dist(x, y, lambda c: c not in '~ra')
        ds = self._edge_dist(x, y, lambda c: c == 'a')
        LINE, HI, MID, LO = city_draw.CLIFF
        for j in range(16):
            for i in range(16):
                d = dl[j][i] if dl else 99
                if d <= 2:
                    k = (X + i + Y + j) % 6
                    px[X + i, Y + j] = HI if k < 2 else LO if k == 5 else MID
                elif d == 3:
                    px[X + i, Y + j] = (65, 44, 60, 255)
                elif d <= 7:
                    px[X + i, Y + j] = city_draw.SEA_SH
                elif ds:
                    e = ds[j][i]
                    if e == 0:
                        px[X + i, Y + j] = (236, 208, 112, 255)
                    elif e == 1:
                        px[X + i, Y + j] = city_draw.SEA_HI

    def _beach_edge(self, im, x, y):
        """모래 칸이 부두 (흰 돌 테가 있는 칸) 와 닿는 변: 흙 띠 없이, 돌 바로 밑에 모래색 그늘 한 줄만."""
        d = self._edge_dist(x, y, lambda c: c in 'pQ')
        if not d:
            return
        px = im.load(); X, Y = x * TS, y * TS
        for j in range(16):
            for i in range(16):
                if d[j][i] == 1:
                    px[X + i, Y + j] = (226, 200, 112, 255)

    def _quay(self, im, x, y):
        """흰 부두 돌 (16×8 한 덩이씩): 이 칸이 물 · 모래와 닿는 변을 따라. 모서리는 8×8 한 덩이."""
        W = lambda dx, dy: self.base(x + dx, y + dy) is not None and self.base(x + dx, y + dy) in '~ra'
        N, E, S_, W_ = W(0, -1), W(1, 0), W(0, 1), W(-1, 0)
        X, Y = x * TS, y * TS
        d = ImageDraw.Draw(im)

        def blk(x0, y0, x1, y1):
            d.rectangle([x0, y0, x1, y1], fill=(52, 64, 87, 255))
            d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=(250, 250, 250, 255))
            d.rectangle([x0 + 1, y1 - 2, x1 - 1, y1 - 1], fill=(165, 169, 180, 255))
            d.rectangle([x0 + 1, y1 - 3, x1 - 1, y1 - 3], fill=(214, 222, 232, 255))
        if N: blk(X, Y, X + 15, Y + 7)
        if S_: blk(X, Y + 8, X + 15, Y + 15)
        y0, y1 = (Y + 8 if N else Y), (Y + 7 if S_ else Y + 15)
        if y1 > y0:
            if W_: blk(X, y0, X + 7, y1)
            if E: blk(X + 8, y0, X + 15, y1)
        for (dx, dy, cx, cy) in ((-1, -1, 0, 0), (1, -1, 8, 0), (-1, 1, 0, 8), (1, 1, 8, 8)):      # 안쪽 모서리 (대각선만 물)
            if W(dx, dy) and not W(dx, 0) and not W(0, dy) and self.base(x + dx, y) in ('p', 'Q') and self.base(x, y + dy) in ('p', 'Q'):
                blk(X + cx, Y + cy, X + cx + 7, Y + cy + 7)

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
            return c in 'pPh'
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
        # 게임 엔진은 'Q' (웜홀) · 'P' (퍼즐 벽) 글자를 다른 뜻으로 쓰므로, 내보낼 때는 엔진이 안 쓰는 글자로 바꿈 (둘 다 걸을 수 있는 칸)
        return [''.join(r).replace('Q', 'j').replace('P', 'k') for r in self.g]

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


# ───────────────────────── 1. 항구 마을 (도시 그림 B 의 칸 배치 그대로) ─────────────────────────
# 시장 물건: (칸 x, 원본에서 잰 윗변 y (칸 단위), 종류) — 원본의 놓인 자리 그대로
GOODS = [
    (4, 32.4, 'crate'), (4, 33.4, 'crate'), (5, 33.4, 'veg'), (6, 33.4, 'pot'),
    (3, 34.3, 'veg'), (4, 34.3, 'pot'), (5, 34.3, 'bkG'), (6, 34.3, 'pot'),
    (3, 35.3, 'bkO'), (4, 35.3, 'pot'), (5, 35.3, 'bkG'), (6, 35.3, 'bkF'), (7, 35.3, 'wflower'),
    (3, 36.4, 'bkG'), (4, 36.4, 'bkG'), (5, 36.4, 'bkO'), (6, 36.4, 'wflower'),
    (4, 37.4, 'bkF'), (5, 37.4, 'bkF'), (4, 38.4, 'pot'), (5, 38.4, 'bkF'),
    (13, 32.4, 'veg'), (12, 33.4, 'veg'), (11, 34.4, 'crate'), (12, 34.4, 'veg'), (10, 35.3, 'board'), (11, 35.3, 'bkF'), (12, 35.3, 'bkG'),
    (12, 36.4, 'bkG'), (10, 37.4, 'bkO'), (11, 37.4, 'bkF'), (12, 37.4, 'bkO'), (9, 38.4, 'bkO'), (10, 38.4, 'crate'), (12, 38.4, 'wflower'),
    (7, 39.9, 'bkO'), (8, 40.2, 'bkF'), (7, 41.3, 'veg'), (7, 42.4, 'bkG'),
    (3, 42.3, 'bkG'), (4, 42.3, 'bkG'), (3, 43.4, 'bkG'), (11, 42.3, 'pot'), (12, 42.3, 'pot'), (12, 43.4, 'bkO'), (13, 43.4, 'crate'),
    (7, 44.4, 'bkO'), (7, 45.4, 'crate'), (8, 45.4, 'bkO'), (7, 46.4, 'bkF'), (8, 46.4, 'pot'),
    (3, 46.4, 'wflower'), (2, 47.4, 'crate'), (13, 47.4, 'veg'),
    (3, 50.4, 'wflower'), (4, 50.4, 'wflower'), (3, 51.4, 'bkG'), (3, 52.3, 'bkO'), (4, 52.3, 'bkG'),
    (8, 49.0, 'bkO'), (8, 50.0, 'bkO'),      # 길 한가운데 두 바구니: 칸에 딱 맞춰 한 칸씩만 막게 (원본 49.4 · 50.5 는 칸 사이에 걸쳐 보였다) (12, 50.4, 'bkG'),
    (6, 53.3, 'crate'), (7, 53.3, 'bkO'), (8, 53.3, 'wflower'), (9, 53.3, 'bkO'), (10, 53.3, 'bkF'), (11, 53.3, 'bkF'), (12, 53.3, 'bkF'),
    (6, 52.3, 'bkO'), (7, 52.3, 'crate'), (10, 52.3, 'veg'), (11, 52.3, 'crate'), (12, 52.3, 'veg'),      # 원본은 54~55줄이지만 우리 마당은 53줄까지 → 부두 돌 · 모래로 삐져나오지 않게 한 줄 위로
]
# 바다 바위 · 요트: 원본에서 잰 가운데 (칸 단위)
ROCKS = [(38.8, 4.3), (37.2, 6.0), (39.0, 14.6), (35.9, 17.2), (33.9, 18.3), (35.0, 19.9), (2.0, 58.1), (4.2, 58.0), (0.9, 59.4), (38.3, 57.9), (39.0, 59.3)]
YACHTS = [(34.6, 36.4), (37.5, 37.3), (35.5, 44.8), (36.6, 47.6)]


def harbor():
    m = Map('cityHarbor', '합스 시티 · 항구 마을', 40, 60)
    F = m.fill
    # 숲 (위쪽 · 사파리존에서 내려오는 풀밭 길 양옆)
    F(0, 0, 14, 6, 'T'); F(15, 0, 15, 1, 'T'); F(1, 7, 1, 9, 'T'); F(2, 7, 2, 11, 'T')
    F(21, 0, 34, 1, 'T'); F(22, 2, 34, 6, 'T'); F(32, 7, 34, 8, 'T')          # 통로 (16~20칸) 양옆 나무는 울타리 칸 (15 · 21) 에만 — 좌우 같게
    # 모래사장 (아래)
    F(2, 55, 7, 55, 'a'); F(3, 56, 36, 59, 'a'); F(21, 54, 27, 55, 'a'); F(38, 54, 38, 56, 'a'); m.put(37, 56, 'a')
    # 바다
    F(0, 4, 0, 59, '~'); F(1, 10, 1, 19, '~'); F(2, 12, 2, 16, '~')
    F(35, 0, 39, 8, '~'); F(32, 9, 39, 11, '~'); F(38, 12, 39, 15, '~'); F(32, 16, 39, 16, '~'); F(24, 17, 39, 17, '~'); F(23, 18, 39, 21, '~')
    F(23, 22, 24, 24, '~'); F(37, 22, 39, 29, '~'); F(23, 29, 24, 29, '~'); F(23, 30, 39, 30, '~'); m.put(23, 31, '~'); F(32, 31, 39, 31, '~')
    F(39, 32, 39, 33, '~'); F(32, 34, 39, 38, '~'); F(39, 39, 39, 41, '~'); F(33, 42, 39, 46, '~'); F(21, 47, 39, 48, '~'); F(21, 49, 27, 49, '~')
    F(38, 49, 39, 53, '~'); F(39, 54, 39, 56, '~'); F(37, 57, 39, 59, '~')
    F(0, 55, 1, 55, '~'); F(0, 56, 2, 56, '~'); F(0, 57, 5, 57, '~'); F(0, 58, 7, 59, '~')
    # 돌길
    F(17, 9, 19, 11, 'p'); F(8, 12, 29, 14, 'p'); F(9, 15, 11, 18, 'p'); F(5, 19, 19, 20, 'p'); F(9, 21, 11, 31, 'p'); F(17, 21, 19, 56, 'p'); F(3, 26, 19, 27, 'p')
    F(20, 25, 24, 28, 'p')                                                   # 급식실 섬으로 가는 다리
    F(25, 22, 36, 29, 'p'); F(26, 23, 35, 27, '.'); F(27, 28, 34, 28, '.')   # 급식실 섬 (둘레 돌길 · 가운데 풀)
    F(2, 32, 13, 54, 'p'); F(8, 55, 9, 55, 'p'); F(14, 51, 16, 52, 'p')      # 시장 마당 · 큰길로 나가는 길
    F(32, 32, 38, 33, 'P')                                                   # 창고 옆 잔교
    F(20, 39, 38, 41, 'p'); F(20, 42, 32, 46, 'p'); m.put(32, 38, 'p')       # 부두 광장
    F(20, 47, 20, 49, 'Q')
    F(32, 15, 36, 15, 'Q')                                                   # 동쪽 풀밭 끝의 흰 돌 턱
    F(20, 50, 37, 53, 'p'); F(28, 49, 37, 49, 'p'); F(28, 54, 37, 55, 'p'); F(32, 56, 33, 56, 'p'); F(32, 57, 33, 57, 'h')      # 등대 광장 · 해변 계단
    F(31, 51, 34, 53, '.')
    F(17, 57, 19, 57, 'h'); F(20, 54, 20, 57, 'Q'); F(10, 55, 16, 55, 'Q'); F(15, 56, 16, 56, 'Q'); m.put(16, 57, 'Q')
    # 울타리 (원본 자리)
    F(4, 7, 7, 7, 'F'); F(3, 7, 3, 20, 'F'); F(1, 20, 2, 20, 'F'); F(1, 21, 1, 53, 'F')
    F(13, 7, 15, 7, 'F'); F(15, 2, 15, 6, 'F'); F(21, 2, 21, 7, 'F'); F(22, 7, 24, 7, 'F')
    F(22, 17, 22, 24, 'F'); F(22, 29, 22, 33, 'F'); m.put(23, 33, 'F')
    F(2, 31, 7, 31, 'F'); F(13, 31, 14, 31, 'F'); F(14, 32, 14, 49, 'F')
    # 체육관 1 (돔) · 덤불
    m.place('gym', 8, 11, door=10, name='gym1')
    for y in (9, 10, 11):
        m.prop('bush', 7, y, 'b'); m.prop('bush', 13, y, 'b')
    m.sign(7, 12, 'gym1')
    # 롤콜 천막: 사파리존에서 내려오는 길 (17~19칸) 바로 위 — 지붕은 덮개 층이라 밑으로 지나가면 가려짐. 다리 칸만 막힘
    m.objs.append(('awning', 264, 101, -2)); m.put(16, 8, 'o'); m.put(20, 8, 'o'); m.pts['tent'] = [18, 8]
    # 주황 지붕 큰 건물 (회관)
    m.place('hall', 25, 11, door=28, name='hall1', wt=7)
    m.sign(24, 11, 'hall')
    # 포켓몬 센터 = 파란 지붕 가게 바로 위 빈 풀밭 · 집
    m.place('center', 12, 18, door=14, name='center1', wt=5, dx=-3)
    m.place('house', 4, 18, door=5, name='house1', wt=4, dx=1)
    m.sign(8, 18, 'ja')                     # 일본어 표지판
    # 초록 지붕 집 · 파란 지붕 가게
    m.place('greenhouse', 2, 25, door=4, name='house2', wt=5)
    m.place('mart', 12, 25, door=13, name='mart1', wt=4)
    m.sign(8, 25, 'zh')                     # 중국어
    m.sign(16, 21, 'town')
    # 급식실 (청록 건물) — 문 두 칸 (30 · 31)
    m.place('teal', 28, 26, door=30, name='cafeteria', wt=6)
    s_, px_, py_, top_ = m.objs[-1]; m.objs[-1] = (s_, px_ + 8, py_, top_)
    m.put(31, 26, 'D'); m.doors['31,26'] = 'cafeteria'
    for y in (24, 25):
        m.prop('bush', 27, y, 'b'); m.prop('bush', 34, y, 'b')
    m.sign(26, 25, 'cafeteria')
    # 창고 · 나룻배
    m.place('warehouse', 24, 38, door=26, name='warehouse', wt=8, solid_rows=8)
    m.place('boat', 21, 35, wt=3, solid_rows=2)
    m.sign(23, 38, 'de')                    # 독일어
    # 부두 집 (한 채짜리 + 옆으로 이어진 긴 채 — 문은 왼쪽 채에)
    m.place('houseS', 20, 43, door=21, name='house3', wt=4, solid_rows=3, dx=1)
    m.place('houseW', 24, 43, door=None, name=None, wt=6, solid_rows=3, dx=0)   # 옆 house3 (houseS) 과 붙어 있게 (문 맞추기로 1px 왼쪽)
    # 부두 말뚝
    for (x, y) in ((33, 33), (37, 33), (36, 39), (38, 40), (31, 46)):
        m.prop('bollard', x, y, 'o', dy=-3)
    # 요트 (물 위 · 그림만) · 바다 바위 (회색 바위 + 흰 물결 띠 + 짙은 파랑 띠)
    for (cx, cy) in YACHTS:
        m.deco('sail', round(cx * TS) - 22, round(cy * TS) - 22)
    for i, (cx, cy) in enumerate(ROCKS):
        tx, ty = min(39, int(cx)), min(59, int(cy))
        assert m.at(tx, ty) in '~r', ('rock on land', cx, cy, m.at(tx, ty))
        m.put(tx, ty, 'r')
        m.objs.append(('searockF' if i % 3 == 1 else 'searock', round(cx * TS) - 12, round(cy * TS) - 10, -1))
    # 등대
    m.place('statue', 32, 53, wt=2, solid_rows=2, name='statue', dx=7)
    for x in (32, 33):
        m.put(x, 53, 'D'); m.doors[f'{x},53'] = 'lighthouse'
    m.sign(30, 53, 'es')                    # 스페인어
    # 시장: 주황 천막 문 (돌길 9~11칸 위) · 파란 천막 6 (왼쪽 4칸짜리 · 오른쪽 3칸짜리) · 물건
    m.objs.append(('awning', 136, 469, -2)); m.put(8, 31, 'o'); m.put(12, 31, 'o')
    for (r, py) in ((40, 643), (44, 709), (48, 773)):
        m.objs.append(('stall', 37, py, py + 30)); F(2, r, 5, r + 1, 'X')
        m.objs.append(('stallS', 166, py, py + 30)); F(10, r, 12, r + 1, 'X')
    used = set()
    for (x, yt, kind) in GOODS:
        r = int(yt + 0.5)
        assert (x, r) not in used and m.at(x, r) == 'p', ('goods', x, yt, m.at(x, r)); used.add((x, r))
        m.prop(kind, x, r, 'o', dy=round((yt - r) * TS))
    m.sign(14, 50, 'market')
    for x in (2, 4, 6, 14):
        m.deco('yflower', x * TS, 30 * TS)
    for r in range(31, 50, 2):
        m.deco('yflower', 15 * TS, r * TS + 6)
    # 자리
    m.npc('rollcall', 20, 9)
    for i, (x, y) in enumerate(((32, 27), (33, 28), (34, 28), (35, 28), (36, 28))):
        m.npc(f'lunch{i}', x, y)
    m.npc('shop1', 5, 42); m.npc('shop2', 11, 46); m.npc('shop3', 5, 50); m.npc('booth', 5, 46); m.npc('granny', 9, 36)
    m.npc('fisher', 25, 46); m.npc('sailor', 36, 40); m.npc('kid', 19, 17); m.npc('club', 9, 47)
    # 0071: 트레이너는 도시 길 위에 두지 않음 — 아래 모래사장에만 (시가지 · 학교 앞 거리에는 없음)
    m.npc('trainer1', 11, 57); m.npc('trainer2', 26, 56); m.npc('tbeach3', 35, 58); m.npc('giver1', 13, 21)
    # 닿을 수 없는 빈 칸은 막아 둠 (그림은 그대로): 돔 뒤 · 울타리 바깥 물가 · 창고 옆 풀 · 창고에서만 나갈 수 있는 잔교
    F(8, 7, 12, 7, 'X'); F(2, 17, 2, 19, 'X'); m.put(23, 32, 'X'); F(32, 32, 38, 33, 'X')
    F(2, 42, 2, 43, 'X'); m.put(2, 46, 'X')          # 천막 밑 바구니 뒤
    m.warps = {'17,0': 'north', '18,0': 'north', '19,0': 'north', '17,59': 'south', '18,59': 'south', '19,59': 'south'}
    return m


# ───────────────────────── 2. 시가지 (도시 그림 A 의 건물) ─────────────────────────
def downtown():
    O = 2                                    # 맨 위에 바닷가 두 줄을 더 넣어, 아래 내용 전체를 2칸 내림
    m = Map('cityDown', '합스 시티 · 시가지', 40, 52 + O)
    F = lambda x0, y0, x1, y1, ch, only=None: m.fill(x0, y0 + O, x1, y1 + O, ch, only)
    place = lambda sprite, tx, by, door=None, **kw: m.place(sprite, tx, by + O, door, **kw)
    prop = lambda sprite, x, y, ch='o': m.prop(sprite, x, y + O, ch)
    sign = lambda x, y, name: m.sign(x, y + O, name)
    npc = lambda name, x, y: m.npc(name, x, y + O)
    # 맨 위 네 줄 = 항구 마을 아래 모래사장이 그대로 이어짐 (양옆 바다가 안쪽으로 둥글게 잦아듦) → 돌계단 → 큰길
    m.fill(0, 0, 39, 3, 'a')
    for y, (l, r) in enumerate(((7, 37), (6, 37), (4, 38), (2, 39))):       # 항구 마을 맨 아랫줄: 바다 = 0~7칸 · 37~39칸
        m.fill(0, y, l, y, '~'); m.fill(r, y, 39, y, '~')
    m.fill(0, 4, 39, 5, 'T'); m.fill(16, 4, 20, 5, '.')
    m.fill(0, 6, 1, 51 + O, 'T'); m.fill(38, 6, 39, 51 + O, 'T'); m.fill(0, 50 + O, 39, 51 + O, 'T')
    m.fill(17, 4, 19, 51 + O, 'p'); m.fill(17, 4, 19, 4, 'h')
    # 시청 (큰 건물) · 체육관 2 (돔). 옆으로 뻗은 길은 나무 벽에서 한 칸 띄움
    F(3, 14, 36, 16, 'p')
    place('grand', 3, 13, door=8, name='cityhall', wt=11)
    m.put(9, 13 + O, 'D'); m.doors[f'9,{13 + O}'] = 'cityhall'            # 아치 문이 둘 (한 칸 간격)
    F(7, 14, 9, 14, 'p')
    place('gym', 25, 13, door=27, name='gym2')
    for y in (11, 12, 13):
        prop('bush', 24, y, 'b'); prop('bush', 30, y, 'b')
    sign(23, 13, 'gym2')
    F(32, 5, 36, 6, 'f'); F(32, 9, 36, 10, 'f')
    for x in (15, 21):
        for y in (4, 8, 12):
            prop('lamp', x, y, 'L')
    sign(14, 13, 'fr')                      # 프랑스어
    # 분수 광장: 큰길 가운데 (18칸) 를 축으로 좌우 대칭 (13~23칸) — 왼쪽 큰 집과 한 칸 떨어짐
    F(13, 17, 23, 27, 'p')
    place('fountain', 17, 23, wt=3, solid_rows=3, name='fountain')
    for (x, y) in ((13, 18), (23, 18), (13, 26), (23, 26)):
        prop('lamp', x, y, 'L')
    for (x, y) in ((15, 20), (21, 20), (15, 24), (21, 24)):
        prop('bush', x, y, 'b')
    # 왼쪽 큰 집 · 오른쪽 창문 건물 (밤에 창이 깜빡임)
    F(3, 28, 36, 30, 'p')
    place('tanbig', 3, 26, door=7, name='apart1', wt=9, solid_rows=5)
    F(6, 27, 8, 27, 'p')
    px, py = place('greytall', 30, 26, door=32, name='morse', wt=5, solid_rows=6, dx=4)
    F(31, 27, 33, 27, 'p')
    m.morse = {'x': px, 'y': py, 'wins': city_draw.MORSE_WINS}
    sign(29, 26, 'morse')
    # 아래 주택가
    F(3, 39, 36, 41, 'p')
    place('grey', 3, 38, door=5, name='house4', wt=5, solid_rows=4, dx=-1)
    place('tansmall', 9, 38, door=11, name='house5', wt=6, solid_rows=4, dx=-4)
    place('center', 22, 38, door=24, name='center2', wt=5, dx=-3)
    place('house', 28, 38, door=30, name='house6', wt=5, dx=8)
    place('houseS', 33, 38, door=34, name='house7', wt=4, solid_rows=3, dx=1)
    # 공원 (아래) — 꽃밭 (큰길을 축으로 대칭)
    F(4, 44, 7, 45, 'f'); F(11, 46, 14, 47, 'f'); F(22, 46, 25, 47, 'f'); F(29, 44, 32, 45, 'f')
    for (x, y) in ((16, 34), (20, 34), (16, 44), (20, 44)):
        prop('lamp', x, y, 'L')
    sign(21, 42, 'park')
    # 사람
    npc('lore', 15, 25); npc('oldman', 22, 19); npc('girl', 12, 22)
    npc('giver2', 27, 45)
    npc('clerk', 10, 15); npc('walker', 30, 16); npc('exam', 4, 17); npc('tip', 33, 17); npc('lingo', 16, 10)
    m.warps = {'17,0': 'north', '18,0': 'north', '19,0': 'north', f'17,{51 + O}': 'south', f'18,{51 + O}': 'south', f'19,{51 + O}': 'south'}
    return m


# ───────────────────────── 3. 학교 앞 거리 (직접 찍은 도트: 체육관 · 집 · 학교) ─────────────────────────
def school():
    m = Map('citySchool', '합스 시티 · 학교 앞 거리', 40, 61)      # 58 → 61: 정문의 긴 기둥이 설 자리 3줄 (52~54) 을 넣고 큰길을 아래로
    F = m.fill
    F(0, 0, 39, 1, 'T'); F(0, 2, 1, 60, 'T'); F(38, 2, 39, 60, 'T'); F(0, 59, 39, 60, 'T')
    F(17, 0, 19, 36, 'p')
    # 체육관 3~8: 왼쪽 → 오른쪽, 위 → 아래 순서 (갈수록 강함)
    gyms = [('gym3', 6, 9), ('gym4', 28, 9), ('gym5', 6, 21), ('gym6', 28, 21), ('gym7', 6, 33), ('gym8', 28, 33)]
    for (name, x, by) in gyms:
        F(3, by + 1, 36, by + 3, 'p')
        m.place('gym', x, by, door=x + 2, name=name)
        for y in (by - 2, by - 1, by):
            m.prop('bush', x - 1, y, 'b'); m.prop('bush', x + 5, y, 'b')
        m.sign(x - 2 if x < 20 else x + 6, by, name)
    # 집 (사이사이)
    m.place('house', 12, 9, door=14, name='house8', wt=5, dx=8)
    m.place('houseS', 22, 9, door=23, name='house9', wt=4, solid_rows=3, dx=1)
    m.place('houseW', 21, 21, door=None, wt=6, solid_rows=3, dx=1)
    m.place('house', 11, 21, door=13, name='house10', wt=5, dx=8)
    m.place('houseS', 22, 33, door=23, name='house11', wt=4, solid_rows=3, dx=1)
    m.place('house', 12, 33, door=14, name='house12', wt=5, dx=8)
    for (x, y) in ((16, 5), (20, 5), (16, 17), (20, 17), (16, 29), (20, 29)):
        m.prop('lamp', x, y, 'L')
    F(3, 14, 15, 15, 'f', only='.'); F(21, 26, 36, 27, 'f', only='.')
    # 학교 (원본 그림 15×10 칸) — 길은 왼쪽으로 돌아 남쪽 정문으로
    SX, SY = 12, 42
    F(3, 37, 5, 57, 'p'); F(3, 55, 36, 57, 'p'); F(34, 37, 36, 57, 'p')
    F(6, 38, 33, 40, 'T')
    F(SX, SY, SX + 14, SY + 9, 'X')
    # 학교는 바위 벼랑에 기대어 서 있음 (원본 귀퉁이의 바위를 양옆으로 이어 줌) — 벼랑 위는 숲
    SP['cliff'] = _cliff((34 - 6) * TS)
    m.objs.append(('cliff', 6 * TS, SY * TS - 16, -1))
    full = Image.new('RGBA', (240, 172)); full.alpha_composite(SP['school'], (0, 12)); full.alpha_composite(SP['schoolcap'], (30, 0))
    SP['schoolfull'] = full                                     # 학교 + 처마 (벼랑보다 나중에 그려지도록 한 장으로)
    m.objs.append(('schoolfull', SX * TS, SY * TS - 12, SY * TS))
    m.objs.append(('schoolbrick', SX * TS + 96, (SY + 10) * TS, -1))        # 정문 아래부터 큰길까지 벽돌길
    m.objs.append(('schoolgateP', SX * TS + 70, SY * TS + 152, (SY + 12) * TS)); m.put(SX + 5, SY + 12, 'o'); m.put(SX + 9, SY + 12, 'o')   # 발 칸만 막힘 · 그 위는 덮개 층 (기둥 뒤로 지나감)
    m.objs.append(('schoolgate', SX * TS + 70, SY * TS + 152, -2))
    F(SX, SY - 1, SX + 14, SY - 1, 'X')
    for y in range(SY + 4, SY + 10):                  # 그림 안에서 걸을 수 있는 칸: 현관 · 잔디 · 벽돌길
        for x in range(SX + 5, SX + 10):
            if (y == SY + 4 and x not in (SX + 6, SX + 7, SX + 8)) or (y == SY + 9 and x not in (SX + 6, SX + 7, SX + 8)):
                continue
            m.g[y][x] = '.'
    m.put(SX + 7, SY + 3, 'D'); m.doors[f'{SX + 7},{SY + 3}'] = 'school'; m.pts['school'] = [SX + 7, SY + 3]
    m.school = [SX, SY]
    F(SX + 6, SY + 10, SX + 8, SY + 12, 'p')                    # 정문 아래 길 (기둥 사이)
    F(6, 52, SX + 4, 52, 'F'); F(SX + 10, 52, 33, 52, 'F')      # 학교 울타리 (정문 양옆)
    F(7, 54, SX + 2, 54, 'f', only='.'); F(SX + 12, 54, 32, 54, 'f', only='.')
    F(6, 45, 11, 51, 'T'); F(27, 45, 33, 51, 'T')
    F(6, SY - 1, 11, SY + 2, 'X'); F(27, SY - 1, 33, SY + 2, 'X')          # 벼랑
    F(8, 50, 11, 51, '.'); F(27, 50, 30, 51, '.')
    m.sign(SX + 11, SY + 12, 'school'); m.sign(SX + 3, SY + 12, 'letter')      # 정문 기둥 (SX+5 · SX+9) · 처마와 겹치지 않게 한 칸 바깥
    m.npc('grad', 23, 56); m.npc('freshman', 16, 56); m.npc('guard', SX + 9, SY + 8)
    m.npc('giver3', 24, 11)
    m.npc('jogger', 4, 45); m.npc('artist', 35, 47); m.npc('parcel', 21, 13)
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
        import city_npcs2                                  # 0071: 같은 양식으로 새로 찍은 6명 (19 사감쌤 · 20 할머니 · 21 낚시꾼 · 22 수영 선수 · 23 도복 · 24 메타몽 마니아)
        extra = [f() for f in city_npcs2.NEW]
        sheet = Image.new('RGBA', ((19 + len(extra)) * 16, 24))   # 사람 19명 (직접 찍은 도트) + 새 5명 — 16×24 칸, 발을 아래에 맞춤
        for i in range(19):
            n = SP[f'npc{i}']
            sheet.alpha_composite(n, (i * 16 + (16 - n.width) // 2, 24 - n.height))
        for i, n in enumerate(extra):
            sheet.alpha_composite(n, ((19 + i) * 16, 0))
        sheet.save(os.path.join(out, 'npcs.png'), optimize=True)
    with open(os.path.join(ROOT, 'web', 'js', 'safari-city.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// tools/build_city.py 가 만듦 — 손으로 고치지 말 것. 합스 시티 지도 (칸 · 문 · 표지판 · 자리 이름). 대사 · 사람 = safari-city-data.js\n')
        f.write('export const CITY = ' + json.dumps(maps, ensure_ascii=False, indent=1) + ';\n')


if __name__ == '__main__':
    main()
