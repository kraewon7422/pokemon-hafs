# build_rooms v3 (2026-12-23) — v2 = .work/old/build_rooms_v2.py. v3: 사람은 원래 자리 그대로 (옮기면 덜 오려진 머리 · 팔이 바닥에 남음), 카운터 앞판 = 한 칸 꽉 (vrep), 유리 탁자 테두리 안 건드림
# build_rooms v2 (2026-12-23) — v1 = .work/old/build_rooms_v1.py. v2: 'ops' 로 그림을 16px 칸에 맞춤 (줄 끼워 넣기 · 물건 옮기기 · 계단 · 발판 늘리기)
# build_rooms v1 (2026-12-23) — 합스 시티 건물 안: 주인공 집 1층 · 2층 + 포켓몬센터 (걸어 다니는 그림 · 칸 · 사람)
#   그림 = 직접 준비한 art/home-src/home1.png (1층) · home2.png (2층) · center.png (포켓몬센터). 커밋하지 않는 원본.
#   원본의 '도트 한 칸' (약 9.7 · 12.35 · 10.4 px) 마다 가운데를 골라 (중앙값) 1px 로 → 흐림 없이 또렷한 도트. 한 칸 = 16px.
#   사람 (엄마 · 동생 · 간호사 · 손님 4명) 은 그림에서 오려 web/img/city/rooms-npcs.png 에 따로 모으고, 원래 자리는 옆 무늬로 메움.
#     오려 내는 법: 같은 무늬가 있는 다른 자리 (옆으로 밀기 · 좌우 뒤집기) 를 '빈 배경' 으로 삼고, 그것과 다른 칸 = 사람.
#   주인공 집 = 항구 마을 house1 (포켓몬센터 왼쪽 보라 지붕) — 지붕 색만 1:1 로 테라코타로 바꿈 (cityHarbor-0/-1/-over.png, 몇 번 돌려도 같음).
#   나오는 것: web/img/city/home1-0/-1.png · home2-0/-1.png · center-0/-1.png · rooms-npcs.png · web/js/safari-rooms.js
#   실행: python tools/build_rooms.py   (--preview: .work/r79/ 에 칸 격자를 그린 4배 확인용 그림)
import colorsys, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'art', 'home-src')
OUT = os.path.join(ROOT, 'web', 'img', 'city')
TS = 16

# 칸 글자: X 못 감 · . 바닥. warps = 밟으면 옮겨 가는 칸 (safari-maps.js 가 어디로 갈지 정함). signs = A 로 살펴보는 곳.
ROOMS = {
    'home1': {
        'name': '주인공의 집 1층', 'src': 'home1.png', 'p': 9.7, 'bx': 200.5 - 9.7 * 14, 'by': 605 - 9.7 * 51, 'w': 12, 'h': 10,
        'rows': [
            'XXXXXXXXXXXX',
            'XXXXXXXXXXXX',
            'XXXXXX....XX',     # (6,2)(7,2) 벽 사이 움푹한 바닥 · (8,2)(9,2) 계단 (2층)
            '...........X',
            '...XXX.....X',     # 하얀 장 + 텔레비전
            '....XX.....X',     # (3,5) 동생
            '...XXXX....X',     # 의자 · 식탁 · 의자
            '...XXXX....X',     # (3,7) 엄마 (의자에 앉음)
            '...........X',
            '...........X',     # (1,9)(2,9) 주황 발판 = 바깥 (바닥 8줄을 끼워 발판이 이 줄에 딱 맞음)
        ],
        # 계단 (133~157px + 오른쪽 그림자) → 128~162 (계단 = 두 칸 128~160, 2px 그림자) · 발판 지우고 아래에 바닥 8줄 → 발판 32×16 을 (1~2, 9) 에
        'ops': [('hstretch', (133, 26, 159, 51), (144, 148), 128, 34, 166),
                ('grab', 'mat', (17, 139, 38, 152)), ('erase', (15, 137, 40, 153)),
                ('insert', 144, 136, 144), ('put', 'mat', (16, 144, 48, 160))],
        'fill': [(0, -8), (0, -16), (0, 8), (0, -24), (-8, 0), (8, 0)],
        'pal': [(40, 140, 120, 150), (130, 56, 176, 96)],
        'warps': {'8,2': 'up', '9,2': 'up', '1,9': 'out', '2,9': 'out'},
        'pts': {'entry': [1, 8], 'stairs': [8, 3]},
        'signs': {'1,2': 'fridge', '2,2': 'sink', '3,2': 'stove', '4,2': 'cupboard', '5,2': 'cupboard', '3,4': 'shelf', '4,4': 'shelf', '5,4': 'tv1', '5,5': 'tv1',
                  '4,6': 'table', '5,6': 'table', '4,7': 'table', '5,7': 'table'},
        'npcs': [
            {'id': 'sister', 'box': (44, 76, 62, 96), 'plate': ('shift', 14, 0), 'more': [('shift', 18, 0), ('shift', 22, 0)]},
            {'id': 'mom', 'box': (40, 104, 62, 130), 'plate': ('mirror',)},
        ],
    },
    'home2': {
        'name': '주인공의 집 2층', 'src': 'home2.png', 'p': 12.35, 'bx': 258.5 - 12.35 * 14, 'by': 601.5 - 12.35 * 39, 'w': 11, 'h': 9,   # by: 4px 위로 → 벽 아래 끝 = 32px (칸 경계)
        'rows': [
            'XXXXXXXXXXX',
            'X..XXXXXXXX',      # (1,1)(2,1) 계단 (밟으면 1층)
            '....XXX.XXX',      # 텔레비전 · 게임기 · 책상 + 의자
            '..........X',
            '........XXX',      # 침대 (2×2)
            '........XXX',
            '..........X',
            '..........X',
            '..........X',
        ],
        'warps': {'1,1': 'down', '2,1': 'down'},
        'pts': {'stairs': [1, 2]},
        'signs': {'3,1': 'clock', '4,1': 'clock', '4,2': 'tv2', '5,2': 'tv2', '6,2': 'console', '7,1': 'picture', '8,2': 'pc', '9,2': 'pc',
                  '8,4': 'bed', '9,4': 'bed', '8,5': 'bed', '9,5': 'bed'},
        # 계단 (15~43px + 그림자) → 16~50 (계단 = 두 칸 16~48, 2px 그림자) · 침대 → (8~9, 4~5)
        'ops': [('hstretch', (15, 8, 44, 36), (26, 31), 16, 34, 12), ('move', (122, 66, 160, 106), 6, -4, ('col', 90, 32, True, 0))],   # 침대 = 그림자 없이 (나무 바닥 그림자는 옮기면 들쭉날쭉)
        'fill': [(-8, 0), (-16, 0), (8, 0), (-24, 0), (16, 0)],
        'pal': [(100, 108, 158, 140), (50, 128, 110, 140)],
        'npcs': [],
    },
    'center': {
        'name': '포켓몬센터', 'src': 'center.png', 'p': 10.4, 'bx': 158 - 10.4 * 15, 'by': 400.5 - 10.4 * 38, 'w': 15, 'h': 10,
        'rows': [
            'XXXXXXXXXXXXXXX',
            'XXXXXXXXXXXXXXX',
            'XXXXXXXXXXXXXXX',
            'X....XXXXXX...X',  # 회복 카운터 (8,3) 간호사 · (13,3) 손님
            'X.XX.XXXXXX....',  # (1,4) 할아버지 · 방석 둘
            'X..............',
            'XXX............',  # (1~2, 6~8) = 에스컬레이터 · (13,6) 손님
            'XXX.........XX.',  # (11,7) 앉은 손님 (그 아래 (11,8) 방석) · 유리 탁자
            'XXX........XXX.',  # 방석 · 유리 탁자
            'XX..........XXX',  # (7,9)(8,9) 주황 발판 = 바깥 · 방석 둘
        ],
        # 카운터 아래 (y 80) 에 바닥 8줄 → 아래 절반 (발판 · 유리 탁자 · 방석 · 에스컬레이터) 이 칸에 맞음. 방석은 칸 가운데로.
        'ops': [('erase', (12, 56, 16, 90), [(0, -8), (0, 8), (0, -16), (0, 16)]), ('paint', (16, 56, 30, 84), 66),   # 할아버지 자리 (오릴 때 에스컬레이터로 메워짐) → 깨끗한 바닥
                ('insert', 80, 72, 80),
                ('vrep', 76, 175, 68, 69, 8, 80),   # 카운터 앞판 (보라, 무늬 없는 줄) 8줄 더 → 카운터 = 4번째 줄 꽉 (y 80), 그림자는 다시 8줄
                ('move', (27, 50, 46, 76), 3, 9, ('col', 66)), ('move', (46, 50, 66, 76), 1, 9, ('col', 66)),
                ('move', (164, 110, 190, 146), 2, 0, (152, 96)),   # 오른쪽 방석 둘 2px (4px 면 유리 탁자 테두리를 덮음)
                ('move', (186, 143, 224, 160), 2, 0), ('move', (104, 143, 146, 160), 4, 0), ('erase', (44, 78, 56, 88))],   # 아래 방석 둘 · 발판 → (7~8, 9)
        'fill': [(8, 0), (-8, 0), (0, -8), (0, 8), (16, 0), (-16, 0), (0, -16), (0, 16)],
        'pal': [(32, 82, 74, 96), (60, 50, 74, 56), (150, 96, 168, 140), (150, 145, 184, 160), (16, 130, 28, 136)],
        'warps': {'7,9': 'out', '8,9': 'out'},
        'pts': {'entry': [7, 8], 'nurse': [8, 5]},
        'doors': {'1,6': 'escalator', '2,6': 'escalator', '1,7': 'escalator', '2,7': 'escalator', '1,8': 'escalator', '2,8': 'escalator',
                  '7,4': 'nurse', '8,4': 'nurse', '9,4': 'nurse'},
        'signs': {'1,2': 'plant', '3,2': 'books', '4,2': 'books', '11,2': 'pcbox', '12,2': 'map', '13,2': 'map', '2,4': 'cushion', '3,4': 'cushion',
                  '11,8': 'cushion', '12,9': 'cushion', '13,9': 'cushion', '12,7': 'glass', '13,7': 'glass', '12,8': 'glass', '13,8': 'glass',
                  '5,4': 'counter', '6,4': 'counter', '10,4': 'counter'},
        'npcs': [
            {'id': 'nurse', 'box': (119, 30, 145, 56), 'plate': ('rows',)},
            {'id': 'cgramps', 'box': (6, 54, 28, 82), 'plate': ('shift', 0, 24), 'more': [('shift', 16, 0), ('shift', 0, 32), ('shift', 0, -8)]},
            {'id': 'cbald', 'box': (194, 32, 224, 58), 'plate': ('shift', 0, 24), 'more': [('shift', -24, 0), ('shift', -32, 0), ('shift', 0, 32)]},
            {'id': 'cgreen', 'box': (200, 78, 226, 106), 'plate': ('shift', -32, 0), 'more': [('shift', -40, 0), ('shift', 0, -32)]},
            {'id': 'cgirl', 'box': (168, 100, 192, 124), 'plate': ('shift', 0, 16), 'more': [('shift', -24, 0), ('shift', -32, 0)]},
        ],
    },
}


def sample(path, x0, y0, p, w, h):
    """원본 도트 한 칸 (p px) 마다 가운데 작은 창의 중앙값 → 1px."""
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    H, W = im.shape[:2]
    out = np.zeros((h, w, 3), np.uint8)
    r = max(1, int(p * 0.22))
    for j in range(h):
        cy = int(y0 + (j + 0.5) * p)
        for i in range(w):
            cx = int(x0 + (i + 0.5) * p)
            if not (0 <= cx < W and 0 <= cy < H):
                continue                                           # 원본 바깥 = 검정
            win = im[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1].reshape(-1, 3)
            out[j, i] = np.median(win, 0)
    return out


def blackout(a):
    """방 바깥 (원본의 흰 여백 · 거의 검정) → 완전한 검정."""
    lum = a.astype(int).sum(2)
    a[lum < 60] = 0
    # 왼쪽 가장자리의 흰 여백 (포켓몬센터 원본) — 왼쪽에서 이어진 밝은 회백색 띠만
    for y in range(a.shape[0]):
        for x in range(min(6, a.shape[1])):
            r, g, b = (int(v) for v in a[y, x])
            if min(r, g, b) > 225 and max(r, g, b) - min(r, g, b) < 18:
                a[y, x] = 0
            else:
                break
    return a


def best_mirror(a, box):
    """사람 자리 (box) 를 좌우로 뒤집어 맞출 축 (식탁 가운데) 을 찾음: 상자 바깥 둘레가 가장 잘 맞는 축."""
    x0, y0, x1, y1 = box
    best = None
    for s2 in range(2 * x1, 2 * a.shape[1] - 2):                 # 거울 x' = s2 - x (축 = s2/2)
        if s2 - x0 >= a.shape[1]:
            break
        err = 0.0
        for y in range(y0, y1):
            for x in list(range(x0 - 3, x0)) + list(range(x1, x1 + 3)):
                xm = s2 - x
                if 0 <= x < a.shape[1] and 0 <= xm < a.shape[1]:
                    err += np.abs(a[y, x].astype(int) - a[y, xm].astype(int)).sum()
        if best is None or err < best[0]:
            best = (err, s2)
    return best[1]


def plate_of(a, n):
    """사람이 없을 때의 배경 (box 크기) 을 만듦."""
    x0, y0, x1, y1 = n['box']
    kind = n['plate'][0]
    if kind == 'shift':
        dx, dy = n['plate'][1], n['plate'][2]
        return a[y0 + dy:y1 + dy, x0 + dx:x1 + dx].copy()
    if kind == 'mirror':
        s2 = best_mirror(a, n['box'])
        n['_axis'] = s2 / 2
        return np.stack([a[y0:y1, s2 - x] for x in range(x0, x1)], 1).copy()
    # 'rows': 줄마다 왼쪽 · 오른쪽 끝 색 중 밝은 쪽 (테두리 선이 아닌 쪽) 으로 채움 — 카운터 뒤 벽 · 판
    out = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for y in range(y0, y1):
        l, r = a[y, x0], a[y, x1 - 1]
        out[y - y0] = l if l.astype(int).sum() >= r.astype(int).sum() else r
    return out


def ring_palette(a, box, pad=3):
    """상자 바로 바깥 띠의 색 (어두운 테두리 색은 뺌 — 사람 테두리와 헷갈리지 않게)."""
    x0, y0, x1, y1 = box
    H, W = a.shape[:2]
    cols = set()
    for y in range(max(0, y0 - pad), min(H, y1 + pad)):
        for x in range(max(0, x0 - pad), min(W, x1 + pad)):
            if x0 <= x < x1 and y0 <= y < y1:
                continue
            c = tuple(int(v) for v in a[y, x])
            if sum(c) > 260:
                cols.add(c)
    return np.array(sorted(cols), int) if cols else np.zeros((0, 3), int)


def components(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask); comps = []
    for sy in range(h):
        for sx in range(w):
            if mask[sy, sx] and not seen[sy, sx]:
                comp, st = [], [(sy, sx)]; seen[sy, sx] = True
                while st:
                    cy, cx = st.pop(); comp.append((cy, cx))
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; st.append((ny, nx))
                comps.append(comp)
    return comps


def cut(a, n):
    """사람 오려 내기 → (사람 그림 RGBA, 메운 배경).
    배경 = (빈 배경 후보 중 하나와 같은 색) 또는 (상자 둘레에 있는 밝은 색). 나머지 중 큰 덩어리 + 그 안에 갇힌 칸 = 사람."""
    x0, y0, x1, y1 = n['box']
    reg = a[y0:y1, x0:x1].astype(int)
    plates = [plate_of(a, {**n, 'plate': p}) for p in ([n['plate']] + n.get('more', []))]
    dmin = np.min([np.abs(reg - p.astype(int)).sum(2) for p in plates], 0)
    pal = ring_palette(a, n['box'])
    if len(pal):
        dpal = np.abs(reg[:, :, None, :] - pal[None, None, :, :]).sum(3).min(2)
        near = (dpal <= 24) & (reg.sum(2) > 260)
    else:
        near = np.zeros(dmin.shape, bool)
    mask = ~((dmin <= 54) | near)
    h, w = mask.shape
    comps = components(mask)
    big = max((len(c) for c in comps), default=0)
    mask[:] = False
    for c in comps:
        if len(c) >= max(3, big * 0.15):
            for cy, cx in c:
                mask[cy, cx] = True
    # v3: 사람 끝 (머리 꼭대기 · 팔) 이 벽 · 바닥 색과 비슷해서 빠지던 칸 — 사람에 붙어 있고 어느 빈 배경과도 다르면 사람
    strong = dmin > n.get('grow_t', 40)
    for _ in range(n.get('grow', 0)):                                  # 기본 0 (벽 · 기계 색까지 딸려 옴)
        g = mask.copy()
        g[1:] |= mask[:-1]; g[:-1] |= mask[1:]; g[:, 1:] |= mask[:, :-1]; g[:, :-1] |= mask[:, 1:]
        mask = mask | (g & strong)
    # 구멍 메우기: 테두리에서 닿지 않는 빈 칸 = 사람 안쪽
    out = np.zeros_like(mask)
    st = [(y, x) for y in range(h) for x in (0, w - 1) if not mask[y, x]] + [(y, x) for x in range(w) for y in (0, h - 1) if not mask[y, x]]
    for y, x in st:
        out[y, x] = True
    while st:
        cy, cx = st.pop()
        for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
            if 0 <= ny < h and 0 <= nx < w and not mask[ny, nx] and not out[ny, nx]:
                out[ny, nx] = True; st.append((ny, nx))
    mask = ~out
    ys, xs = np.where(mask)
    if not len(ys):
        raise SystemExit(f"{n['id']}: 사람을 찾지 못함 (box · plate 확인)")
    by0, by1, bx0, bx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    spr = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
    spr[..., :3] = reg[by0:by1, bx0:bx1]
    spr[..., 3] = mask[by0:by1, bx0:bx1] * 255
    a[y0:y1, x0:x1][mask] = plates[0][mask]                            # 원래 자리 = 빈 배경
    px, py = x0 + bx0, y0 + by0
    feet = (px + (bx1 - bx0) // 2, py + (by1 - by0) - 1)
    return spr, {'px': int(px), 'py': int(py), 'w': int(bx1 - bx0), 'h': int(by1 - by0), 'tile': [int(feet[0] // TS), int(feet[1] // TS)]}


# ── v2: 그림을 16px 칸에 맞추기 ('ops', NPC 를 오려 낸 뒤 차례로) ──
#   insert at y0 y1 : at 줄 앞에 y0~y1 줄을 한 번 더 끼움 (바닥 무늬 한 주기 = 8줄) → 아래쪽 전체가 내려감. 캔버스 아래로 밀린 줄은 버림
#   move box dx dy  : box 안에서 바닥 색 (pal) 이 아닌 칸 (= 물건 + 그림자) 만 옮기고, 빈 자리는 'fill' 방향의 바닥으로 메움
#   stretch src dst : src 상자를 dst 크기로 — 가운데 줄 · 칸을 되풀이 (계단 줄무늬처럼 같은 무늬가 이어져 도트가 안 깨짐)
#   grab name box / erase box / put name dst : 물건 (발판) 을 떼어 두고, 자리를 바닥으로 메운 뒤, 늘려서 새 자리에
def floor_palette(a, rects):
    cols = set()
    for x0, y0, x1, y1 in rects:
        for c in a[y0:y1, x0:x1].reshape(-1, 3):
            cols.add(tuple(int(v) for v in c))
    return np.array(sorted(cols), int)


def bg_mask(a, pal, box):
    """box 안에서 바닥 색 (또는 검정) 인 칸 = True."""
    x0, y0, x1, y1 = box
    reg = a[y0:y1, x0:x1].astype(int)
    d = np.abs(reg[:, :, None, :] - pal[None, None, :, :]).sum(3).min(2)
    obj = ~((d <= 24) | (reg.sum(2) == 0))
    dark = (reg.sum(2) < 330) & (reg.sum(2) > 0)          # 테두리 선 = 바닥 이음매와 같은 남색 → 물건에 붙어 있으면 물건
    for _ in range(2):
        grow = obj.copy()
        grow[1:] |= obj[:-1]; grow[:-1] |= obj[1:]; grow[:, 1:] |= obj[:, :-1]; grow[:, :-1] |= obj[:, 1:]
        obj = obj | (grow & dark)
    return ~obj


def fill_floor(a, hole, offs, pal):
    """hole (전체 크기 bool) 칸을 offs 방향 (무늬 한 주기) 의 바닥 색으로 메움. 뒤에 메운 칸도 다음 칸의 재료가 됨."""
    H, W = hole.shape
    hole = hole.copy()
    for _ in range(6):
        ys, xs = np.where(hole)
        if not len(ys):
            return
        for y, x in zip(ys, xs):
            for dx, dy in offs:
                sx, sy = x + dx, y + dy
                if 0 <= sx < W and 0 <= sy < H and not hole[sy, sx]:
                    c = a[sy, sx].astype(int)
                    if c.sum() and np.abs(pal - c).sum(1).min() <= 24:
                        a[y, x] = a[sy, sx]; hole[y, x] = False
                        break
    if hole.any():
        raise SystemExit(f'바닥으로 못 메운 칸 {int(hole.sum())}개 (fill · pal 확인)')


def stretch_img(src, W, H):
    """가운데를 되풀이해 W×H 로 (가장자리 1/4 은 그대로)."""
    sh, sw = src.shape[:2]
    def idx(n, s):
        k = max(1, s // 4)
        mid = s - 2 * k
        return [i if i < k else s - (n - i) if i >= n - k else k + (i - k) % mid for i in range(n)]
    ix, iy = idx(W, sw), idx(H, sh)
    return src[np.ix_(iy, ix)]


def apply_ops(a, R, npcs):
    pal = floor_palette(a, R['pal']) if R.get('pal') else None
    H, W = a.shape[:2]
    held = {}
    for op in R.get('ops', []):
        kind = op[0]
        if kind == 'insert':
            at, y0, y1 = op[1:]
            a[:] = np.concatenate([a[:at], a[y0:y1], a[at:]], 0)[:H]
            for n in npcs:
                if n['py'] >= at:
                    n['py'] += y1 - y0
        elif kind == 'move':
            (x0, y0, x1, y1), dx, dy = op[1:4]
            ref = op[4] if len(op) > 4 else None
            obj = ~bg_mask(a, pal, (x0, y0, x1, y1))
            pix = a[y0:y1, x0:x1].copy()
            if ref:                                                     # 그림자 (= 바닥 점과 같은 색) 도 물건: 깨끗한 바닥 무늬 (8×8 되풀이) 와 다르고 물건에 붙은 칸
                yy, xx = np.mgrid[y0:y1, x0:x1]
                if ref[0] == 'col':                                     # 위아래 그늘 · 나무 바닥: 깨끗한 세로 띠 (폭 cw, 기본 8) 를 옆으로 되풀이
                    rx, cw = ref[1], (ref[2] if len(ref) > 2 else 8)
                    F = a[yy, rx + (xx - rx) % cw].astype(int)
                else:
                    rx, ry = ref
                    tile = a[ry:ry + 8, rx:rx + 8].astype(int)
                    F = tile[(yy - ry) % 8, (xx - rx) % 8]
                diff = np.abs(a[y0:y1, x0:x1].astype(int) - F).sum(2) > 24
                for _ in range(ref[4] if len(ref) > 4 else 4):          # 그림자를 몇 칸까지 물건으로 볼지 (0 = 그림자는 버림)
                    g = obj.copy()
                    g[1:] |= obj[:-1]; g[:-1] |= obj[1:]; g[:, 1:] |= obj[:, :-1]; g[:, :-1] |= obj[:, 1:]
                    obj = obj | (g & diff)
                if len(ref) > 3 and ref[3]:                             # box 전체를 깨끗한 바닥으로 (그림자 자국이 남지 않게)
                    a[y0:y1, x0:x1] = F.astype(np.uint8)
                else:
                    a[y0:y1, x0:x1][obj] = F[obj].astype(np.uint8)       # 빈 자리 = 깨끗한 바닥
            else:
                hole = np.zeros((H, W), bool); hole[y0:y1, x0:x1] = obj
                fill_floor(a, hole, R['fill'], pal)
            ys, xs = np.where(obj)
            ty, tx = ys + y0 + dy, xs + x0 + dx
            ok = (ty >= 0) & (ty < H) & (tx >= 0) & (tx < W)
            a[ty[ok], tx[ok]] = pix[ys[ok], xs[ok]]
            for n in npcs:
                fx, fy = n['px'] + n['w'] // 2, n['py'] + n['h'] - 1
                if x0 <= fx < x1 and y0 <= fy < y1:
                    n['px'] += dx; n['py'] += dy
        elif kind == 'vrep':                                            # x0~x1 열만: y0~y1 줄을 n 줄 더 (되풀이), 아래로 밀고 drop 부터 n 줄 버림
            x0, x1, y0, y1, k, drop = op[1:]
            col = a[:, x0:x1].copy()
            reps = np.concatenate([col[y0:y1]] * (k // (y1 - y0) + 1), 0)[:k]
            a[:, x0:x1] = np.concatenate([col[:y1], reps, col[y1:drop], col[drop + k:]], 0)[:H]
        elif kind == 'stretch':
            (sx0, sy0, sx1, sy1), (dx0, dy0, dx1, dy1) = op[1:]
            a[dy0:dy1, dx0:dx1] = stretch_img(a[sy0:sy1, sx0:sx1].copy(), dx1 - dx0, dy1 - dy0)
        elif kind == 'hstretch':                                        # 계단: 모든 단이 같은 열 (r0~r1) 만 되풀이해 넓힘. 원래 자리는 깨끗한 벽 열 (clear_x) 로 먼저 지움
            (x0, y0, x1, y1), (r0, r1), dx0, dw, clear_x = op[1:]
            src = a[y0:y1, x0:x1].copy()
            a[y0:y1, x0:x1] = a[y0:y1, clear_x:clear_x + 1]
            extra = dw - (x1 - x0)
            rep_ = np.concatenate([src[:, r0 - x0:r1 - x0]] * (extra // (r1 - r0) + 1), 1)[:, :extra]
            a[y0:y1, dx0:dx0 + dw] = np.concatenate([src[:, :r1 - x0], rep_, src[:, r1 - x0:]], 1)
        elif kind == 'paint':                                           # box 를 깨끗한 바닥 세로 줄 (x rx~rx+8) 로 칠함 (사람 그림은 그 위에 따로 그려짐)
            (x0, y0, x1, y1), rx = op[1], op[2]
            yy, xx = np.mgrid[y0:y1, x0:x1]
            a[y0:y1, x0:x1] = a[yy, rx + (xx - rx) % 8]
        elif kind == 'grab':
            x0, y0, x1, y1 = op[2]
            held[op[1]] = a[y0:y1, x0:x1].copy()
        elif kind == 'erase':
            x0, y0, x1, y1 = op[1]
            hole = np.zeros((H, W), bool); hole[y0:y1, x0:x1] = ~bg_mask(a, pal, op[1])
            fill_floor(a, hole, op[2] if len(op) > 2 else R['fill'], pal)
        elif kind == 'put':
            x0, y0, x1, y1 = op[2]
            a[y0:y1, x0:x1] = stretch_img(held[op[1]], x1 - x0, y1 - y0)
    for n in npcs:                                                     # 서 있는 사람 = 칸 가운데 · 발 = 칸 아래쪽
        cfg = n.pop('_snap', None)
        fx, fy = n['px'] + n['w'] // 2, n['py'] + n['h'] - 1
        tx, ty = fx // TS, fy // TS
        if cfg in ('x', 'xy'):
            n['px'] = tx * TS + (TS - n['w']) // 2
        if cfg == 'xy':
            n['py'] = (ty + 1) * TS - n['h']
        n['tile'] = [int(n['px'] + n['w'] // 2) // TS, int(n['py'] + n['h'] - 1) // TS]
    return a


# ── 주인공 집 지붕: 보라 → 테라코타 (붉은 갈색) (색 하나하나를 1:1 로 바꿈 → 도트 모양은 그대로) ──
HOUSE1_ROOF = (62, 238, 130, 282)        # cityHarbor 그림 안 house1 지붕 (px, x0 y0 x1 y1) — 벽 · 문 · 창문은 안 건드림
ROOF_HUE = 0.04                          # 테라코타 (보라 ≈ 0.72)


def roof_color(c):
    r, g, b = (v / 255 for v in c[:3])
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.05 or not (0.62 <= h <= 0.86):
        return None                                                    # 보라가 아님 (테두리 · 회색 · 이미 바꾼 색)
    nr, ng, nb = colorsys.hsv_to_rgb(ROOF_HUE, min(1, s * 1.15), v)
    return (round(nr * 255), round(ng * 255), round(nb * 255))


def recolor_roof():
    changed = {}
    for part in ('-0', '-1', '-over'):
        path = os.path.join(OUT, f'cityHarbor{part}.png')
        im = Image.open(path)
        mode = im.mode
        im = im.convert('RGBA')
        px = im.load()
        x0, y0, x1, y1 = HOUSE1_ROOF
        n = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = px[x, y]
                if c[3] == 0:
                    continue
                nc = roof_color(c)
                if nc:
                    px[x, y] = nc + (c[3],); n += 1
        im.convert(mode).save(path) if mode != 'RGBA' else im.save(path)
        changed[part] = n
    return changed


def main():
    preview = '--preview' in sys.argv
    pv = os.path.join(ROOT, '.work', 'r79')
    if preview:
        os.makedirs(pv, exist_ok=True)
    sprites, data = [], {}
    for rid, R in ROOMS.items():
        W, H = R['w'], R['h']
        assert len(R['rows']) == H and all(len(r) == W for r in R['rows']), rid
        a = blackout(sample(os.path.join(SRC, R['src']), R['bx'], R['by'], R['p'], W * TS, H * TS))
        npcs = []
        for n in R['npcs']:
            spr, info = cut(a, n)
            info['id'] = n['id']; info['_snap'] = n.get('snap')
            sprites.append(spr); npcs.append(info)
        a = apply_ops(a, R, npcs)
        for info in npcs:
            assert R['rows'][info['tile'][1]][info['tile'][0]] in '.X', (rid, info['id'], info['tile'])
        img = Image.fromarray(a)
        for k in ('0', '1'):
            img.save(os.path.join(OUT, f'{rid}-{k}.png'), optimize=True)
        rows = [list(r) for r in R['rows']]
        for n in npcs:                                                  # 사람 칸은 바닥 (막는 건 safari.js 가 사람으로)
            rows[n['tile'][1]][n['tile'][0]] = '.'
        data[f'{rid}In'] = {'name': R['name'], 'kind': 'room', 'zone': None, 'art': rid, 'indoor': True,
                            'rows': [''.join(r) for r in rows], 'warps': R['warps'], 'doors': R.get('doors', {}),
                            'signs': R['signs'], 'pts': R['pts'], 'npcs': npcs}
        if preview:
            big = img.resize((W * TS * 4, H * TS * 4), Image.NEAREST); d = ImageDraw.Draw(big)
            for y, r in enumerate(rows):
                for x, c in enumerate(r):
                    k = f'{x},{y}'
                    col = (255, 0, 0, 90) if c == 'X' else None
                    if k in R['warps']: col = (0, 160, 255, 120)
                    if k in R.get('doors', {}): col = (255, 160, 0, 120)
                    if col: d.rectangle([x * 64, y * 64, x * 64 + 63, y * 64 + 63], outline=col[:3], width=3)
                    if k in R['signs']: d.text((x * 64 + 4, y * 64 + 4), R['signs'][k], fill=(255, 0, 255))
            big.save(os.path.join(pv, f'{rid}-grid.png'))
    # 사람 그림판: 왼쪽부터 나란히 (높이는 가장 큰 사람에 맞춤)
    sw, sh = sum(s.shape[1] for s in sprites) + len(sprites), max(s.shape[0] for s in sprites)
    sheet = Image.new('RGBA', (sw, sh), (0, 0, 0, 0)); x = 0
    for rid in data:
        for n in data[rid]['npcs']:
            s = sprites.pop(0)
            sheet.paste(Image.fromarray(s, 'RGBA'), (x, 0)); n['sx'] = x; x += s.shape[1] + 1
    sheet.save(os.path.join(OUT, 'rooms-npcs.png'), optimize=True)
    js = ('// tools/build_rooms.py 가 만듦 — 손으로 고치지 말 것. 주인공 집 1 · 2층 + 포켓몬센터 안 (칸 · 옮겨 가는 칸 · 살펴볼 곳 · 사람 그림 자리).\n'
          '//   사람: px py = 방 그림 안 자리 (그 자리에 그대로 그림) · sx w h = rooms-npcs.png 안 · tile = 서 있는 칸 (발 아래). 대사 = city.js\n'
          'export const ROOMS = ' + json.dumps(data, ensure_ascii=False, indent=1) + ';\n')
    with open(os.path.join(ROOT, 'web', 'js', 'safari-rooms.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(js)
    print('rooms', list(data), 'npcs', [(n['id'], n['tile'], n['w'], n['h']) for r in data.values() for n in r['npcs']])
    if '--no-roof' not in sys.argv:
        print('roof recolor', recolor_roof())


if __name__ == '__main__':
    main()
