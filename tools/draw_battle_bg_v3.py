"""배틀 배경 v3 (0068) — v2 (tools/draw_battle_bg.py) 의 도구를 그대로 쓰고, 아래 배경만 새로 그림:
  forest   숲 (보통 배경): 사선 점선 빛줄기 → 나뭇잎 사이로 떨어지는 둥근 햇빛 얼룩
  grassy   그래스필드 (새 배경, 예전엔 숲을 같이 씀): 맑은 하늘 · 꽃이 핀 푸른 풀밭 · 키 큰 풀 · 떠다니는 초록 빛 알갱이 · 꽃 발판
  misty    미스트필드 (새 배경, 예전엔 호수를 같이 씀): 분홍 · 연보라 안개 하늘 · 옅은 호수 · 바닥에 깔린 분홍 안개 띠 · 반짝이
  electric 일렉트릭필드: 밤의 발전소 도시 + 바닥 = 빛나는 전기 회로 (꺾인 노란 줄 · 마디 점), 띠 무늬 대신
  psychic  사이코필드: 바닥 고리를 두 색 빛 고리로 · 떠 있는 빛 구슬
  lake     호수 (보통 배경): v2 그대로, 호수 물 위에 풀이 나던 것만 고침
발판 자리 · 크기 · 보이는 줄 (134) 은 v2 와 같음. 나머지 배경 (plains · sunny · rain · beach · desert · snowy · cave) 은 v2 그림 그대로.
사용법: python tools/draw_battle_bg_v3.py   (미리보기 .work/battle_bg_v3_preview.png, 3배)"""
import math
import os
import random
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw_battle_bg import (W, H, VIS, HOR, FOE, ME, BAYER, AV, hx, mix, shade, bands, put, ridge, cloud, tree,  # noqa: E402
                            platform, stripes, tufts, sky_sun, ROOT)


def avoid(x, y, pad=3):
    return any(((x - a) / (c + pad)) ** 2 + ((y - b) / (d + pad + 2)) ** 2 < 1 for a, b, c, d in AV)


def blob(px, cx, cy, rx, ry, col, k, dens=16):
    """디더링으로 옅게 칠한 타원 (빛 얼룩 · 안개)."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if 0 <= x < W and 0 <= y < VIS:
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d < 1 and BAYER[y & 3][x & 3] < dens * (1 - d) + 1:
                    px[x, y] = mix(px[x, y], col, k)


def tufts_from(px, y0, col, col2, seed, n):
    """v2 tufts 와 같지만 y0 아래 (물 위에는 풀이 안 남)."""
    rnd = random.Random(seed)
    for _ in range(n):
        y = int(y0 + (rnd.random() ** 1.2) * (VIS - y0 - 1)); x = rnd.randrange(W)
        if avoid(x, y, 4): continue
        sz = 1 + (y - HOR) // 30
        for i in range(sz + 1):
            put(px, x - 1, y - i, col); put(px, x + 1, y - i, col)
        put(px, x, y - sz - 1, col2); put(px, x, y, col)


def flower(px, x, y, c, centre):
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        put(px, x + dx, y + dy, c)
    put(px, x, y, centre)


def bg_forest(px):
    bands(px, 0, HOR, [hx('78b4e0'), hx('8cc2e4'), hx('a6d0e6'), hx('c2dee4')])
    bands(px, HOR, H, [hx('3e8a44'), hx('489650'), hx('52a058'), hx('5aa860')])
    T1 = [hx('1c3a2a'), hx('24503a'), hx('2e6444'), hx('3c7a50'), hx('3a2a1e')]
    T2 = [hx('204a2c'), hx('2e6a3a'), hx('3e8448'), hx('56a058'), hx('4a3424')]
    for x in range(-4, W + 6, 9): tree(px, x, HOR + 2, 22 + (x * 7) % 9, T1, 'pine')
    for x in range(0, W + 6, 13): tree(px, x + 5, HOR + 4, 14 + (x * 5) % 6, T2, 'round')
    stripes(px, HOR + 5, hx('2e6a36'))
    for y in range(HOR + 3, HOR + 9):                          # 숲 가장자리 그늘
        for x in range(W):
            if BAYER[y & 3][x & 3] < 12 - (y - HOR - 3) * 2: px[x, y] = mix(px[x, y], hx('1e4a2a'), 0.35)
    rnd = random.Random(11)                                    # 나뭇잎 사이로 떨어진 햇빛 얼룩 (멀수록 작게)
    for _ in range(14):
        y = rnd.randrange(HOR + 10, VIS - 4); p = (y - HOR) / (VIS - HOR); x = rnd.randrange(W)
        blob(px, x, y, 5 + 9 * p, 1.6 + 3 * p, hx('c8f098'), 0.32, 12)
    tufts(px, hx('2e6a36'), hx('8ad070'), 5, n=90, avoid=AV)
    P = [hx('2a5a2c'), hx('6a4a2e'), hx('4a8a40'), hx('64a850'), hx('8cc870')]
    platform(px, FOE, P); platform(px, ME, P)


def bg_grassy(px):
    bands(px, 0, HOR, [hx('4aa6ee'), hx('62b4f0'), hx('7cc2f0'), hx('9cd2ee'), hx('c0e4ea')])
    for cx, cy, w, s in ((30, 12, 38, 1), (110, 8, 30, 2), (150, 20, 24, 3)):
        cloud(px, cx, cy, w, s, [hx('ffffff'), hx('e6f2f8'), hx('bcd8ea')])
    ridge(px, HOR - 7, 9, 1.4, hx('7cb8c8'), hx('9ccad4'), step=9, rough=0.4)       # 먼 푸른 언덕
    ridge(px, HOR - 1, 6, 2.6, hx('4c9c54'), hx('6cbc64'), step=5, rough=0.8)      # 가까운 풀 언덕
    bands(px, HOR + 1, H, [hx('58b450'), hx('64c05a'), hx('70ca62'), hx('7cd26a')])
    stripes(px, HOR + 2, hx('3e9a40'))
    rnd = random.Random(21)
    for _ in range(46):                                        # 꽃 (빨강 · 노랑 · 하양 · 분홍, 멀수록 작게)
        y = int(HOR + 4 + (rnd.random() ** 0.9) * (VIS - HOR - 6)); x = rnd.randrange(W)
        if avoid(x, y): continue
        c = rnd.choice([hx('f05a5a'), hx('f8d040'), hx('ffffff'), hx('f890c8')])
        if y < HOR + 22: put(px, x, y, c)
        else: flower(px, x, y, c, hx('f8e070') if c != hx('f8d040') else hx('e07020'))
    tufts(px, hx('2e8a34'), hx('b4f080'), 7, n=120, avoid=AV)
    for _ in range(26):                                        # 떠다니는 초록 빛 알갱이 (그래스필드 느낌)
        x, y = rnd.randrange(W), rnd.randrange(HOR + 2, VIS - 2)
        if avoid(x, y): continue
        put(px, x, y, hx('e8ffc0')); put(px, x + 1, y, hx('a8f070')); put(px, x, y + 1, hx('a8f070'))
    P = [hx('2a6a2c'), hx('6a4a2e'), hx('4caa44'), hx('6cc85a'), hx('a8ec84')]
    platform(px, FOE, P); platform(px, ME, P)
    for (cx, cy, rx, ry) in (FOE, ME):                         # 발판 윗면에 꽃 몇 송이
        for i, (u, v) in enumerate(((-0.55, 0.1), (0.45, -0.2), (0.15, 0.45), (-0.2, -0.45))):
            flower(px, int(cx + u * rx), int(cy + v * ry), [hx('f05a5a'), hx('ffffff'), hx('f8d040'), hx('f890c8')][i], hx('f8e070'))


def bg_misty(px):
    bands(px, 0, HOR, [hx('c8b0e6'), hx('d6bcea'), hx('e4c8ec'), hx('f0d4ec'), hx('f8e2ee')])
    ridge(px, HOR - 8, 8, 2.0, hx('d0b8dc'), hx('e2ccea'), step=10, rough=0.3)
    ridge(px, HOR - 3, 5, 0.6, hx('b6a8cc'), hx('c8bcdc'), step=6)
    bands(px, HOR, HOR + 20, [hx('b8c8ec'), hx('c4d2f0'), hx('d0dcf2')])            # 안개 낀 호수
    for y in range(HOR + 2, HOR + 20, 3):
        for x in range((y * 5) % 9, W, 13): put(px, x, y, hx('f4f0ff')); put(px, x + 1, y, hx('f4f0ff'))
    for x in range(W): put(px, x, HOR + 20, hx('f8f0fa'))
    bands(px, HOR + 21, H, [hx('a8d4b0'), hx('b2dab6'), hx('bcdfbc'), hx('c6e4c2')])
    stripes(px, HOR + 22, hx('8cbc98'))
    for cy, k in ((HOR + 5, 0.6), (HOR + 30, 0.7), (HOR + 60, 0.65), (VIS - 12, 0.6)):   # 분홍 안개 띠 (물결 모양)
        for x in range(W):
            yc = cy + 2.5 * math.sin(x / 13 + cy)
            for y in range(int(yc - 4), int(yc + 5)):
                if 0 <= y < VIS and BAYER[y & 3][x & 3] < 14 - abs(y - yc) * 2.4: px[x, y] = mix(px[x, y], hx('f8c0e4'), k)
    rnd = random.Random(31)
    for _ in range(30):                                        # 반짝이
        x, y = rnd.randrange(W), rnd.randrange(2, VIS - 2)
        if avoid(x, y): continue
        put(px, x, y, hx('ffffff'))
        if rnd.random() < 0.4:
            for d in (-1, 1): put(px, x + d, y, hx('f8c8ec')); put(px, x, y + d, hx('f8c8ec'))
    tufts_from(px, HOR + 26, hx('7cb48a'), hx('f0d8f0'), 8, 40)
    P = [hx('6a5a8a'), hx('8a7a9a'), hx('c4b0dc'), hx('dcc8ec'), hx('f6e8fa')]
    platform(px, FOE, P); platform(px, ME, P)


def bg_electric(px):
    bands(px, 0, HOR, [hx('1e1a40'), hx('2c2450'), hx('44305c'), hx('6c4266'), hx('9c5e66')])
    rnd = random.Random(4)
    for _ in range(18): put(px, rnd.randrange(W), rnd.randrange(0, 18), hx('fff4c0'))
    for x0, h in ((4, 18), (16, 27), (30, 15), (116, 23), (130, 31), (146, 17)):   # 먼 발전소 · 빌딩 실루엣 + 불 켜진 창
        for y in range(HOR - h, HOR + 1):
            for x in range(x0, x0 + 10): put(px, x, y, hx('1a1630') if x > x0 else hx('2a2444'))
        for y in range(HOR - h + 3, HOR - 2, 4):
            for x in range(x0 + 2, x0 + 9, 3): put(px, x, y, hx('ffd84a') if rnd.random() < 0.65 else hx('4a4030'))
        put(px, x0 + 5, HOR - h - 1, hx('ff5040'))                                 # 꼭대기 빨간 경고등
    for t in (58, 102):                                        # 철탑 + 전깃줄
        for y in range(HOR - 20, HOR + 1):
            half = 1 + (y - (HOR - 20)) // 7
            put(px, t - half, y, hx('141020')); put(px, t + half, y, hx('141020'))
            if (y - HOR) % 4 == 0:
                for d in range(-half, half + 1): put(px, t + d, y, hx('141020'))
        for d in range(-4, 5): put(px, t + d, HOR - 18, hx('141020'))
    for off in (0, 3):
        for x in range(0, W):
            put(px, x, int(HOR - 18 + off + 3 * math.sin((x - 58) / 44 * math.pi)), hx('0e0a18'))
    bands(px, HOR + 1, H, [hx('323448'), hx('3a3c54'), hx('42445e'), hx('4a4c68')])   # 어두운 금속 바닥
    for y in range(HOR + 4, VIS, 1):                           # 바닥 판 이음새 (멀수록 촘촘)
        p = (y - HOR) / (VIS - HOR)
        if int((y - HOR) ** 0.75 * 1.6) % 4 == 0:
            for x in range(W): px[x, y] = mix(px[x, y], hx('24263a'), 0.6)
    trace_col, glow = hx('f8d838'), hx('8a7a3a')               # 빛나는 회로: 꺾인 노란 줄 + 마디 점
    for seed in range(12):
        r = random.Random(100 + seed)
        x, y = r.randrange(W), r.randrange(HOR + 6, VIS - 4)
        for _ in range(r.randint(3, 5)):
            if r.random() < 0.6:
                nx = max(0, min(W - 1, x + r.choice((-1, 1)) * r.randint(8, 26)))
                for xx in range(min(x, nx), max(x, nx) + 1):
                    if not avoid(xx, y): put(px, xx, y, trace_col); put(px, xx, y + 1, glow)
                x = nx
            else:
                ny = max(HOR + 5, min(VIS - 3, y + r.choice((-1, 1)) * r.randint(4, 10)))
                for yy in range(min(y, ny), max(y, ny) + 1):
                    if not avoid(x, yy): put(px, x, yy, trace_col); put(px, x + 1, yy, glow)
                y = ny
            if not avoid(x, y):                                # 마디
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1): put(px, x + dx, y + dy, hx('fff8c0') if dx == dy == 0 else trace_col)
    for _ in range(10):                                        # 작은 불꽃
        x, y = rnd.randrange(W), rnd.randrange(HOR + 6, VIS)
        if avoid(x, y): continue
        put(px, x, y, hx('ffffff')); put(px, x - 1, y - 1, hx('f8e060')); put(px, x + 1, y + 1, hx('f8e060'))
    P = [hx('22222e'), hx('4a4a60'), hx('6a6a86'), hx('8a8aa6'), hx('b0b0cc')]
    platform(px, FOE, P, 'stone'); platform(px, ME, P, 'stone')
    for (cx, cy, rx, ry) in (FOE, ME):                         # 발판 테두리 노란 빛 줄
        for a in range(0, 360, 3):
            x = cx + (rx - 2) * math.cos(math.radians(a)); y = cy + (ry - 1) * math.sin(math.radians(a))
            if (a // 3) % 4 != 0: put(px, x, y, hx('f8d838'))


def bg_psychic(px):
    bands(px, 0, HOR, [hx('1c1238'), hx('2c1a4c'), hx('442462'), hx('643078'), hx('8a3c8c')])
    rnd = random.Random(7)
    for _ in range(26):
        x, y = rnd.randrange(W), rnd.randrange(0, HOR - 6); put(px, x, y, hx('ffe8ff') if rnd.random() < 0.5 else hx('c8a0ff'))
    sky_sun(px, 120, 12, 6, hx('f8d8ff'), hx('d8a0f0'))
    for x0 in (12, 30, 132):
        h = 14 + (x0 * 3) % 9
        for y in range(HOR - h, HOR + 1):
            for x in range(x0, x0 + 6): put(px, x, y, hx('5a3a78') if x == x0 else hx('3a2458') if x == x0 + 5 else hx('4a2e68'))
        for x in range(x0 - 1, x0 + 7): put(px, x, HOR - h, hx('7a58a0'))
    bands(px, HOR + 1, H, [hx('5a2c6c'), hx('6a3478'), hx('783c84'), hx('84448e')])
    for i, r in enumerate(range(10, 96, 11)):                  # 바닥 빛 고리 (안쪽 밝게 · 두 색)
        c1 = hx('e890e8') if i % 2 == 0 else hx('b070d0'); c2 = hx('7a3c94')
        for a in range(0, 360):
            x = 80 + r * 1.6 * math.cos(math.radians(a)); y = 90 + r * 0.45 * math.sin(math.radians(a))
            if HOR < y < VIS - 1 and not avoid(x, y):
                put(px, x, y, c1); put(px, x, y + 1, c2)
    for _ in range(14):                                        # 떠 있는 빛 구슬
        x, y = rnd.randrange(W), rnd.randrange(HOR - 4, VIS - 6)
        if avoid(x, y): continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if abs(dx) + abs(dy) < 2: put(px, x + dx, y + dy, hx('f0b8f8'))
        put(px, x, y, hx('ffffff')); put(px, x, y + 3, hx('4a2058'))
    P = [hx('2c1640'), hx('4c2a64'), hx('8a4ca0'), hx('b070c0'), hx('e0a8ec')]
    platform(px, FOE, P, 'stone'); platform(px, ME, P, 'stone')


def bg_lake(px):
    """v2 호수 그대로 + 호수 위에 풀이 나던 것만 고침."""
    bands(px, 0, HOR, [hx('9cc0e8'), hx('b0cce8'), hx('c4d8ea'), hx('d8e4ee'), hx('e8eef2')])
    ridge(px, HOR - 8, 7, 2.0, hx('b4c6dc'), hx('c8d6e6'), step=10, rough=0.3)
    ridge(px, HOR - 3, 5, 0.6, hx('9ab8c0'), hx('aec8cc'), step=6)
    bands(px, HOR, HOR + 22, [hx('8cb8d8'), hx('98c4e0'), hx('a6cee4')])
    for y in range(HOR + 1, HOR + 22, 3):
        for x in range((y * 5) % 9, W, 13): put(px, x, y, hx('d8eef8')); put(px, x + 1, y, hx('d8eef8'))
    for x in range(W): put(px, x, HOR + 22, hx('e8f4f8'))
    bands(px, HOR + 23, H, [hx('8cc890'), hx('98d09a'), hx('a2d8a2'), hx('acdcaa')])
    for y in range(0, VIS):
        for x in range(W):
            if (abs(y - (HOR + 6)) < 4 or abs(y - 80) < 3) and BAYER[y & 3][x & 3] < 6: px[x, y] = mix(px[x, y], hx('f4f6fa'), 0.5)
    tufts_from(px, HOR + 27, hx('6aa874'), hx('d8f0d8'), 8, 40)
    P = [hx('4c7a5c'), hx('7a6a58'), hx('7cb488'), hx('9ccca4'), hx('c4e4c8')]
    platform(px, FOE, P); platform(px, ME, P)


# electric: 0068 사용자 요청으로 예전 그림 (v2 bt2-electric.png) 을 그대로 씀 + 움직이는 번개는 battle.js zapLayer. bg_electric 은 참고로만 남김
SCENES = {'forest': bg_forest, 'grassy': bg_grassy, 'misty': bg_misty, 'psychic': bg_psychic, 'lake': bg_lake}


def main():
    out = os.path.join(ROOT, 'web', 'img', 'battle')
    cols = len(SCENES); sheet = Image.new('RGB', ((W + 4) * cols, VIS + 4), (255, 0, 255))
    for i, (n, fn) in enumerate(SCENES.items()):
        im = Image.new('RGB', (W, H)); px = im.load(); fn(px)
        im.save(os.path.join(out, f'bt2-{n}.png'), optimize=True)
        sheet.paste(im.crop((0, 0, W, VIS)), (i * (W + 4), 0))
        print(n, os.path.getsize(os.path.join(out, f'bt2-{n}.png')), 'bytes')
    os.makedirs(os.path.join(ROOT, '.work'), exist_ok=True)
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(ROOT, '.work', 'battle_bg_v3_preview.png'))


if __name__ == '__main__':
    main()
