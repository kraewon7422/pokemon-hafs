# build_gyms v2 (2026-12-20) — 합스 시티 체육관 8곳 내부 (17×23 칸) 그림 + 칸 자료.
# v2: 큰 미로 (두꺼운 벽 · 기둥 · 트레이너 3명) · 바닥 그림자 · 7번 = 페어리 / v1: 13×17 칸 (.work/old/build_gyms_v1.py) tools/build_city.py 가 불러 씀.
#   혼자 돌리면: python tools/build_gyms.py  → .work/r70/gyms.png (8곳 2배 모아 보기)
# 타입마다 바닥 · 벽 · 장애물이 다름: 물=수영장 타일+풀  격투=마루+다다미+샌드백  고스트=영혼의 탑 (묘비 · 촛불)  불꽃=화산암+용암
#   풀=온실 정원 (산울타리)  전기=철판+전기 울타리  에스퍼=체크 타일+수정 기둥  드래곤=돌 신전+붉은 융단
# 칸 글자: # 벽  . 바닥  = 단상 (관장 자리)  B 장애물  O 석상  M 나가는 발판
import os, random
from PIL import Image

TS, W, H = 16, 17, 23
CX = W // 2
# 체육관마다 다른 미로 (직접 짠 배치 — 안쪽 15×16 칸만 적음. 위 4줄 (뒷벽 · 단상) 과 아래 3줄 (석상 · 발판) 은 공통).
#   W 벽 덩어리 (윗면 + 앞면)  B 타입 장애물 (풀 · 용암 · 산울타리 …)  P 기둥  . 바닥  t 트레이너 3명
#   구성: 두꺼운 벽 사이로 꼬불꼬불 이어지는 길 · 맨 위 관장 단상 · 입구 양옆 석상 · 길목의 트레이너
MAZE = {
    'water': ['...t...........', 'WWWWWWWWWWWW...', '...............', '...BBBBBBBBBBBB', '...BBBBBBBBBBBB', '...............', 'WWWWW.WWWWWWW..', '..t......W.....',
              '.BBB.BBB.W.BBB.', '.BBB.BBB.W.BBB.', '.........W.....', '..WWWWWWWWWWW..', '...............', 'BBBBBB...BBBBBB', 'BBBBBB.t.BBBBBB', '...............'],
    'fight': ['...............', '.WWWWWWWWWWW.W.', '.W.........W.W.', '.W.WWWWW.t.W.W.', '.W.W...W...W.W.', '...W.B.WWWWW.W.', 'WW.W.B.......W.', '...W.WWWWWWWWW.',
              '.WWW...........', '.....WWW.WWWWW.', '.WWW.W.t...W...', '.W...W.WWW.W.WW', '.W.WWW.W...W...', '.W.....W.WWWWW.', '.WWWWW.W....t..', '...............'],
    'ghost': ['...............', 'WWWWWWW.WWWWWWW', 'W.............W', 'W.WWWWWWWWWWW.W', 'W.W.........W.W', 'W.W.B..t..B.W.W', 'W.W.........W.W', 'W.WWWWW.WWWWWWW',
              'W.............W', 'WWWWWWWWWWWWW.W', '...............', '.B.B.WWWWW.B.B.', '.....W.t.W.....', '.B.B.W...W.B.B.', '............t..', '...............'],
    'fire': ['...........t...', 'BBBBBBBBBBBB.BB', 'BBBBBBBBBBBB.BB', '...............', '.WW.WWWWWWWWWWW', '.W.............', 'tW.BBBBBBBBBB..', '.W.BBBBBBBBBB.W',
             '.W............W', 'WWWWWWWWWWWW.WW', '...............', 'BB.BBBBBBBBBBBB', 'BB.BBBBBBBBBBBB', '.......t.......', '.BBBBB...BBBBB.', '...............'],
    'grass': ['...............', 'BBBBB.BBBBBBBBB', 'B.t.B.........B', 'B.B.BBBBBBBBB.B', 'B.B.........B.B', 'B.BBBBBBB.B.B.B', 'B.......B.B...B', 'BBBBBBB.B.BBBBB',
              'B.....B.B.....B', 'B.BBB.B.BBBBB.B', 'B.B.t.B.......B', 'B.B.BBBBBBBBB.B', 'B.B...........B', 'B.BBBBBB.BBBBBB', '...........t...', '...............'],
    'electric': ['...............', 'WWWWWW...WWWWWW', '...............', '.P.P.P.P.P.P.P.', '............t..', 'BBBBB.BBBBBBBBB', '...............', '.P.P.P.P.P.P.P.',
                 '......t........', 'BBBBBBBBBBB.BBB', '...............', '.P.P.P.P.P.P.P.', '.........t.....', 'BBB.BBBBBBBBBBB', '...............', '...............'],
    'fairy': ['...............', '.WWWWWWWWWWWWW.', '.W...........W.', '.W.WWWWW.WWW.W.', '...W...W.W...W.', 'WW.W.t.W.W.WWW.', '...W...W.W.....', '.WWWW.WW.WWWWWW',
              '...............', '.WWW.WWWWW.WWW.', '.W...W...W...W.', '.W.B.W.B.W.B.W.', '.W...W...W...W.', '.WW.WWW.WWW.WW.', '..t.........t..', '...............'],
    'dragon': ['...............', 'WWWWWWWWWWW...W', 'W.........W.P.W', 'W.WWWWWWW.W...W', 'W.W.....W.WW.WW', 'W.W.WWW.W.....W', 'W.W.Wt..WWWWW.W', 'W.W.WWWWW.....W',
               'W.W.......WWW.W', 'W.WWWWWWWWW...W', 'W......t......W', 'WWWW.WWWWWWWWWW', '...P.......P...', '...............', '..B......t..B..', '...............'],
}
HEAD = ['#' * W, '#' * W, '#' + '.' * 6 + '=l=' + '.' * 6 + '#', '#' + '.' * 6 + '===' + '.' * 6 + '#']
FOOT = ['#.....O..gO.....#', '#' + '.' * 15 + '#', '#' * CX + 'M' + '#' * CX]
LAYOUTS = {k: HEAD + ['#' + r + '#' for r in v] + FOOT for k, v in MAZE.items()}
LAYOUT = None            # render() 가 그리는 동안의 배치
OUT = (40, 36, 56, 255)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


def blank(c=(0, 0, 0, 0)):
    return Image.new('RGBA', (TS, TS), c)


def rect(im, x0, y0, x1, y1, c):
    px = im.load()
    for y in range(max(0, y0), min(im.height, y1 + 1)):
        for x in range(max(0, x0), min(im.width, x1 + 1)):
            px[x, y] = c


def dots(im, pts, c):
    px = im.load()
    for (x, y) in pts:
        if 0 <= x < im.width and 0 <= y < im.height:
            px[x, y] = c


# ── 바닥 ──
def f_tile(base, grout, hi):          # 수영장 · 체크 타일 (8px 격자)
    def f(x, y):
        im = blank(base)
        for i in (0, 8):
            rect(im, i, 0, i, 15, grout); rect(im, 0, i, 15, i, grout)
        dots(im, [(2, 2), (10, 2), (2, 10), (10, 10)], hi)
        return im
    return f


def f_check(a, b, line):              # 큰 체크 (칸마다 번갈아)
    def f(x, y):
        c = a if (x + y) & 1 else b
        im = blank(c)
        rect(im, 0, 0, 15, 0, line); rect(im, 0, 0, 0, 15, line)
        dots(im, [(4, 4), (11, 11)], shade(c, 1.08)); dots(im, [(11, 5), (5, 11)], shade(c, 0.94))
        return im
    return f


def f_wood(base):                     # 마루 (가로 널)
    def f(x, y):
        im = blank(base)
        for yy in (0, 4, 8, 12):
            rect(im, 0, yy, 15, yy, shade(base, 0.78))
            rect(im, 0, yy + 1, 15, yy + 1, shade(base, 1.1))
        off = (y * 5 + x * 3) % 4
        for i, yy in enumerate((0, 4, 8, 12)):
            xx = (off * 4 + i * 7) % 16
            rect(im, xx, yy, xx, yy + 3, shade(base, 0.78))
        return im
    return f


def f_stone(base, seed):              # 돌바닥 (어긋난 돌판)
    def f(x, y):
        im = blank(base)
        rect(im, 0, 0, 15, 0, shade(base, 0.72)); rect(im, 0, 8, 15, 8, shade(base, 0.72))
        for (xx, y0) in ((0, 0), (8, 0), (4, 8), (12, 8)):
            rect(im, xx, y0, xx, y0 + 7, shade(base, 0.72))
        rect(im, 1, 1, 7, 1, shade(base, 1.12)); rect(im, 9, 1, 15, 1, shade(base, 1.12))
        rect(im, 5, 9, 11, 9, shade(base, 1.12)); rect(im, 13, 9, 15, 9, shade(base, 1.12)); rect(im, 0, 9, 3, 9, shade(base, 1.12))
        r = random.Random(seed * 1000 + x * 31 + y * 17)
        dots(im, [(r.randrange(1, 15), r.randrange(2, 7)), (r.randrange(1, 15), r.randrange(10, 15))], shade(base, 0.86))
        return im
    return f


def f_metal(base):                    # 철판 (리벳)
    def f(x, y):
        im = blank(base)
        rect(im, 0, 0, 15, 0, shade(base, 1.18)); rect(im, 0, 0, 0, 15, shade(base, 1.18))
        rect(im, 0, 15, 15, 15, shade(base, 0.74)); rect(im, 15, 0, 15, 15, shade(base, 0.74))
        dots(im, [(2, 2), (13, 2), (2, 13), (13, 13)], shade(base, 0.66))
        dots(im, [(3, 3), (12, 3), (3, 12), (12, 12)], shade(base, 1.25))
        return im
    return f


def f_grass(base):                    # 온실 잔디
    def f(x, y):
        im = blank(base)
        r = random.Random(x * 13 + y * 7)
        for _ in range(5):
            xx, yy = r.randrange(1, 15), r.randrange(2, 15)
            dots(im, [(xx, yy), (xx, yy - 1)], shade(base, 0.86)); dots(im, [(xx + 1, yy - 1)], shade(base, 1.12))
        return im
    return f


def f_diamond(base, motif, line):     # 페어리: 밝은 타일 + 가운데 마름모 꽃무늬
    def f(x, y):
        im = blank(base)
        rect(im, 0, 0, 15, 0, line); rect(im, 0, 0, 0, 15, line)
        m = motif if (x + y) & 1 else shade(motif, 1.08)
        for i, wdt in enumerate((1, 2, 3, 3, 2, 1)):
            rect(im, 8 - wdt, 5 + i, 7 + wdt, 5 + i, m)
        dots(im, [(7, 7), (8, 7), (7, 8), (8, 8)], (255, 250, 240, 255))
        dots(im, [(3, 3), (12, 3), (3, 12), (12, 12)], shade(base, 0.93))
        return im
    return f


# ── 장애물 (frame 0/1) ──
def b_pool(deep, light, rim):
    def b(x, y, f, L, R):
        im = blank(deep)
        for i in range(0, 16, 8):
            xx = (i + 3 + f * 4 + y * 3) % 16
            rect(im, xx, 5, min(15, xx + 3), 5, light); rect(im, (xx + 6) % 16, 11, min(15, (xx + 6) % 16 + 2), 11, light)
        rect(im, 0, 0, 15, 1, rim); rect(im, 0, 2, 15, 2, shade(deep, 0.75))
        rect(im, 0, 14, 15, 15, rim); rect(im, 0, 13, 15, 13, shade(rim, 0.8))
        if L: rect(im, 0, 0, 1, 15, rim)
        if R: rect(im, 14, 0, 15, 15, rim)
        return im
    return b


def b_lava(a, bcol, rim):
    def b(x, y, f, L, R):
        im = blank(a)
        r = random.Random(x * 9 + f * 101)
        for _ in range(4):
            xx, yy = r.randrange(2, 13), r.randrange(4, 12)
            rect(im, xx, yy, xx + 1, yy, bcol); dots(im, [(xx, yy - 1)], (255, 240, 170, 255))
        rect(im, 0, 0, 15, 1, rim); rect(im, 0, 2, 15, 2, shade(a, 0.7)); rect(im, 0, 14, 15, 15, rim); rect(im, 0, 13, 15, 13, shade(rim, 1.3))
        if L: rect(im, 0, 0, 1, 15, rim)
        if R: rect(im, 14, 0, 15, 15, rim)
        return im
    return b


def b_rail(wood, bag):                # 격투: 나무 난간 + 샌드백 (세 칸마다)
    def b(x, y, f, L, R):
        im = blank()
        rect(im, 0, 5, 15, 7, wood); rect(im, 0, 5, 15, 5, shade(wood, 1.25)); rect(im, 0, 8, 15, 8, OUT); rect(im, 0, 4, 15, 4, OUT)
        for xx in (2, 12):
            rect(im, xx, 3, xx + 1, 14, wood); rect(im, xx - 1, 3, xx - 1, 14, OUT); rect(im, xx + 2, 3, xx + 2, 14, OUT); rect(im, xx - 1, 2, xx + 2, 2, OUT); rect(im, xx - 1, 15, xx + 2, 15, OUT)
        if x % 3 == 1:
            rect(im, 5, 0, 10, 12, OUT); rect(im, 6, 1, 9, 11, bag); rect(im, 6, 1, 6, 11, shade(bag, 1.3)); rect(im, 6, 5, 9, 5, shade(bag, 0.7)); rect(im, 7, 0, 8, 0, (200, 200, 210, 255))
        return im
    return b


def b_grave(stone):
    def b(x, y, f, L, R):
        im = blank()
        rect(im, 3, 3, 12, 14, OUT); rect(im, 4, 2, 11, 2, OUT); rect(im, 4, 3, 11, 13, stone)
        rect(im, 4, 3, 4, 13, shade(stone, 1.25)); rect(im, 11, 3, 11, 13, shade(stone, 0.75))
        rect(im, 7, 5, 8, 10, shade(stone, 0.6)); rect(im, 6, 6, 9, 7, shade(stone, 0.6))
        rect(im, 2, 14, 13, 15, shade(stone, 0.7)); rect(im, 2, 15, 13, 15, OUT)
        if x % 3 == 0:                 # 도깨비불 (깜빡)
            c = (150, 130, 255, 255) if f == 0 else (200, 190, 255, 255)
            dots(im, [(1, 4 - f), (1, 5 - f), (0, 5 - f)], c)
        return im
    return b


def b_hedge(g, flower):
    def b(x, y, f, L, R):
        U = LAYOUT[y - 1][x] != 'B'; D = LAYOUT[y + 1][x] != 'B'
        im = blank()
        y0 = 2 if U else 0
        rect(im, 0, y0, 15, 15, g)
        if U: rect(im, 0, 2, 15, 2, OUT); rect(im, 0, 3, 15, 4, shade(g, 1.25))
        if D: rect(im, 0, 12, 15, 14, shade(g, 0.75)); rect(im, 0, 15, 15, 15, OUT)
        if L: rect(im, 0, y0, 0, 15, OUT); rect(im, 1, y0 + 1, 1, 14 if D else 15, shade(g, 1.12))
        if R: rect(im, 15, y0, 15, 15, OUT); rect(im, 14, y0 + 1, 14, 14 if D else 15, shade(g, 0.82))
        r = random.Random(x * 5 + y * 11 + 3)
        for _ in range(3):
            xx, yy = r.randrange(2, 12), r.randrange(5, 11)
            dots(im, [(xx, yy), (xx + 1, yy), (xx, yy + 1), (xx + 1, yy + 1)], flower if (xx + f) % 2 else shade(flower, 0.85))
            dots(im, [(xx + 2, yy + 2), (xx - 1, yy - 1)], shade(g, 0.7))
        return im
    return b


def b_fence(post, bolt):              # 전기 울타리
    def b(x, y, f, L, R):
        im = blank()
        for yy in (5, 9):
            rect(im, 0, yy, 15, yy, bolt if (f + yy) % 2 else shade(bolt, 0.7))
        zig = [(i, 7 + ((i + f * 2) % 4 in (0, 1)) * 1 - ((i + f * 2) % 4 == 3)) for i in range(16)]
        dots(im, zig, (255, 255, 255, 255))
        rect(im, 6, 1, 9, 14, OUT); rect(im, 7, 2, 8, 13, post); rect(im, 7, 2, 7, 13, shade(post, 1.3)); rect(im, 5, 14, 10, 15, OUT)
        for i, yy in enumerate((3, 6, 9, 12)):
            rect(im, 7, yy, 8, yy, (240, 200, 40, 255) if i % 2 == 0 else (40, 40, 40, 255))
        return im
    return b


def b_crystal(c):
    def b(x, y, f, L, R):
        im = blank()
        pts = [(7, 0), (8, 0)]
        for yy in range(1, 13):
            wdt = min(yy + 1, 5, 14 - yy)
            rect(im, 8 - wdt, yy, 7 + wdt, yy, c)
            dots(im, [(8 - wdt - 1, yy), (8 + wdt, yy)], OUT)
            rect(im, 8 - wdt, yy, 8 - wdt + 1, yy, shade(c, 1.35)); rect(im, 6 + wdt, yy, 7 + wdt, yy, shade(c, 0.7))
        dots(im, pts, OUT)
        rect(im, 3, 13, 12, 14, shade(c, 0.5)); rect(im, 3, 15, 12, 15, OUT)
        if (x + f) % 2:
            dots(im, [(6, 3), (5, 4), (6, 4), (7, 4), (6, 5)], (255, 255, 255, 255))
        return im
    return b


def b_block(stone, gold):             # 드래곤: 돌기둥 (금 테)
    def b(x, y, f, L, R):
        im = blank()
        rect(im, 1, 0, 14, 15, OUT); rect(im, 2, 1, 13, 14, stone); rect(im, 2, 1, 13, 2, shade(stone, 1.3)); rect(im, 2, 12, 13, 14, shade(stone, 0.7))
        rect(im, 2, 4, 13, 4, gold); rect(im, 2, 10, 13, 10, gold)
        rect(im, 6, 6, 9, 8, shade(stone, 0.6)); dots(im, [(7, 7), (8, 7)], (220, 60, 50, 255) if f == 0 else (255, 120, 90, 255))
        return im
    return b


GLYPH = {  # 9×9 타입 무늬
    'water': ['....#....', '....#....', '...###...', '..#####..', '.#######.', '.#######.', '.#######.', '..#####..', '...###...'],
    'fight': ['.........', '.##.##.#.', '.##.##.#.', '.#######.', '.#######.', '.#######.', '.#######.', '..#####..', '.........'],
    'ghost': ['..#####..', '.#######.', '##.###.##', '##.###.##', '#########', '#########', '#########', '#.##.##.#', '.........'],
    'fire': ['....#....', '...##....', '...###.#.', '.#.#####.', '.#######.', '#########', '###.#.###', '.##...##.', '..#####..'],
    'grass': ['......###', '....#####', '...######', '..######.', '.######..', '.#####...', '.###.....', '#........', '#........'],
    'electric': ['....###..', '...###...', '..###....', '.######..', '...###...', '..###....', '.###.....', '.##......', '.#.......'],
    'fairy': ['....#....', '....#....', '...###...', '#########', '.#######.', '..#####..', '..#####..', '.###.###.', '.#.....#.'],
    'dragon': ['#.......#', '##.....##', '###...###', '.#######.', '.##.#.##.', '..#####..', '..#.#.#..', '...###...', '....#....'],
}

# 타입: 바닥, 단상, 장애물, 벽 (윗면 · 앞면 · 띠), 강조색
THEMES = {
    'water': dict(floor=f_tile((196, 228, 240, 255), (150, 196, 222, 255), (236, 248, 255, 255)), dais=(120, 190, 230, 255), bar=b_pool((56, 132, 208, 255), (170, 220, 250, 255), (236, 244, 250, 255)),
                  top=(88, 120, 168, 255), face=(228, 240, 248, 255), band=(72, 150, 214, 255), acc=(72, 150, 214, 255), anim=True),
    'fight': dict(floor=f_wood((196, 148, 92, 255)), dais=(132, 168, 96, 255), bar=b_rail((150, 100, 60, 255), (190, 60, 50, 255)),
                  top=(92, 62, 44, 255), face=(238, 226, 196, 255), band=(110, 72, 48, 255), acc=(190, 60, 50, 255), anim=False),
    'ghost': dict(floor=f_stone((104, 92, 136, 255), 3), dais=(132, 80, 160, 255), bar=b_grave((150, 150, 168, 255)),
                  top=(44, 36, 64, 255), face=(78, 66, 106, 255), band=(120, 80, 170, 255), acc=(150, 110, 220, 255), anim=True),
    'fire': dict(floor=f_stone((122, 96, 92, 255), 4), dais=(180, 90, 60, 255), bar=b_lava((232, 96, 32, 255), (255, 190, 60, 255), (84, 60, 60, 255)),
                 top=(70, 44, 44, 255), face=(150, 80, 64, 255), band=(232, 120, 40, 255), acc=(232, 96, 32, 255), anim=True),
    'grass': dict(floor=f_grass((128, 196, 120, 255)), dais=(214, 190, 130, 255), bar=b_hedge((60, 140, 72, 255), (250, 150, 180, 255)),
                  top=(92, 110, 70, 255), face=(206, 226, 196, 255), band=(96, 160, 90, 255), acc=(80, 170, 90, 255), anim=True),
    'electric': dict(floor=f_metal((160, 166, 180, 255)), dais=(236, 204, 80, 255), bar=b_fence((120, 126, 140, 255), (250, 224, 80, 255)),
                     top=(66, 72, 90, 255), face=(124, 132, 150, 255), band=(240, 204, 60, 255), acc=(240, 204, 60, 255), anim=True),
    'fairy': dict(floor=f_diamond((250, 240, 236, 255), (244, 176, 204, 255), (224, 204, 214, 255)), dais=(250, 226, 150, 255), bar=b_crystal((236, 120, 190, 255)),
                  top=(214, 110, 150, 255), face=(250, 214, 226, 255), band=(250, 220, 120, 255), acc=(236, 120, 190, 255), anim=True),
    'dragon': dict(floor=f_stone((120, 140, 146, 255), 8), dais=(170, 50, 56, 255), bar=b_block((104, 112, 140, 255), (224, 184, 80, 255)),
                   top=(48, 56, 76, 255), face=(84, 96, 124, 255), band=(224, 184, 80, 255), acc=(110, 90, 220, 255), anim=True),
}
GYMS = [('gym1', 'water', '물'), ('gym2', 'fight', '격투'), ('gym3', 'ghost', '고스트'), ('gym4', 'fire', '불꽃'),
        ('gym5', 'grass', '풀'), ('gym6', 'electric', '전기'), ('gym7', 'fairy', '페어리'), ('gym8', 'dragon', '드래곤')]


def statue(acc):
    im = blank()
    st = (176, 180, 192, 255)
    rect(im, 2, 9, 13, 15, OUT); rect(im, 3, 10, 12, 14, st); rect(im, 3, 10, 12, 10, shade(st, 1.2)); rect(im, 3, 13, 12, 14, shade(st, 0.75))
    rect(im, 4, 1, 11, 8, OUT); rect(im, 5, 0, 10, 9, OUT); rect(im, 5, 1, 10, 8, st); rect(im, 5, 1, 10, 4, acc); rect(im, 5, 5, 10, 5, OUT)
    rect(im, 7, 4, 8, 6, OUT); dots(im, [(7, 5), (8, 5)], (255, 255, 255, 255)); dots(im, [(6, 2)], shade(acc, 1.4))
    return im


def pillar(acc, f):                   # 기둥 (둥근 돌기둥 + 타입 색 띠)
    im = blank(); st = (188, 192, 204, 255)
    rect(im, 3, 1, 12, 14, OUT); rect(im, 2, 12, 13, 15, OUT)
    rect(im, 4, 2, 11, 13, st); rect(im, 4, 2, 5, 13, shade(st, 1.2)); rect(im, 10, 2, 11, 13, shade(st, 0.72)); rect(im, 8, 2, 9, 13, shade(st, 0.9))
    rect(im, 4, 1, 11, 2, shade(st, 1.25)); rect(im, 3, 13, 12, 14, shade(st, 0.8)); rect(im, 3, 13, 4, 14, st)
    rect(im, 4, 5, 11, 6, acc); rect(im, 4, 5, 5, 6, shade(acc, 1.3)); rect(im, 10, 5, 11, 6, shade(acc, 0.7))
    if f: dots(im, [(6, 3), (6, 8)], (255, 255, 255, 255))
    return im


def render(theme, f):
    global LAYOUT
    LAYOUT = [r.replace('l', '=').replace('t', '.').replace('g', '.') for r in LAYOUTS[theme]]
    T = THEMES[theme]
    top, face, band, acc = T['top'], T['face'], T['band'], T['acc']
    im = Image.new('RGBA', (W * TS, H * TS), top)
    for yy in range(0, H * TS, 4):                          # 바깥 (벽 위): 가는 가로 결
        rect(im, 0, yy, W * TS - 1, yy, shade(top, 0.86))
    solid = lambda x, y: not (0 <= x < W and 0 <= y < H) or LAYOUT[y][x] in '#W'
    for y in range(H):
        for x in range(W):
            c = LAYOUT[y][x]; X, Y = x * TS, y * TS
            if c == '#':
                continue
            im.paste(T['floor'](x, y), (X, Y))
            if c == '=':
                d = blank(T['dais'])
                rect(d, 0, 0, 15, 0, shade(T['dais'], 1.2))
                if y == 3: rect(d, 0, 11, 15, 12, shade(T['dais'], 0.8)); rect(d, 0, 13, 15, 15, shade(T['dais'], 0.6)); rect(d, 0, 15, 15, 15, OUT)
                if x == CX - 1: rect(d, 0, 0, 0, 15, OUT); rect(d, 1, 0, 2, 15, shade(T['dais'], 0.75))
                if x == CX + 1: rect(d, 15, 0, 15, 15, OUT); rect(d, 13, 0, 14, 15, shade(T['dais'], 0.75))
                if y == 2 and x != CX: rect(d, 5, 4, 10, 9, shade(acc, 0.9)); rect(d, 6, 5, 9, 8, shade(acc, 1.25)); rect(d, 5, 4, 10, 4, OUT); rect(d, 5, 10, 10, 10, OUT); rect(d, 4, 5, 4, 9, OUT); rect(d, 11, 5, 11, 9, OUT)
                dots(d, [(4, 2), (11, 13 if y == 2 else 8)], shade(T['dais'], 1.15))
                im.paste(d, (X, Y))
            elif c == 'B':
                L = LAYOUT[y][x - 1] != 'B'; R = LAYOUT[y][x + 1] != 'B'
                im.alpha_composite(T['bar'](x, y, f, L, R), (X, Y))
            elif c == 'P':
                im.alpha_composite(pillar(acc, (x + f) % 2), (X, Y))
            elif c == 'W':
                tp = shade(top, 1.22)
                wt = blank(tp)
                up = LAYOUT[y - 1][x] == 'W'; dn = LAYOUT[y + 1][x] == 'W'; lf = LAYOUT[y][x - 1] == 'W'; rt = LAYOUT[y][x + 1] == 'W'
                if (x + y) % 2: dots(wt, [(4, 3), (11, 4)], shade(tp, 1.1))
                else: dots(wt, [(7, 2), (12, 5)], shade(tp, 0.9))
                if not up: rect(wt, 0, 0, 15, 0, OUT); rect(wt, 0, 1, 15, 1, shade(tp, 1.3))
                if not lf: rect(wt, 0, 0, 0, 15, OUT); rect(wt, 1, 1 if not up else 0, 1, 15, shade(tp, 1.18))
                if not rt: rect(wt, 15, 0, 15, 15, OUT); rect(wt, 14, 1 if not up else 0, 14, 15, shade(tp, 0.82))
                if not dn:                                   # 앞면 (아래 9px): 벽 색 + 띠 + 벽돌 줄
                    rect(wt, 0, 6, 15, 6, shade(tp, 0.7))
                    rect(wt, 0, 7, 15, 15, face); rect(wt, 0, 7, 15, 7, shade(face, 1.12)); rect(wt, 0, 9, 15, 10, band); rect(wt, 0, 11, 15, 11, shade(band, 0.7))
                    rect(wt, 0, 13, 15, 14, shade(face, 0.7)); rect(wt, 0, 15, 15, 15, OUT)
                    dots(wt, [((x * 5) % 8 + 2, 12), ((x * 5) % 8 + 10, 12)], shade(face, 0.8))
                    if not lf: rect(wt, 0, 6, 0, 15, OUT); rect(wt, 1, 7, 1, 14, shade(face, 1.1))
                    if not rt: rect(wt, 15, 6, 15, 15, OUT); rect(wt, 14, 7, 14, 14, shade(face, 0.75))
                im.paste(wt, (X, Y))
            elif c == 'O':
                im.alpha_composite(statue(acc), (X, Y))
            elif c == 'M':
                m = blank((150, 40, 44, 255)); rect(m, 1, 0, 14, 14, (214, 76, 70, 255)); rect(m, 3, 2, 12, 12, (236, 120, 100, 255))
                for i in range(3, 13, 3): dots(m, [(i, 4), (i + 1, 7), (i, 10)], (250, 190, 160, 255))
                im.paste(m, (X, Y))
    # 융단: 발판 → 석상 사이 (2칸) · 단상 앞 3칸
    for (x, y) in [(CX, H - 2), (CX - 1, 4), (CX, 4), (CX + 1, 4)]:
        X, Y = x * TS, y * TS
        rect(im, X, Y, X + 15, Y + 15, shade(acc, 0.9)); rect(im, X + 2, Y + (0 if y != 4 else 2), X + 13, Y + 13 if y == 4 else Y + 15, shade(acc, 1.15))
        if y == 4: rect(im, X, Y + 15, X + 15, Y + 15, shade(acc, 0.6))
        dots(im, [(X + 7, Y + 7), (X + 8, Y + 8)], shade(acc, 1.4))
    # 그림자: 벽 · 기둥 바로 아래 바닥 (3px) · 벽 오른쪽 바닥 (2px)
    sh = Image.new('RGBA', (W * TS, H * TS), (0, 0, 0, 0)); sp = sh.load()
    for y in range(2, H):
        for x in range(1, W - 1):
            if LAYOUT[y][x] not in '.M':
                continue
            if LAYOUT[y - 1][x] in '#WP':
                for yy in range(3):
                    for xx in range(16): sp[x * TS + xx, y * TS + yy] = (10, 8, 30, 70 - yy * 18)
            if LAYOUT[y][x - 1] in '#W':
                for xx in range(2):
                    for yy in range(16):
                        if sp[x * TS + xx, y * TS + yy][3] == 0: sp[x * TS + xx, y * TS + yy] = (10, 8, 30, 44 - xx * 16)
    im.alpha_composite(sh)
    # 뒷벽 앞면 (1번 줄) — 띠 · 벽돌 줄 · 타입 깃발
    for x in range(1, W - 1):
        X = x * TS
        rect(im, X, TS, X + 15, 2 * TS - 1, face)
        rect(im, X, TS, X + 15, TS + 1, shade(face, 1.12)); rect(im, X, TS + 4, X + 15, TS + 6, band); rect(im, X, TS + 7, X + 15, TS + 7, shade(band, 0.7))
        rect(im, X, 2 * TS - 2, X + 15, 2 * TS - 1, shade(face, 0.62))
        rect(im, X + (7 if x % 2 == 0 else 15), TS + 8, X + (7 if x % 2 == 0 else 15), 2 * TS - 3, shade(face, 0.82))
        rect(im, X, TS + 11, X + 15, TS + 11, shade(face, 0.88))
    # 벽 안쪽 선 — 바닥과 맞닿는 곳이 또렷하게
    hi = shade(top, 1.4)
    rect(im, TS - 2, TS - 2, (W - 1) * TS + 1, TS - 1, hi); rect(im, TS - 3, TS - 3, (W - 1) * TS + 2, TS - 3, OUT)
    rect(im, TS - 2, TS, TS - 1, (H - 1) * TS + 1, hi); rect(im, (W - 1) * TS, TS, (W - 1) * TS + 1, (H - 1) * TS + 1, hi)
    rect(im, TS - 3, TS - 3, TS - 3, (H - 1) * TS + 2, OUT); rect(im, (W - 1) * TS + 2, TS - 3, (W - 1) * TS + 2, (H - 1) * TS + 2, OUT)
    rect(im, TS - 2, (H - 1) * TS, CX * TS - 1, (H - 1) * TS + 1, hi); rect(im, (CX + 1) * TS, (H - 1) * TS, (W - 1) * TS + 1, (H - 1) * TS + 1, hi)
    rect(im, TS - 3, (H - 1) * TS + 2, CX * TS - 3, (H - 1) * TS + 2, OUT); rect(im, (CX + 1) * TS + 2, (H - 1) * TS + 2, (W - 1) * TS + 2, (H - 1) * TS + 2, OUT)
    rect(im, CX * TS - 2, (H - 1) * TS, CX * TS - 1, H * TS - 1, hi); rect(im, (CX + 1) * TS, (H - 1) * TS, (CX + 1) * TS + 1, H * TS - 1, hi)
    # 타입 깃발 (가운데 · 벽 두 줄에 걸침)
    bx, by = CX * TS - 1, 4
    rect(im, bx, by, bx + 17, by + 23, OUT); rect(im, bx + 1, by + 1, bx + 16, by + 22, acc); rect(im, bx + 1, by + 1, bx + 16, by + 2, shade(acc, 1.3)); rect(im, bx + 1, by + 19, bx + 16, by + 22, shade(acc, 0.7))
    rect(im, bx + 1, by + 1, bx + 1, by + 22, shade(acc, 1.2)); rect(im, bx + 16, by + 1, bx + 16, by + 22, shade(acc, 0.8))
    g = GLYPH[theme]
    for gy, row in enumerate(g):
        for gx, ch in enumerate(row):
            if ch == '#':
                dots(im, [(bx + 5 + gx, by + 7 + gy)], (255, 255, 255, 255)); dots(im, [(bx + 5 + gx, by + 8 + gy)], shade(acc, 0.62)) if gy == len(g) - 1 or g[gy + 1][gx] != '#' else None
    # 벽 장식: 횃불 / 창 / 표시등 / 족자 (좌우 대칭)
    for x in (2, 4, 6, 10, 12, 14):
        X = x * TS + 4; Y = TS + 8
        if theme in ('fire', 'ghost', 'dragon'):
            rect(im, X + 2, Y + 2, X + 5, Y + 2, (60, 50, 44, 255)); rect(im, X + 3, Y + 3, X + 4, Y + 5, (110, 86, 60, 255))
            fl = (255, 200, 60, 255) if theme != 'ghost' else (170, 140, 255, 255)
            dots(im, [(X + 3, Y), (X + 4, Y), (X + 3, Y + 1), (X + 4, Y + 1), (X + 3 + f, Y - 1), (X + 2, Y + 1), (X + 5, Y + 1)], fl); dots(im, [(X + 3 + (1 - f), Y)], (255, 250, 220, 255))
        elif theme in ('water', 'grass', 'fairy'):
            rect(im, X - 1, Y - 1, X + 8, Y + 5, OUT); rect(im, X, Y, X + 7, Y + 4, (170, 216, 240, 255) if theme != 'fairy' else (255, 232, 170, 255))
            rect(im, X + 3, Y, X + 4, Y + 4, OUT); rect(im, X, Y, X + 2, Y, (240, 250, 255, 255)); dots(im, [(X + 1, Y + 1), (X + 5, Y)], (255, 255, 255, 255))
        elif theme == 'electric':
            rect(im, X + 1, Y, X + 6, Y + 4, OUT); rect(im, X + 2, Y + 1, X + 5, Y + 3, (120, 250, 140, 255) if (x // 2 + f) % 2 else (250, 90, 80, 255)); dots(im, [(X + 2, Y + 1)], (255, 255, 255, 255))
        else:
            rect(im, X + 2, Y - 1, X + 5, Y + 5, OUT); rect(im, X + 3, Y, X + 4, Y + 4, (250, 244, 224, 255)); dots(im, [(X + 3, Y + 1), (X + 4, Y + 3)], (60, 50, 50, 255))
    return im


def rows(theme):
    return [''.join('X' if c in '#BOWP' else 'M' if c == 'M' else '.' for c in r) for r in LAYOUTS[theme]]


def spots(theme):
    """자리 (관장 · 트레이너 3 · 안내원 · 들어오는 칸) + 길 확인: 사람을 막힌 칸으로 쳐도 발판에서 모든 바닥에 닿아야 함."""
    L = LAYOUTS[theme]; pts = {}; ts = []
    for y, r in enumerate(L):
        assert len(r) == W, (theme, y, r)
        for x, c in enumerate(r):
            if c == 'l': pts['leader'] = [x, y]
            elif c == 'g': pts['guide'] = [x, y]
            elif c == 't': ts.append([x, y])
    assert len(L) == H and len(ts) == 3 and 'leader' in pts and 'guide' in pts, theme
    pts['trainer'], pts['trainer2'], pts['trainer3'] = sorted(ts, key=lambda p: -p[1])       # 아래쪽 (입구 쪽) 부터
    block = {tuple(v) for v in pts.values()}
    seen = {(CX, H - 1)}; q = [(CX, H - 1)]
    while q:
        x, y = q.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n in seen or not (0 <= n[0] < W and 0 <= n[1] < H) or L[n[1]][n[0]] in '#BOWP' or n in block:
                continue
            seen.add(n); q.append(n)
    lx, ly = pts['leader']
    assert (lx, ly + 1) in seen, (theme, 'leader unreachable')
    for k, (x, y) in pts.items():
        assert any((x + dx, y + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))), (theme, k)
    pts['entry'] = [CX, H - 2]
    return pts


def build(outdir):
    res = {}
    for (gid, theme, tname) in GYMS:
        for f in (0, 1):
            render(theme, f).convert('RGB').save(os.path.join(outdir, f'{gid}-{f}.png'), optimize=True)
        res[gid + 'In'] = {'name': f'합스 시티 · {tname} 체육관', 'kind': 'gym', 'zone': None, 'art': gid, 'indoor': True, 'rows': rows(theme),
                           'warps': {f'{CX},{H - 1}': 'out'}, 'doors': {}, 'signs': {}, 'pts': spots(theme)}
    return res


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for k in (0, 1):
        sheet = Image.new('RGB', (4 * (W * TS + 8), H * TS + 8), (255, 0, 255))
        for i, (gid, theme, _) in enumerate(GYMS[k * 4:k * 4 + 4]):
            sheet.paste(render(theme, 0).convert('RGB'), (i * (W * TS + 8) + 4, 4))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
        sheet.save(os.path.join(root, '.work', 'r70', f'gyms{k}.png'))
    print('wrote gyms0.png gyms1.png')
