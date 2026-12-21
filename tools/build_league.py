# build_league v1 (2026-12-22) — 트레이너 스쿨 안 포켓몬 리그: 사천왕 4방 + 챔피언 방 (걸어 다니는 그림 · 칸) 과 배틀 배경 5장.
#   그림 = 직접 준비한 art/league-src/league-rooms.png (정면 방 4색) · league-fields.png (비스듬한 경기장 4색). 2×2 격자.
#   방: 한 칸을 384×288 (24×18 칸, 한 칸 16px) 로 줄여 web/img/city/lg<N>-0.png · -1.png (두 장은 같은 그림 — 체육관과 같은 방식으로 읽힘).
#   배틀 배경: 159:134 비율로 잘라 477×402 로 web/img/battle/fld-lg<N>.png. 포켓몬 발 자리가 흰 선 경기장의 양쪽 반 안에 오게 자름.
#   챔피언 방 (5번) = 4번 (회색) 그림을 붉은빛으로 물들임.
#   칸 자료 → web/js/safari-league.js (손으로 고치지 말 것).
#   실행: python tools/build_league.py   (--preview: .work/r76/ 에 칸 격자 · 발 자리 점을 찍은 확인용 그림)
import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'art', 'league-src')
TS, W, H = 16, 24, 18
ORDER = [0, 1, 2, 3]                       # 격자 칸 (왼위 · 오른위 · 왼아래 · 오른아래) = 비행 (하늘) · 땅 (주황) · 독 (보라) · 강철 (회색)
NAMES = ['비행의 방', '땅의 방', '독의 방', '강철의 방', '챔피언의 방']

# 걸을 수 있는 칸 (. 바닥 = 단 위 경기장 + 아래 통로 + 문 앞 계단)  X = 못 감  D = 다음 방 문  M = 나가는 칸
ROWS = [
    'XXXXXXXXXXXXXXXXXXXXXXXX',
    'XXXXXXXXXXXXXXXXXXXXXXXX',
    'XXXXXXXXXXXXXXXXXXXXXXXX',
    'XXXXXXXXXXXXXXXXXXXXXXXX',
    'XXXXXXXXXXXXXXXXXXXXXXXX',
    'XXXDXXXXXXXXXXXXXXXXXXXX',
    'XXX..XXXXXXXXXXXXXXXXXXX',
    'XXX...............XXXXXX',
    'XXXXX..............XXXXX',
    'XXXX................XXXX',
    'XXXX................XXXX',
    'XXXX................XXXX',
    'XXXXX..............XXXXX',
    'XXXXXXXXXX....XXXXXXXXXX',
    'XXXXXXXXXX....XXXXXXXXXX',
    'XXXXXXXXXX....XXXXXXXXXX',
    'XXXXXXXXXX....XXXXXXXXXX',
    'XXXXXXXXXXMMMMXXXXXXXXXX',
]
# 계단 = (3,6)(4,6)(3,7)(4,7), 경기장 윗줄은 (5,7) 부터 이어짐
assert all(len(r) == W for r in ROWS) and len(ROWS) == H
PTS = {'boss': [12, 8], 'entry': [12, 16], 'door': [3, 5], 'doorfront': [3, 6]}

# 배틀 배경: 한 칸 (1168×876) 안에서 자르는 범위. 발 자리 (159:134 화면의 %): 1대1 = 내 21·89, 상대 79.5·42 / 2대2 = 내 16·87, 36·91 · 상대 70·40, 89·44
FBOX = (341, 134, 981, 673)
FEET = [(0.21, 0.89), (0.795, 0.42), (0.16, 0.87), (0.36, 0.91), (0.70, 0.40), (0.89, 0.44)]


def quad(im, i):
    qw, qh = im.width // 2, im.height // 2
    return im.crop(((i % 2) * qw, (i // 2) * qh, (i % 2) * qw + qw, (i // 2) * qh + qh))


def crimson(im):
    """회색 방 → 붉은빛 챔피언 방 (밝기는 그대로, 색만)."""
    g = im.convert('L')
    out = Image.new('RGB', im.size)
    sp, dp, gp = im.load(), out.load(), g.load()
    for y in range(im.height):
        for x in range(im.width):
            r, gg, b = sp[x, y][:3]
            if abs(r - b) > 46 and r > b:          # 문 위 몬스터볼의 빨강은 그대로
                dp[x, y] = (r, gg, b)
                continue
            v = gp[x, y] / 255.0
            dp[x, y] = (int(min(255, 70 + 205 * v)), int(28 + 150 * v * v), int(40 + 120 * v * v))
    return out


def main():
    preview = '--preview' in sys.argv
    rooms = Image.open(os.path.join(SRC, 'league-rooms.png')).convert('RGB')
    fields = Image.open(os.path.join(SRC, 'league-fields.png')).convert('RGB')
    out_city = os.path.join(ROOT, 'web', 'img', 'city')
    out_bt = os.path.join(ROOT, 'web', 'img', 'battle')
    pv = os.path.join(ROOT, '.work', 'r76')
    maps = {}
    for n in range(1, 6):
        q = quad(rooms, ORDER[min(n, 4) - 1])
        if min(n, 4) == 4:                           # 회색 방 오른쪽 아래의 작은 반짝이 표시를 옆 칸 바닥 타일로 덮음 (타일 간격 67px)
            q = q.copy()
            q.paste(q.crop((1017 - 67, 724, 1079 - 67, 790)), (1017, 724))
        f = quad(fields, ORDER[min(n, 4) - 1]).crop(FBOX)
        if n == 5:
            q, f = crimson(q), crimson(f)
        room = q.resize((W * TS, H * TS), Image.LANCZOS).quantize(96, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
        for k in (0, 1):
            room.save(os.path.join(out_city, f'lg{n}-{k}.png'), optimize=True)
        fld = f.resize((477, 402), Image.LANCZOS).quantize(96, method=Image.MEDIANCUT, dither=Image.NONE)
        fld.save(os.path.join(out_bt, f'fld-lg{n}.png'), optimize=True)
        rows = [r.replace('D', 'X').replace('M', '.') for r in ROWS]
        if n == 5:                                   # 챔피언 방: 더 갈 문이 없음
            pts = {k: v for k, v in PTS.items() if k not in ('door', 'doorfront')}
        else:
            pts = dict(PTS)
        maps[f'lg{n}In'] = {'name': f'트레이너 스쿨 · {NAMES[n - 1]}', 'kind': 'gym', 'zone': None, 'art': f'lg{n}', 'indoor': True, 'league': n, 'rows': rows,
                            'warps': {f'{x},{H - 1}': 'out' for x in range(W) if ROWS[H - 1][x] == 'M'},
                            'doors': {} if n == 5 else {f"{PTS['door'][0]},{PTS['door'][1]}": 'lgnext'}, 'signs': {}, 'pts': pts}
        if preview:
            os.makedirs(pv, exist_ok=True)
            big = room.resize((W * TS * 3, H * TS * 3), Image.NEAREST)
            d = ImageDraw.Draw(big, 'RGBA')
            for y in range(H):
                for x in range(W):
                    c = ROWS[y][x]
                    if c != 'X':
                        d.rectangle([x * 48 + 2, y * 48 + 2, x * 48 + 45, y * 48 + 45], outline=(255, 0, 0, 255) if c == '.' else (255, 255, 0, 255), width=2)
            for k, (x, y) in PTS.items():
                d.text((x * 48 + 6, y * 48 + 16), k, fill=(0, 0, 0, 255))
            big.save(os.path.join(pv, f'room-lg{n}.png'))
            t = fld.convert('RGB')
            dd = ImageDraw.Draw(t)
            for i, (fx, fy) in enumerate(FEET):
                cx, cy = int(fx * 477), int(fy * 402)
                dd.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 0, 0) if i < 2 else (255, 220, 0), outline=(0, 0, 0))
            t.save(os.path.join(pv, f'field-lg{n}.png'))
    with open(os.path.join(ROOT, 'web', 'js', 'safari-league.js'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('// tools/build_league.py 가 만듦 — 손으로 고치지 말 것. 트레이너 스쿨 안 포켓몬 리그 (사천왕 4방 + 챔피언 방) 의 칸 · 문 · 자리.\n')
        fh.write('export const LEAGUE = ' + json.dumps(maps, ensure_ascii=False, indent=1) + ';\n')
    for n in range(1, 6):
        print(n, os.path.getsize(os.path.join(out_city, f'lg{n}-0.png')), os.path.getsize(os.path.join(out_bt, f'fld-lg{n}.png')))


if __name__ == '__main__':
    main()
