# city_assets v1 (2026-12-20) — 합스 시티 그림 조각 모으기 (tools/build_city.py 가 씀)
#   · 친구들과 직접 찍은 도트 원본 (art/city-src/n22 · n23_* · n24 · n25.png) → 체육관 돔 · 센터 · 집 · 학교 · 사람 19명 · 풀 · 돌길
#   · 도시 전체 그림 2장 (cityA_n · cityB_n.png, 16px 칸으로 줄인 것) → 나머지 건물 · 소품을 잘라 색을 정리하고 배경을 뺌
# 돌려줌: tiles (이름 → 16×16 RGBA), sprites (이름 → RGBA)
import os
from collections import deque
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'art', 'city-src')


def load(name):
    return Image.open(os.path.join(SRC, name)).convert('RGB')


def rgba(arr_rgb, alpha):
    out = np.zeros(arr_rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = arr_rgb
    out[..., 3] = np.where(alpha, 255, 0)
    return Image.fromarray(out, 'RGBA')


def trim(im):
    bb = im.getchannel('A').getbbox()
    return im.crop(bb) if bb else im


def flood_bg(is_bg):
    """테두리에서 이어진 배경 픽셀 (4방향) → True."""
    h, w = is_bg.shape
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and is_bg[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; q.append((nx, ny))
    return seen


def cut_exact(im, box, bg_colors, keep_inside=True):
    """도트 원본에서 잘라 배경색 (정확히 같은 색) 을 테두리부터 지움."""
    a = np.asarray(im.crop(box)).astype(int)
    is_bg = np.zeros(a.shape[:2], bool)
    for c in bg_colors:
        is_bg |= (a == c).all(axis=2)
    bgm = flood_bg(is_bg) if keep_inside else is_bg
    return trim(rgba(a.astype(np.uint8), ~bgm))


# ── 도시 전체 그림에서 자르기 ──
def soft_classes(a):
    R, G, B = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    water = (B > 170) & (R < 90) & (B - G > 40)
    grass = (G > 165) & (R < 140) & (B >= 80) & (B < 190) & (G - B > 30)
    path = (abs(R - G) < 28) & (B >= G - 8) & (R > 165) & (B > 190)
    sand = (R > 205) & (G > 190) & (B > 110) & (B < 205) & (R - B > 28)
    return {'water': water, 'grass': grass, 'path': path, 'sand': sand}


def cut_soft(im, tbox, bg=('grass',), colors=20, flood=True, extra_bg=None, keep=1):
    """tbox = 칸 좌표 (x0, y0, x1, y1). 배경 종류를 테두리부터 지우고 색 수를 줄여 또렷하게."""
    x0, y0, x1, y1 = [int(round(v * 16)) for v in tbox]
    crop = im.crop((x0, y0, x1, y1))
    a = np.asarray(crop)
    cls = soft_classes(a)
    is_bg = np.zeros(a.shape[:2], bool)
    for k in bg:
        is_bg |= cls[k]
    if extra_bg is not None:
        is_bg |= extra_bg(a)
    bgm = flood_bg(is_bg) if flood else is_bg
    # 배경 가장자리의 번진 1px (배경색과 섞인 픽셀) 도 지움: 배경에 닿았고 배경색에 가까운 픽셀
    q = crop.quantize(colors, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    qa = np.asarray(q).copy()
    alpha = ~bgm
    # 가장자리 번짐: 투명 옆에 있고 배경과 비슷한 (어두운 테두리가 아닌) 픽셀을 두 번 벗김
    R, G, B = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    soft = np.zeros(alpha.shape, bool)
    if 'grass' in bg:
        soft |= (G > R + 30) & (G > B + 8) & (G > 120)
    if 'sand' in bg:
        soft |= (R > 190) & (G > 180) & (B > 120) & (R - B > 20) & (R - B < 110)
    if 'path' in bg:
        soft |= (abs(R - G) < 22) & (R > 185) & (B > 195)
    if 'water' in bg:
        soft |= (B > 150) & (R < 110) & (B - R > 70)
    for _ in range(2):
        nb = np.zeros(alpha.shape, bool)
        nb[1:] |= ~alpha[:-1]; nb[:-1] |= ~alpha[1:]; nb[:, 1:] |= ~alpha[:, :-1]; nb[:, :-1] |= ~alpha[:, 1:]
        nb[0] = nb[-1] = True; nb[:, 0] = nb[:, -1] = True
        alpha &= ~(nb & soft)
    # 외톨이 픽셀 정리: 4 이웃 어느 것과도 색이 다르면 가장 많은 이웃 색으로
    h, w = alpha.shape
    out = qa.copy()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not alpha[y, x]:
                continue
            c = tuple(qa[y, x])
            nb = [tuple(qa[y + dy, x + dx]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if alpha[y + dy, x + dx]]
            if len(nb) >= 3 and c not in nb:
                out[y, x] = max(set(nb), key=nb.count)
    return strip_lines(main_part(trim(rgba(out, alpha)), keep))


def strip_lines(im):
    """가장자리에 딸려 온 가는 세로선 (옆 가로등 · 울타리 조각) 을 떼어 냄: 가장자리 6px 안에 거의 빈 세로줄이 있으면 그 바깥을 지움."""
    a = np.asarray(im).copy()
    op = (a[..., 3] > 0)
    h, w = op.shape
    frac = op.sum(0) / h
    for side in (0, 1):
        cols = list(range(0, 7)) if side == 0 else list(range(w - 1, w - 8, -1))
        seen = False
        for i in cols:
            if frac[i] >= 0.08:
                seen = True
            elif seen:
                if side == 0:
                    a[:, :i + 1, 3] = 0
                else:
                    a[:, i:, 3] = 0
                break
    return trim(Image.fromarray(a, 'RGBA'))


def school_clean(n22):
    """학교 원본 (240×160) 에서 문 앞에 그려져 있던 캐릭터만 지움 (왼쪽 바닥을 거울처럼 복사) — 나머지는 픽셀 그대로."""
    im = n22.convert('RGBA').copy()
    px = im.load()
    for y in range(64, 90):
        for x in range(112, 129):
            if y <= 69:
                c = px[111, y]
                if 119 <= x <= 121 and y <= 68:
                    c = px[x, 62]
            elif y <= 85:
                c = px[105 + ((x - 105) % 8), y]         # 기둥 사이 바닥 무늬 (가로 8px 주기) — 거울 복사는 기둥까지 따라와서 안 씀
            else:
                c = px[114, y] if 115 <= x <= 126 and y == 86 else px[x, y]
            px[x, y] = c
    return im


def stall_full(roof):
    """시장 천막: 도시 그림의 파란 지붕 + 직접 찍은 기둥 · 나무 판매대 (원본 판매대는 번져서 못 씀)."""
    w, h = roof.size
    im = Image.new('RGBA', (w, h + 14))
    px = im.load()
    OUT, WD, WL, WS, PO = (58, 48, 66, 255), (176, 124, 72, 255), (206, 156, 98, 255), (138, 92, 58, 255), (222, 219, 198, 255)
    for y in range(h - 6, h + 13):                      # 기둥 2
        for x0 in (4, w - 8):
            for x in range(x0, x0 + 4):
                px[x, y] = OUT if x in (x0, x0 + 3) else PO
    for y in range(h + 1, h + 13):                      # 판매대
        for x in range(8, w - 8):
            edge = x in (8, w - 9) or y in (h + 1, h + 12)
            px[x, y] = OUT if edge else WL if y < h + 5 else WS if y == h + 5 else WD
    for x in range(14, w - 12, 9):                      # 판자 이음
        for y in range(h + 6, h + 12):
            px[x, y] = WS
    im.alpha_composite(roof, (0, 0))
    return im


def soft_sprite(full, box, maskfn, colors=10, scale=16 / 25.56, keep=1, fill=True):
    """번진 원본 (25.56px = 한 칸) 에서 물체 하나를 게임 크기 (16px = 한 칸) 도트로: 마스크 → 면적 평균 축소 → 색 줄이기 → 또렷한 가장자리."""
    from scipy import ndimage as ndi
    a = np.asarray(full.crop(box).convert('RGB')).astype(int)
    m = maskfn(a[..., 0], a[..., 1], a[..., 2])
    lab, n = ndi.label(m)
    if n > 1:
        sz = ndi.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, np.argsort(sz)[::-1][:keep] + 1)
    if fill:
        m = ndi.binary_fill_holes(m)
    ys, xs = np.where(m)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    al = m.astype(float)[..., None]
    pm = np.dstack([a * al, al * 255]).astype(np.uint8)
    sm = np.asarray(Image.fromarray(pm, 'RGBA').resize((nw, nh), Image.BOX)).astype(float)
    al2 = sm[..., 3] / 255
    rgb = np.where(al2[..., None] > 0, sm[..., :3] / np.maximum(al2[..., None], 1e-3), 0).clip(0, 255).astype(np.uint8)
    q = np.asarray(Image.fromarray(rgb, 'RGB').quantize(colors, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB'))
    out = np.dstack([q, np.where(al2 > 0.5, 255, 0)]).astype(np.uint8)
    return trim(Image.fromarray(out, 'RGBA'))


WAVE = ['................', '...####.........', '..#....##.......', '..#......#......', '..#.......#.....', '...#......#.....', '....#.....#.....', '.....##...#.....',
        '.......####.....', '...........#....', '............#...', '.............#..', '..............#.', '...............#', '#...............', '.#..............']
SEA, SEA_HI, SEA_SH = (9, 123, 247, 255), (60, 149, 244, 255), (4, 89, 200, 255)
BANK = [(18, 157, 52, 255), (145, 99, 84, 255), (145, 99, 84, 255), (103, 69, 87, 255), (69, 52, 91, 255)]   # 뭍 → 물: 풀 끝 · 흙벽 밝음 2 · 중간 · 어두운 선


def water_tile(f):
    """원본 바다 무늬 (잎 모양 잔물결이 대각선으로 이어짐) 를 16×16 이어붙임 타일로 다시 찍음. f = 0/1 (1px 흐름)."""
    im = Image.new('RGBA', (16, 16), SEA); px = im.load()
    for y in range(16):
        for x in range(16):
            if WAVE[y][(x - f) % 16] == '#':
                px[x, y] = SEA_HI
    return im


def fence_tiles(n25):
    """직접 찍은 울타리 (n25): 가로 16px 조각 (기둥 2개) · 세로 기둥 조각."""
    hz = cut_exact(n25, (88, 8, 104, 24), [(112, 192, 160), (160, 208, 192), (64, 176, 128)])
    full = Image.new('RGBA', (16, 16)); full.alpha_composite(hz, (0, 16 - hz.height) if hz.height < 16 else (0, 0))
    return n25.crop((88, 8, 104, 24)).convert('RGBA'), n25.crop((128, 0, 136, 8)).convert('RGBA')


def gather():
    n25, n22 = load('n25.png'), load('n22.png')
    house, center, row = load('n23_house.png'), load('n23_center.png'), load('n23_row.png')
    A, B = [load(n).resize(sz, Image.BOX) for n, sz in (('cityA.png', (656, 960)), ('cityB.png', (640, 960)))]
    G25 = [(112, 192, 160), (160, 208, 192), (64, 176, 128)]            # 풀 3색
    P25 = [(224, 224, 232), (200, 200, 216)]                            # 돌길 2색
    tiles, sp = {}, {}

    # 풀 · 돌길 타일 (n25 는 칸 눈금이 8px 밀려 있음)
    def t25(x, y):
        return n25.crop((x, y, x + 16, y + 16)).convert('RGBA')
    tiles['grass0'] = t25(120, 152); tiles['grass1'] = t25(136, 168); tiles['grass2'] = t25(104, 168)
    tiles['pC'] = t25(40, 104)
    tiles['pNW'] = t25(8, 88); tiles['pN'] = t25(40, 88); tiles['pW'] = t25(8, 104); tiles['pSW'] = t25(8, 120)
    tiles['pS'] = t25(88, 120); tiles['pInSW'] = t25(24, 120); tiles['pInSE'] = t25(56, 120)
    flipx = lambda im: im.transpose(Image.FLIP_LEFT_RIGHT)
    flipy = lambda im: im.transpose(Image.FLIP_TOP_BOTTOM)
    tiles['pNE'] = flipx(tiles['pNW']); tiles['pE'] = flipx(tiles['pW']); tiles['pSE'] = flipx(tiles['pSW'])
    tiles['pInNW'] = flipy(tiles['pInSW']); tiles['pInNE'] = flipy(tiles['pInSE'])

    # 도트 원본 조각
    sp['gym'] = main_part(cut_exact(n25, (6, 9, 90, 88), G25 + P25))     # 돔 전체 (윗단 지붕까지 · 80×79)
    sp['bush'] = cut_exact(n25, (89, 41, 103, 55), G25)
    sp['sign'] = cut_exact(n25, (8, 184, 24, 200), G25 + P25)
    sp['pfence'] = cut_exact(n25, (88, 0, 136, 23), G25)
    GH = [(107, 192, 156)]
    sp['house'] = main_part(cut_exact(house, (3, 0, 72, 75), _bgset(house)))
    sp['center'] = main_part(cut_exact(center, (0, 0, 74, 72), _bgset(center)))
    sp['houseS'] = main_part(cut_exact(row, (0, 0, 66, 73), _bgset(row)))
    sp['houseW'] = main_part(cut_exact(row, (64, 0, 164, 73), _bgset(row)))
    sp['school_raw'] = n22.convert('RGBA')
    sp['school'] = school_clean(n22)
    # 사람 19명 (16px 간격)
    n24 = load('n24.png')
    bgp = n24.getpixel((0, 0))
    for i in range(19):
        sp[f'npc{i}'] = cut_exact(n24, (i * 16, 0, i * 16 + 16, 24), [bgp])

    # 도시 그림 B (항구 마을)
    sp['hall'] = cut_soft(B, (24.8, 6.25, 32.0, 12.2), ('grass', 'path'), 24)
    sp['greenhouse'] = cut_soft(B, (1.9, 21.3, 7.3, 26.6), ('grass', 'path'), 20)
    sp['mart'] = cut_soft(B, (11.6, 22.3, 16.3, 26.4), ('grass', 'path'), 20)
    sp['teal'] = cut_soft(B, (27.6, 21.3, 34.4, 27.0), ('grass', 'path'), 20)
    sp['warehouse'] = cut_soft(B, (23.8, 31.0, 32.2, 38.7), ('grass', 'path', 'water'), 16)
    sp['boat'] = cut_soft(B, (20.8, 33.8, 24.3, 36.5), ('grass',), 14)
    sp['sail'] = cut_soft(B, (33.0, 34.6, 36.8, 37.9), ('water',), 16)
    sp['statue'] = cut_soft(B, (31.6, 50.3, 34.4, 54.2), ('grass', 'path'), 12, keep=4)
    sp['stall'] = stall_full(cut_soft(B, (2.2, 40.0, 6.6, 42.2), ('path',), 14))
    sp['awning'] = cut_soft(B, (8.3, 29.2, 12.8, 32.5), ('grass', 'path'), 14, extra_bg=lambda a: (abs(a[..., 0].astype(int) - a[..., 1]) < 30) & (a[..., 2] > 150) & (a[..., 0] > 140))
    sp['bkO'] = cut_soft(B, (6.9, 39.9, 8.1, 41.2), ('path',), 10)
    sp['bkG'] = cut_soft(B, (2.9, 42.4, 4.1, 43.6), ('path',), 10)
    sp['bkF'] = cut_soft(B, (7.9, 40.0, 9.1, 41.2), ('path',), 12)
    sp['crate'] = cut_soft(B, (6.9, 41.3, 8.1, 42.6), ('path',), 8)
    sp['searock'] = cut_soft(B, (37.6, 13.8, 39.6, 15.9), ('water',), 10)
    sp['yflower'] = cut_soft(B, (14.9, 31.1, 16.2, 32.3), ('grass',), 8)
    # 도시 그림 A (시가지)
    sp['grand'] = cut_soft(A, (7.1, 6.8, 17.3, 15.9), ('grass', 'sand'), 24)
    sp['gymA'] = cut_soft(A, (24.3, 14.6, 30.2, 20.0), ('sand',), 20)
    sp['grey'] = cut_soft(A, (31.0, 14.6, 36.2, 20.0), ('sand',), 16)
    sp['tanbig'] = cut_soft(A, (8.8, 24.6, 18.2, 31.0), ('sand',), 16)
    sp['tansmall'] = cut_soft(A, (7.05, 33.3, 12.3, 39.0), ('sand',), 16)
    sp['greybig'] = cut_soft(A, (3.05, 42.5, 10.5, 52.0), ('sand',), 16)
    sp['greytall'] = cut_soft(A, (31.0, 38.8, 35.8, 47.3), ('sand',), 16)
    sp['fountain'] = cut_soft(A, (26.8, 37.3, 30.3, 40.8), ('sand',), 14)
    sp['lamp'] = cut_soft(A, (22.0, 14.7, 23.4, 17.2), ('sand', 'path'), 10)
    sp['ifence'] = cut_soft(A, (24.0, 6.9, 37.2, 8.3), ('sand', 'grass'), 8)
    # ── 원본에서 딴 자연물: 나무 · 바다 바위 (번진 원본 → 게임 크기 도트) · 물 타일 · 울타리 (직접 찍은 도트) ──
    FB = load('cityB.png')
    sp['tree'] = soft_sprite(FB, (384, 0, 420, 62), lambda R, G, Bc: (Bc < 95) | ((R > G - 10) & (R > 120)), colors=12)
    sp['searock'] = soft_sprite(FB, (972, 350, 1023, 404), lambda R, G, Bc: R > 85, colors=10)
    tiles['water0'], tiles['water1'] = water_tile(0), water_tile(1)
    key = lambda im: Image.fromarray(np.dstack([np.asarray(im.convert('RGB')), np.where(np.isin(np.asarray(im.convert('RGB')).astype(int) @ np.array([65536, 256, 1]), [c[0] * 65536 + c[1] * 256 + c[2] for c in G25]), 0, 255)]).astype(np.uint8), 'RGBA')
    tiles['fenceH'] = key(n25.crop((88, 8, 104, 24)))
    seg = key(n25.crop((128, 1, 137, 9)))                                 # 세로 기둥 8px (흰 머리 + 몸통) — 두 번 쌓아 16px
    fv = Image.new('RGBA', (16, 16)); fv.alpha_composite(seg, (4, 0)); fv.alpha_composite(seg, (4, 8))
    tiles['fenceV'] = fv
    from city_draw import redraw            # 번진 원본에서 따온 건물 · 소품 → 도트로 새로 찍은 것으로 (tools/city_draw.py)
    redraw(sp)
    return tiles, sp


def _bgset(im):
    """집 · 센터 원본의 배경색 = 그림 안의 초록 계열 색 모두 (건물에는 초록이 없음)."""
    cols = set()
    for _, c in im.getcolors(100000):
        r, g, b = c[:3]
        if g > r + 25 and g > b + 10:
            cols.add((r, g, b))
    cols |= {(224, 224, 232), (200, 200, 216), (255, 255, 255)}
    return list(cols)


def main_part(im, keep=1):
    """가장 큰 덩어리 (8방향) 만 남김 — 옆 건물 · 울타리 조각이 딸려 오지 않게."""
    from scipy import ndimage as ndi
    a = np.asarray(im).copy()
    lab, n = ndi.label(a[..., 3] > 0, structure=np.ones((3, 3)))
    if n <= 1:
        return im
    sizes = ndi.sum(a[..., 3] > 0, lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1][:keep] + 1
    a[..., 3] = np.where(np.isin(lab, order), 255, 0)
    return trim(Image.fromarray(a, 'RGBA'))


if __name__ == '__main__':
    tiles, sp = gather()
    names = list(sp)
    W = 900
    x = y = 4; rowh = 0
    sheet = Image.new('RGBA', (W, 900), (255, 0, 255, 255))
    for n in names:
        im = sp[n]
        if n == 'school_raw':
            continue
        if x + im.width + 4 > W // 2:
            x = 4; y += rowh + 6; rowh = 0
        sheet.paste(im, (x, y), im)
        print(n, im.size)
        x += im.width + 6; rowh = max(rowh, im.height)
    y += rowh + 6; x = 4
    for n, im in tiles.items():
        sheet.paste(im, (x, y)); x += 18
    sheet = sheet.crop((0, 0, W // 2, y + 20))
    out = os.path.join(ROOT, '.work', 'r70', 'assets.png')
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(out)
    print('wrote', out, sheet.size)
