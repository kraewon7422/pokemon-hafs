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
            'X..XXXXXXXXX',     # (1,9)(2,9) 주황 발판 = 바깥
        ],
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
        'name': '주인공의 집 2층', 'src': 'home2.png', 'p': 12.35, 'bx': 258.5 - 12.35 * 14, 'by': 601.5 - 12.35 * 43, 'w': 11, 'h': 9,
        'rows': [
            'XXXXXXXXXXX',
            'XXXXXXXXXXX',
            '....XXX.XXX',      # (1,2)(2,2) 계단 (1층) · 텔레비전 · 게임기 · 책상
            '.........XX',      # (9,3) 의자
            '........XXX',      # 침대
            '........XXX',
            '........XXX',
            '..........X',
            '..........X',
        ],
        'warps': {'1,2': 'down', '2,2': 'down'},
        'pts': {'stairs': [2, 3]},
        'signs': {'3,1': 'clock', '4,2': 'tv2', '5,2': 'tv2', '6,2': 'console', '7,1': 'picture', '8,2': 'pc', '9,2': 'pc', '9,3': 'chair',
                  '8,4': 'bed', '9,4': 'bed', '8,5': 'bed', '9,5': 'bed', '8,6': 'bed', '9,6': 'bed'},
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
            'XXX............',  # (1~2, 5~7) = 에스컬레이터
            'XXX............',  # (13,6) 손님
            'XXX.........XX.',  # (11,7) 앉은 손님 · 유리 탁자
            'X..........XXX.',  # 방석 · 유리 탁자
            'XXXXXXX..XXXXXX',  # (7,9)(8,9) 주황 발판 = 바깥
        ],
        'warps': {'7,9': 'out', '8,9': 'out'},
        'pts': {'entry': [7, 8], 'nurse': [8, 5]},
        'doors': {'1,5': 'escalator', '2,5': 'escalator', '1,6': 'escalator', '2,6': 'escalator', '1,7': 'escalator', '2,7': 'escalator',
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


# ── 주인공 집 지붕: 보라 → 테라코타 (붉은 갈색) (색 하나하나를 1:1 로 바꿈 → 도트 모양은 그대로) ──
HOUSE1_ROOF = (64, 238, 130, 282)        # cityHarbor 그림 안 house1 지붕 (px, x0 y0 x1 y1) — 벽 · 문 · 창문은 안 건드림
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
            info['id'] = n['id']
            sprites.append(spr); npcs.append(info)
            assert R['rows'][info['tile'][1]][info['tile'][0]] in '.X', (rid, n['id'])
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
