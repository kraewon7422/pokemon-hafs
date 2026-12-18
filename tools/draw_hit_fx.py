"""배틀 기술 맞을 때 효과 (0068) → web/img/fx/hit.png : 32×32 칸, 줄 = 타입 (HIT_TYPES 순서, battle.js 와 같아야 함), 칸 = 4장 (퍼져 나가며 사라짐).
타입마다 모양 · 색이 다름 (불꽃 = 불길, 물 = 물방울 튐, 풀 = 잎, 전기 = 번개, 얼음 = 얼음 조각, 격투 = 충격 별, 독 = 거품, 땅 = 흙덩이,
비행 = 바람 고리, 에스퍼 = 분홍 고리, 벌레 = 가시, 바위 = 돌 조각, 고스트 = 보라 혼불, 드래곤 = 비늘 빛, 악 = 검은 할퀴기, 강철 = 쇠 불꽃,
페어리 = 분홍 반짝이, 노말 = 흰 충격 별). 전부 이 스크립트로 그림 (외부 그림 없음). 1px 어두운 외곽선.
사용법: python tools/draw_hit_fx.py   (미리보기 .work/hit_fx_preview.png, 4배)"""
import math
import os
import random
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 32
FR = 4
HIT_TYPES = ['노말', '불꽃', '물', '풀', '전기', '얼음', '격투', '독', '땅', '비행', '에스퍼', '벌레', '바위', '고스트', '드래곤', '악', '강철', '페어리']
K = (24, 22, 36, 255)


def c(s, a=255):
    s = s.lstrip('#'); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


PAL = {  # 밝음 · 중간 · 어두움
    '노말': ('#ffffff', '#f0ecd8', '#b8b098'), '불꽃': ('#fff4a0', '#f89030', '#c83818'), '물': ('#e0f8ff', '#58b8f0', '#2a6cc8'),
    '풀': ('#d8f8a0', '#68c848', '#2a7a30'), '전기': ('#fffce0', '#f8d830', '#c89010'), '얼음': ('#ffffff', '#a8e8f8', '#58a8d8'),
    '격투': ('#fff0d0', '#f08848', '#a83820'), '독': ('#f0c8ff', '#b060d0', '#682888'), '땅': ('#f0d8a0', '#c89858', '#7a5430'),
    '비행': ('#ffffff', '#c8dcf8', '#7898d0'), '에스퍼': ('#ffd8f0', '#f070b8', '#a83080'), '벌레': ('#e8f8a0', '#a8c830', '#5a7a18'),
    '바위': ('#e8dcc0', '#b0a078', '#6a5c40'), '고스트': ('#e8d0ff', '#8860c8', '#48307a'), '드래곤': ('#d8d0ff', '#7860e8', '#3a28a0'),
    '악': ('#a898b0', '#584860', '#201828'), '강철': ('#ffffff', '#c0c8d8', '#707890'), '페어리': ('#fff0f8', '#f8a8d8', '#d860a8'),
}


class F:
    def __init__(self):
        self.im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); self.px = self.im.load()

    def p(self, x, y, col):
        x, y = int(math.floor(x + 0.5)), int(math.floor(y + 0.5))   # 0.5 는 늘 올림 (round 는 짝수 쪽 → 줄이 빠짐)
        if 0 <= x < S and 0 <= y < S: self.px[x, y] = col

    def disc(self, cx, cy, r, col):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r: self.p(x, y, col)

    def ring(self, cx, cy, r, col, w=1.0, sy=1.0):
        for a in range(0, 360, 4):
            for k in (0, w - 1) if w > 1 else (0,):
                self.p(cx + (r - k) * math.cos(math.radians(a)), cy + (r - k) * sy * math.sin(math.radians(a)), col)

    def line(self, x0, y0, x1, y1, col):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / max(1, n); self.p(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, col)

    def outline(self):
        add = []
        for y in range(S):
            for x in range(S):
                if self.px[x, y][3] == 0 and any(0 <= x + dx < S and 0 <= y + dy < S and self.px[x + dx, y + dy][3] > 0 and self.px[x + dx, y + dy] != K
                                                 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    add.append((x, y))
        for q in add: self.px[q] = K
        return self


def star(f, cx, cy, r, inner, col, n=4, rot=0.0):
    """끝이 뾰족한 충격 별 (n 갈래)."""
    for y in range(S):
        for x in range(S):
            a = math.atan2(y - cy, x - cx) - rot; d = math.hypot(x - cx, y - cy)
            lim = inner + (r - inner) * abs(math.cos(a * n / 2)) ** 6
            if d <= lim: f.p(x, y, col)


def frame(t, k):
    """t = 타입, k = 0..3 (0 = 막 맞음 · 3 = 사라지는 중)."""
    hi, mid, lo = (c(x) for x in PAL[t]); f = F(); cx = cy = 15.5
    rnd = random.Random(HIT_TYPES.index(t) * 7 + 1)
    g = [0.5, 0.8, 1.0, 1.1][k]                                # 퍼지는 정도
    if t in ('노말', '격투'):
        rot = 0.4 if t == '격투' else 0.0
        if k < 3: star(f, cx, cy, 6 + 9 * g, 2 + 2 * g, mid, 4 if t == '노말' else 8, rot)
        if k < 2: star(f, cx, cy, 3 + 6 * g, 1.5, hi, 4 if t == '노말' else 8, rot)
        for i in range(6 if k > 0 else 0):
            a = i * math.pi / 3 + 0.3; d = 10 + 4 * k
            f.disc(cx + d * math.cos(a), cy + d * math.sin(a), 1.4 - 0.3 * k, lo if k == 3 else mid)
    elif t == '불꽃':
        flames = ((-8, 0.55), (-4, 0.8), (0, 1.0), (4, 0.8), (8, 0.55))   # 솟아오르는 불길 다섯 갈래 (바깥 → 안 순서로 세 겹)
        for layer, col, sc in ((0, lo, 1.0), (1, mid, 0.7), (2, hi, 0.35)):
            for i, (ox, hmul) in enumerate(flames):
                hgt = (6 + 12 * g) * hmul * (1 if k < 3 else 0.7) * (1 - 0.18 * layer); base = int(cy + 9 - k)
                wid = (3.4 - 0.4 * k) * sc
                for yy in range(int(hgt) + 1):
                    q = yy / max(1, hgt); w = wid * (1 - q) ** 0.7
                    xc = cx + ox + (1 if i % 2 else -1) * q * 1.5
                    for xx in range(int(round(xc - w)), int(round(xc + w)) + 1):
                        f.p(xx, base - yy, col)
        if k < 2: f.disc(cx, cy + 8, 3 - k, hi)
    elif t == '물':
        if k < 3: f.ring(cx, cy + 2, 4 + 8 * g, mid, 2, 0.55)
        for i in range(8):
            a = -math.pi * (0.1 + 0.8 * i / 7); d = 4 + 10 * g
            x, y = cx + d * math.cos(a), cy + 2 + d * math.sin(a) + k * k * 0.8
            f.disc(x, y, 1.8 - 0.3 * k, mid); f.p(x - 0.5, y - 0.7, hi)
    elif t == '풀':
        for i in range(6):
            a = i * math.pi / 3 + k * 0.5; d = 3 + 10 * g
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            for j in range(-3, 4):                             # 잎 (기울어진 마름모)
                w = 1.6 - abs(j) * 0.45
                for q in range(-int(w), int(w) + 1):
                    f.p(x + j * math.cos(a + 1) - q * math.sin(a + 1) * 0.5, y + j * math.sin(a + 1) + q * math.cos(a + 1) * 0.5, mid if q else lo)
            f.p(x, y, hi)
    elif t == '전기':
        for i in range(4):
            a = i * math.pi / 2 + 0.6 + k * 0.2; x, y = cx, cy
            for j in range(4):
                nx = x + (3 + 2.4 * g) * math.cos(a) + rnd.choice((-2, 2)); ny = y + (3 + 2.4 * g) * math.sin(a) + rnd.choice((-2, 2))
                f.line(x, y, nx, ny, mid); f.line(x + 1, y, nx + 1, ny, lo if k == 3 else mid); x, y = nx, ny
        if k < 2: f.disc(cx, cy, 3 - k, hi)
    elif t == '얼음':
        for i in range(6):
            a = i * math.pi / 3 + 0.25; d = 3 + 9 * g
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            for j in range(-3, 4):
                w = 1.5 - abs(j) * 0.4
                for q in range(-int(w), int(w) + 1):
                    f.p(x + j * math.cos(a), y + j * math.sin(a) + q * 0, mid)
                    f.p(x + j * math.cos(a) - q * math.sin(a), y + j * math.sin(a) + q * math.cos(a), mid if abs(q) < w else hi)
            f.p(x, y, hi)
        if k < 2: star(f, cx, cy, 6 - 2 * k, 1, hi, 6)
    elif t == '독':
        for i in range(7):
            a = rnd.random() * 2 * math.pi; d = 2 + 10 * g * rnd.uniform(0.6, 1.1)
            x, y = cx + d * math.cos(a), cy + d * math.sin(a) - k * 2
            r = rnd.uniform(1.6, 3.2) * (1.0 if k < 3 else 0.7)
            f.disc(x, y, r, lo); f.disc(x, y, r - 0.8, mid); f.p(x - r * 0.4, y - r * 0.4, hi)
    elif t in ('땅', '바위'):
        for i in range(7):
            a = rnd.uniform(-math.pi, 0) if t == '땅' else rnd.random() * 2 * math.pi
            d = 3 + 11 * g * rnd.uniform(0.6, 1.0)
            x, y = cx + d * math.cos(a), cy + 4 + d * math.sin(a) + (k * k if t == '땅' else 0)
            r = rnd.uniform(1.8, 3.0)
            for yy in range(int(y - r), int(y + r) + 1):       # 각진 돌 조각
                for xx in range(int(x - r), int(x + r) + 1):
                    if abs(xx - x) + abs(yy - y) * 1.3 <= r: f.p(xx, yy, mid if yy < y else lo)
            f.p(x - 1, y - 1, hi)
        if t == '땅' and k > 0:
            for x in range(4, 28):
                if (x + k) % 3: f.p(x, 26 - (k > 1), lo)
    elif t == '비행':
        for i in range(3):
            r = 4 + 4 * i + 3 * g
            for a in range(200, 340, 6):
                f.p(cx + r * math.cos(math.radians(a + i * 20)), cy + 2 + r * 0.6 * math.sin(math.radians(a + i * 20)), mid if i < 2 else hi)
        for i in range(4):
            f.line(cx - 12 + i * 2, cy - 6 + i * 4, cx - 4 + i * 4 + 6 * g, cy - 6 + i * 4, hi)
    elif t == '에스퍼':
        for i in range(2):
            r = 3 + 6 * g + i * 4
            if r < 15: f.ring(cx, cy, r, mid if i == 0 else hi, 2 if i == 0 else 1)
        if k < 3: f.disc(cx, cy, 2.5 - 0.6 * k, hi)
    elif t == '벌레':
        for i in range(8):
            a = i * math.pi / 4 + 0.2; d0 = 2 + 3 * g; d1 = d0 + 6 + 2 * g
            f.line(cx + d0 * math.cos(a), cy + d0 * math.sin(a), cx + d1 * math.cos(a), cy + d1 * math.sin(a), mid)
            f.p(cx + d1 * math.cos(a), cy + d1 * math.sin(a), hi)
        if k < 2: f.disc(cx, cy, 3, lo)
    elif t == '고스트':
        for i in range(4):
            a = i * math.pi / 2 + k * 0.6; d = 3 + 8 * g
            x, y = cx + d * math.cos(a), cy + d * math.sin(a) - k
            f.disc(x, y, 3.2 - 0.4 * k, mid); f.disc(x, y + 2, 1.8, mid); f.p(x - 1, y - 1, hi); f.p(x + 1, y - 1, hi)
            f.p(x, y + 4, lo)
    elif t == '드래곤':
        for i in range(3):                                     # 비스듬한 빛 줄기 세 개
            off = (i - 1) * 6
            for j in range(-int(8 + 5 * g), int(8 + 5 * g)):
                x, y = cx + j + off * 0.3, cy - j * 0.8 + off
                f.p(x, y, mid); f.p(x + 1, y, lo if k == 3 else mid)
                if abs(j) < 3: f.p(x, y - 1, hi)
        if k < 2: star(f, cx, cy, 5, 1.5, hi, 4, 0.78)
    elif t == '악':
        for i in range(3):                                     # 할퀸 자국 세 줄
            x0 = cx - 9 + i * 6
            for j in range(int(18 * min(1, g + 0.2))):
                f.p(x0 + j * 0.45, cy - 9 + j, mid); f.p(x0 + 1 + j * 0.45, cy - 9 + j, lo)
                if j % 5 == 2: f.p(x0 - 1 + j * 0.45, cy - 9 + j, hi)
    elif t == '강철':
        star(f, cx, cy, 5 + 7 * g, 1.5, mid, 4, 0.78) if k < 3 else None
        for i in range(8):
            a = i * math.pi / 4; d = 6 + 8 * g
            f.line(cx + (d - 3) * math.cos(a), cy + (d - 3) * math.sin(a), cx + d * math.cos(a), cy + d * math.sin(a), hi if i % 2 else mid)
        if k < 2: f.disc(cx, cy, 2, hi)
    elif t == '페어리':
        for i in range(6):
            a = i * math.pi / 3 + k * 0.4; d = 3 + 10 * g
            x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            for j in (-2, -1, 1, 2): f.p(x + j, y, mid); f.p(x, y + j, mid)
            f.p(x, y, hi)
        if k < 2: f.disc(cx, cy, 2.5, hi)
    return f.outline().im


def main():
    sheet = Image.new('RGBA', (S * FR, S * len(HIT_TYPES)), (0, 0, 0, 0))
    for r, t in enumerate(HIT_TYPES):
        for k in range(FR):
            sheet.alpha_composite(frame(t, k), (k * S, r * S))
    out = os.path.join(ROOT, 'web', 'img', 'fx', 'hit.png')
    sheet.save(out, optimize=True)
    bg = Image.new('RGBA', sheet.size, (60, 130, 80, 255)); bg.alpha_composite(sheet)
    os.makedirs(os.path.join(ROOT, '.work'), exist_ok=True)
    bg.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(os.path.join(ROOT, '.work', 'hit_fx_preview.png'))
    print('hit.png', sheet.size, os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    main()
