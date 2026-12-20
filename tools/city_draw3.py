# city_draw3 v1 (2026-12-20) — 항구 마을 소품을 원본 (art/city-src/cityB.png) 치수 · 색대로 다시 찍음.
#   회색 바다 바위 (흰 물결 띠 + 짙은 파랑 띠) · 요트 · 등대 · 파란 지붕 가게 · 부두 말뚝 · 시장 물건 8종 · 파란 천막 (4칸 · 3칸)
#   치수는 .work/r70/ruler2.py 로 원본을 게임 크기 (칸 = 16px) 로 줄여 8배로 키워 잰 것.
#   혼자 돌리면: python tools/city_draw3.py → .work/r70/draw3.png (6배 미리 보기)
import os
from PIL import Image, ImageDraw
from city_draw import new, R, P, poly, ell, line, outline, K, lattice

NV = (30, 46, 92, 255)            # 원본의 남색 바깥선


def art(rows, pal):
    """글자 그림 → 조각. pal: 글자 → 색 ('.' = 투명)."""
    im = new(len(rows[0]), len(rows)); px = im.load()
    for y, r in enumerate(rows):
        assert len(r) == len(rows[0]), (y, len(r), len(rows[0]))
        for x, ch in enumerate(r):
            if ch != '.':
                px[x, y] = pal[ch]
    return im


# ── 바다 바위: 24×20. h 짙은 파랑 띠 · w 흰 물결 · 회색 바위 (밝은 윗면 L · 옆면 M · 그늘 D) ──
ROCK = [
    '........hhhhhhhh........',
    '.....hhhhhhhhhhhhhh.....',
    '...hhhhhhhKKKKKhhhhhh...',
    '..hhhhhhKKLLLLLKKhhhhh..',
    '.hhhhhhKLLLLLLLLlKhhhhh.',
    '.hhhhhKLLLLLLLLLllKhhhh.',
    'hhhhhKlLLLLLLLLlllMKhhhh',
    'hhhhhKMllLLLLLllMMMKhhhh',
    'hhhhKMMMlllLllMMMMDKhhhh',
    'hhhwKMMMMMlMMMMMDDDKwhhh',
    'hhwwKMMMMMMMMMMDDDDKwwhh',
    'hhwKMMMDMMMMMDDDDDdKKwhh',
    'hhwKMMDDMMMMDDDDDddKwwhh',
    'hhwwKDDDDMMDDDDDdddKwhhh',
    'hhhwwKKDDDDDDDddKKKwwhhh',
    '.hhhwwwKKKKKKKKKwwwwhhh.',
    '.hhhhhwwwwwwwwwwwhhhhh..',
    '..hhhhhhhhhhhhhhhhhhh...',
    '....hhhhhhhhhhhhhhh.....',
    '.......hhhhhhhhh........',
]
ROCK_PAL = {'h': (4, 70, 196, 255), 'w': (236, 246, 255, 255), 'K': (52, 60, 86, 255), 'L': (214, 222, 228, 255), 'l': (170, 184, 190, 255),
            'M': (112, 126, 120, 255), 'D': (96, 82, 92, 255), 'd': (70, 62, 80, 255)}


def searock(flip=False):
    im = art(ROCK, ROCK_PAL)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


# ── 부두 말뚝 (흰 갈고리 모양): 10×10 ──
BOLL = [
    '.KKKKKKKK.',
    'KWWWWWWWWK',
    'KWWWWWWbbK',
    'KWWsKKKKK.',
    'KWWsK.....',
    'KWWbK.....',
    'KWWbbK....',
    'KWWWbK....',
    '.KWWbK....',
    '..KKK.....',
]


def bollard():
    return art(BOLL, {'K': (66, 83, 128, 255), 'W': (244, 246, 248, 255), 'b': (161, 193, 226, 255), 's': (199, 216, 236, 255)})


# ── 요트: 44×40 (원본 43×42). 가운데 돛대 · 왼쪽 큰 돛 (크림 + 민트 줄) · 오른쪽 작은 크림 돛 · 둥근 크림 선체 ──
def sail():
    CR, CR2, KH, KD = (232, 238, 209, 255), (250, 250, 236, 255), (186, 186, 154, 255), (150, 154, 130, 255)
    MI, MI2, TE = (150, 226, 200, 255), (113, 183, 185, 255), (81, 143, 193, 255)
    im = new(44, 40)
    hull = new(44, 40)
    poly(hull, [(1, 27), (5, 23), (39, 23), (42, 27), (40, 34), (35, 38), (8, 38), (3, 34)], CR)
    R(hull, 3, 31, 40, 34, KH); R(hull, 5, 35, 38, 38, KD)
    poly(hull, [(7, 26), (37, 26), (38, 29), (8, 29)], CR2)
    R(hull, 22, 27, 33, 28, KH)                                   # 앉는 널
    P(hull, [(3, 26), (4, 26), (4, 25), (5, 25), (5, 24)], TE)    # 뱃머리의 청록 테
    outline(hull, NV)
    line(hull, 3, 30, 40, 30, NV)                                 # 뱃전 줄
    im.alpha_composite(hull)
    ls = new(44, 40)                                              # 왼쪽 돛: 돛대 꼭대기 (27,4) → 아래 (27,24) → 왼쪽 끝 (8,24)
    poly(ls, [(27, 4), (27, 24), (8, 24)], MI)
    px = ls.load()
    for y in range(4, 25):
        for x in range(8, 28):
            if px[x, y][3]:
                px[x, y] = CR if y <= 10 else MI if y <= 15 else CR if y <= 19 else MI2
                if x >= 24 and y > 10:
                    px[x, y] = MI2 if y <= 19 else TE              # 돛대 쪽 그늘
    outline(ls, NV); im.alpha_composite(ls)
    rs = new(44, 40)                                              # 오른쪽 돛
    poly(rs, [(31, 6), (31, 24), (39, 24)], CR)
    px = rs.load()
    for y in range(18, 25):
        for x in range(31, 40):
            if px[x, y][3]:
                px[x, y] = KH if y >= 21 else CR2
    outline(rs, NV); im.alpha_composite(rs)
    R(im, 28, 2, 30, 27, NV); R(im, 29, 3, 29, 26, (244, 246, 250, 255))      # 돛대
    return im


# ── 등대: 33×56 (v4 — 사용자가 고른 판) — 원본 (.work/r70/lh-grid.png) 의 치수 그대로, 위에서 살짝 내려다본 입체로 쌓음.
#   아래에서 위로: ① 받침 원판 → ② 원기둥 (앞에 동그란 점) → ③ 더 큰 원판 → ④ 더 굵은 원기둥 = 등실 (빙 둘러 유리창) → ⑤ 등실 지붕 (윗면) 위의 구
def lighthouse():
    WH, LT, SH, SH2, LN = (252, 252, 254, 255), (234, 235, 244, 255), (203, 204, 226, 255), (176, 180, 210, 255), (44, 48, 92, 255)
    NAVY2, BLUE, BLUE2 = (26, 30, 92, 255), (34, 72, 190, 255), (70, 120, 232, 255)
    W, H = 33, 56
    im = new(W, H)

    def put(t):
        outline(t, LN); im.alpha_composite(t)

    def plate(x0, y0, x1, y1, rim):
        """원판: 타원 윗면 + 아래쪽 두께 (rim px) 그늘."""
        t = new(W, H)
        ell(t, x0, y0 + rim, x1, y1, SH2)            # 옆 두께 (아래로 rim 만큼)
        ell(t, x0, y0, x1, y1 - rim, LT)             # 윗면
        ell(t, x0 + 3, y0 + 1, x1 - 8, y1 - rim - 3, WH)
        put(t)
        e = new(W, H); ell(e, x0, y0, x1, y1 - rim, LN); ell(e, x0 + 1, y0 + 1, x1 - 1, y1 - rim - 1, (0, 0, 0, 0))
        pe, pi = e.load(), im.load()
        for y in range((y0 + y1 - rim) // 2, y1 - rim + 1):   # 윗면의 앞쪽 테두리 선 (두께와 구분)
            for x in range(W):
                if pe[x, y][3]:
                    pi[x, y] = SH if pi[x, y] != LN else LN

    def cylinder(x0, y0, x1, y1, ry):
        """원기둥 옆면: 세로 벽 (y0~y1) + 아래로 둥근 밑변 (반지름 ry). 왼쪽 밝고 오른쪽으로 갈수록 그늘 (둥근 느낌)."""
        t = new(W, H)
        R(t, x0, y0, x1, y1, WH); ell(t, x0, y1 - ry, x1, y1 + ry, WH)
        pt = t.load(); cx = (x0 + x1) / 2; half = (x1 - x0) / 2
        for y in range(H):
            for x in range(W):
                if pt[x, y][3]:
                    k = (x - cx) / half
                    pt[x, y] = SH2 if k > 0.78 else SH if k > 0.45 else LT if (k > 0.1 or k < -0.8) else WH
        put(t)
    plate(0, 38, 32, 55, 3)                          # ① 받침 원판
    cylinder(5, 30, 27, 42, 6)                       # ② 아래 원기둥
    R(im, 14, 38, 18, 40, NAVY2); R(im, 15, 37, 17, 41, NAVY2); P(im, [(15, 38)], (70, 84, 160, 255))      # 앞의 동그란 점
    plate(0, 15, 32, 33, 3)                          # ③ 더 큰 원판
    cylinder(5, 7, 27, 21, 6)                        # ④ 등실 (굵은 원기둥)
    # 유리창: 원기둥을 빙 둘러 있어 밑변과 같은 곡선을 따라 휨 — 정면이 가장 낮고, 옆으로 돌아갈수록 올라가며 좁아 보임
    px = im.load()
    off = lambda x: -int(round(3.2 * ((x - 16) / 11.0) ** 2))
    for (f0, f1, front) in ((6, 9, False), (11, 21, True), (23, 26, False)):
        for x in range(f0, f1 + 1):
            o = off(x)
            for y in range(16 + o, 23 + o):
                if x in (f0, f1) or y in (16 + o, 22 + o):
                    px[x, y] = LN
                elif front:
                    px[x, y] = BLUE2 if y <= 18 + o else BLUE
                else:
                    px[x, y] = NAVY2
    t = new(W, H); ell(t, 5, 0, 27, 14, LT); ell(t, 7, 1, 21, 9, WH); put(t)      # 등실 지붕 (윗면)
    t = new(W, H); ell(t, 11, 0, 21, 10, LT)                                        # ⑤ 구
    ell(t, 12, 1, 17, 6, WH)
    pt = t.load()
    for y in range(11):
        for x in range(11, 22):
            if pt[x, y][3] and (x - 16) + (y - 5) >= 5:
                pt[x, y] = SH
    put(t)
    return im


# ── 파란 지붕 가게: 66×60 (원본 64×60). 팔각 지붕 (윗면 세로줄 · 앞면 짙은 띠 + 흰 고리 표지) · 비스듬한 옆벽 · 하늘색 문 · 빨간 글씨 간판 ──
def mart():
    B1, B2, B3, B4 = (63, 175, 243, 255), (7, 123, 226, 255), (3, 88, 178, 255), (120, 205, 250, 255)
    WL, WL2, TR, GL = (236, 242, 250, 255), (169, 191, 227, 255), (120, 136, 170, 255), (201, 228, 244, 255)
    im = new(66, 60)
    # 옆벽 (비스듬) + 앞벽
    wall = new(66, 60)
    poly(wall, [(0, 30), (6, 36), (6, 58), (0, 52)], WL); poly(wall, [(65, 30), (59, 36), (59, 58), (65, 52)], WL2)
    R(wall, 6, 36, 59, 58, WL2)
    R(wall, 6, 36, 59, 39, TR); R(wall, 6, 37, 59, 38, (214, 222, 236, 255))      # 처마 밑 몰딩
    R(wall, 6, 54, 59, 58, (214, 222, 240, 255))                                  # 밑단
    outline(wall, NV)
    line(wall, 6, 36, 6, 58, NV); line(wall, 59, 36, 59, 58, NV)
    im.alpha_composite(wall)
    # 왼쪽 창 · 문 · 간판
    R(im, 8, 42, 15, 55, TR); R(im, 9, 43, 14, 54, (188, 204, 236, 255)); R(im, 9, 43, 14, 45, WL)
    R(im, 16, 40, 32, 58, NV); R(im, 17, 41, 31, 58, B1); R(im, 17, 41, 31, 43, (150, 214, 250, 255)); R(im, 19, 55, 29, 56, WL)
    R(im, 41, 41, 56, 52, TR); R(im, 42, 42, 55, 51, (252, 246, 232, 255))
    for (x0, y0, x1, y1) in ((43, 43, 45, 47), (47, 43, 48, 47), (50, 43, 54, 44), (50, 45, 51, 47), (52, 46, 54, 47), (43, 49, 54, 50)):
        R(im, x0, y0, x1, y1, (226, 58, 48, 255))
    P(im, [(44, 44), (44, 45), (44, 46)], (252, 246, 232, 255))
    # 지붕
    roof = new(66, 60)
    poly(roof, [(8, 1), (57, 1), (65, 9), (65, 30), (59, 36), (6, 36), (0, 30), (0, 9)], B2)
    poly(roof, [(8, 1), (57, 1), (63, 8), (63, 17), (2, 17), (2, 8)], B1)          # 윗면
    for x in range(9, 58, 6):
        R(roof, x, 2, x + 1, 16, B4)                                              # 세로줄 (골)
        R(roof, x + 3, 3, x + 3, 16, (40, 150, 236, 255))
    R(roof, 1, 17, 64, 18, B3)                                                    # 윗면과 앞면 사이 꺾임
    R(roof, 6, 34, 59, 35, B3)
    outline(roof, NV)
    im.alpha_composite(roof)
    # 흰 고리 표지 (가운데 x=32)
    ell(im, 25, 19, 40, 33, NV); ell(im, 26, 20, 39, 32, (244, 248, 252, 255)); ell(im, 29, 23, 36, 29, B2); ell(im, 31, 25, 34, 27, (244, 248, 252, 255))
    return im


# ── 시장 물건 (한 칸 15~16px) ──
def crate():       # 나무 상자 (널 2줄)
    im = new(15, 15)
    R(im, 0, 0, 14, 14, K); R(im, 1, 1, 13, 13, (185, 166, 92, 255))
    R(im, 1, 1, 13, 2, (222, 205, 126, 255))
    for y in (5, 10):
        R(im, 2, y, 12, y + 1, (142, 118, 55, 255)); R(im, 2, y - 1, 12, y - 1, (199, 185, 132, 255))
    R(im, 1, 7, 13, 7, (95, 73, 52, 255))
    return im


def veg():         # 채소 선반: 위 = 엮은 노란 덮개 · 아래 = 초록 채소
    im = new(15, 16)
    R(im, 0, 0, 14, 15, K); R(im, 1, 1, 13, 7, (218, 204, 105, 255)); R(im, 1, 9, 13, 14, (60, 66, 64, 255))
    for (x, y) in ((3, 2), (7, 2), (11, 2), (5, 4), (9, 4), (3, 6), (7, 6), (11, 6)):
        P(im, [(x, y)], (158, 156, 106, 255)); P(im, [(x + 1, y)], (133, 120, 91, 255))
    R(im, 2, 10, 12, 13, (82, 160, 73, 255)); R(im, 3, 10, 11, 11, (120, 200, 96, 255)); R(im, 2, 13, 12, 13, (80, 113, 73, 255))
    return im


def pot():         # 항아리: 남색 테 두른 아가리 · 황토색 몸
    im = new(15, 15)
    ell(im, 0, 3, 14, 14, (126, 112, 92, 255)); ell(im, 1, 3, 12, 12, (159, 144, 125, 255)); ell(im, 3, 6, 6, 9, (186, 176, 176, 255))
    outline(im)
    ell(im, 2, 0, 12, 8, (32, 31, 54, 255)); ell(im, 3, 1, 11, 7, (214, 213, 220, 255)); ell(im, 4, 2, 10, 6, (32, 31, 54, 255)); ell(im, 5, 3, 9, 5, (100, 89, 86, 255))
    return im


def wflower():     # 흰 꽃 상자
    im = new(15, 15)
    R(im, 0, 5, 14, 14, K); R(im, 1, 6, 13, 13, (165, 140, 83, 255)); R(im, 1, 11, 13, 13, (92, 83, 64, 255))
    for (cx, cy, c) in ((4, 5, (240, 241, 229, 255)), (10, 4, (240, 241, 229, 255)), (7, 8, (240, 241, 229, 255)), (2, 9, (112, 200, 153, 255)), (12, 8, (92, 128, 103, 255)),
                        (7, 2, (112, 200, 153, 255))):
        ell(im, cx - 2, cy - 2, cx + 2, cy + 2, K); ell(im, cx - 1, cy - 1, cx + 1, cy + 1, c)
    P(im, [(4, 5), (10, 4), (7, 8)], (236, 200, 90, 255))
    return im


def board():       # 가격표 판 (나무 틀 · 흰 종이 · 파란 줄)
    im = new(15, 15)
    R(im, 0, 0, 14, 14, (55, 54, 68, 255)); R(im, 1, 1, 13, 13, (160, 126, 113, 255)); R(im, 2, 2, 12, 11, (238, 237, 225, 255))
    for y in (4, 6, 8):
        R(im, 3, y, 11, y, (159, 166, 190, 255))
    R(im, 3, 4, 5, 4, (104, 110, 132, 255)); R(im, 1, 12, 13, 13, (99, 60, 48, 255))
    return im


def yflower():     # 노란 꽃 덤불 15×14 (원본: 짙은 초록 잎 위에 노란 꽃 다섯 송이)
    im = new(15, 14)
    ell(im, 0, 4, 14, 13, (40, 140, 70, 255)); ell(im, 1, 4, 12, 11, (70, 180, 90, 255))
    outline(im, (30, 90, 60, 255))
    for (cx, cy) in ((3, 6), (11, 6), (7, 3), (5, 10), (10, 10)):
        R(im, cx - 2, cy - 1, cx + 2, cy + 1, (252, 220, 60, 255)); R(im, cx - 1, cy - 2, cx + 1, cy + 2, (252, 220, 60, 255))
        P(im, [(cx, cy)], (240, 150, 30, 255)); P(im, [(cx - 1, cy - 1)], (255, 244, 150, 255))
    return im


def stall(w=64):   # 파란 천막: 우진각 지붕 (왼쪽 흰 면 · 오른쪽 짙은 면 · 흰 마룻대) · 물결 끝단 · 나무 기둥. w = 64 (4칸) 또는 48 (3칸)
    h = 48
    im = new(w, h)
    for x in (2, w - 5):
        R(im, x, 28, x + 2, 45, (190, 130, 70, 255)); R(im, x, 28, x, 45, (226, 170, 100, 255)); R(im, x - 1, 45, x + 3, 47, (150, 96, 56, 255))
    outline(im)
    r = new(w, h)
    R(r, 0, 0, w - 1, 25, (91, 165, 241, 255))
    poly(r, [(0, 0), (w - 1, 0), (w - 14, 13), (13, 13)], (173, 205, 250, 255))
    poly(r, [(0, 1), (13, 13), (0, 25)], (244, 248, 228, 255)); poly(r, [(w - 1, 1), (w - 14, 13), (w - 1, 25)], (70, 112, 200, 255))
    R(r, 13, 13, w - 14, 13, (250, 252, 255, 255))
    for x in range(0, w, 8):
        R(r, x, 26, x + 6, 28, (82, 157, 243, 255)); R(r, x + 1, 29, x + 5, 29, (82, 157, 243, 255)); R(r, x + 1, 26, x + 5, 26, (150, 214, 250, 255))
    R(r, 0, 25, w - 1, 25, (49, 51, 81, 255))
    im.alpha_composite(outline(r, (49, 51, 81, 255)))
    return im


def stairs_tile():  # 16×16 돌계단 3단 (밝은 디딤면 · 회색 챌면 · 짙은 줄)
    im = new(16, 16)
    TOP, FACE, LN, SHD = (240, 242, 246, 255), (167, 171, 183, 255), (109, 114, 130, 255), (207, 211, 220, 255)
    for i, y in enumerate((0, 5, 10)):
        R(im, 0, y, 15, y + 1, TOP); R(im, 0, y + 2, 15, y + 2, SHD); R(im, 0, y + 3, 15, y + 3, FACE); R(im, 0, y + 4, 15, y + 4, LN)
    R(im, 0, 15, 15, 15, LN)
    return im


DRAW = {'searock': searock, 'bollard': bollard, 'sail': sail, 'statue': lighthouse, 'mart': mart, 'crate': crate, 'veg': veg, 'pot': pot, 'wflower': wflower,
        'board': board, 'yflower': yflower, 'stall': stall, 'stallS': lambda: stall(48)}
DOORX = {'mart': 24.5}


def redraw(sp):
    for name, fn in DRAW.items():
        sp[name] = fn()
    sp['searockF'] = searock(True)
    return sp


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ims = [fn() for fn in DRAW.values()]
    W = sum(i.width + 6 for i in ims) + 6; H = max(i.height for i in ims) + 12
    sheet = Image.new('RGBA', (W, H), (10, 100, 238, 255)); x = 6
    for i in ims:
        sheet.alpha_composite(i, (x, 6)); x += i.width + 6
    sheet.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(root, '.work', 'r70', 'draw3.png'))
    print('draw3.png', (W * 4, H * 4))
