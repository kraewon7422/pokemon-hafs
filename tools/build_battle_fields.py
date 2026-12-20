# build_battle_fields v2 (2026-12-21) — v2: 야외 8장 (fields-c · fields-d) 추가 / v1: 체육관 8장 + 흙 운동장
# build_battle_fields v1 (2026-12-20) — 사용자가 준 배틀 필드 그림 (art/battle-src/) 을 배틀 화면 배경으로 자름.
#   field-outdoor.webp = 야외 흙 운동장 1장, gyms-a.webp · gyms-b.webp = 체육관 4장씩 (2×2 격자).
#   배틀 화면 배경 칸은 159:134 비율 → 그 비율로 자르고 477×402 (3배) 로 줄여 web/img/battle/fld-<이름>.png 로 저장.
#   자르는 범위는 배틀 화면에서 포켓몬이 서는 자리가 흰 선 경기장의 양쪽 반 안에 오도록 맞춤 (오른쪽 아래 반짝이 표시는 범위 밖).
#   --preview 그림의 빨간 점 = 포켓몬 발 자리.
#   실행: python tools/build_battle_fields.py   (--preview 를 붙이면 .work/r71/fields.png 에 한 장으로 모아 줌)
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'art', 'battle-src')
OUT = os.path.join(ROOT, 'web', 'img', 'battle')
W, H = 477, 402
GRID = {'gyms-a': ['fire', 'water', 'electric', 'grass'], 'gyms-b': ['fighting', 'ghost', 'fairy', 'dragon'],
        'fields-c': ['meadow', 'night', 'desert', 'snow'], 'fields-d': ['lava', 'beach', 'cave', 'den']}       # 0072 야외: 초원 · 밤의 초원 · 사막 · 설원 / 화산 · 해변 · 동굴 · 용의 굴   # 왼위 · 오른위 · 왼아래 · 오른아래


def cut(im, box):
    return im.crop(box).resize((W, H), Image.LANCZOS).quantize(96, method=Image.MEDIANCUT, dither=Image.NONE)


def main():
    made = {}
    o = Image.open(os.path.join(SRC, 'field-outdoor.webp')).convert('RGB')
    made['outdoor'] = cut(o, (471, 0, 1771, 1096))                   # 포켓몬 발 자리 (내 것 21%·89% · 상대 79.5%·42%) 가 경기장 두 반쪽 안에 오게 자름
    for src, names in GRID.items():
        g = Image.open(os.path.join(SRC, src + '.webp')).convert('RGB')
        for i, n in enumerate(names):
            qx, qy = (i % 2) * 1008, (i // 2) * 758                  # 칸 사이 어두운 줄 (16px) 을 건너뜀
            made[n] = cut(g, (qx + 180, qy + 14, qx + 180 + 700, qy + 14 + 590))   # 위와 같은 기준 (한 칸 = 992×742)
    for n, im in made.items():
        im.save(os.path.join(OUT, f'fld-{n}.png'), optimize=True)
        print(n, os.path.getsize(os.path.join(OUT, f'fld-{n}.png')))
    if '--preview' in sys.argv:
        os.makedirs(os.path.join(ROOT, '.work', 'r71'), exist_ok=True)
        sheet = Image.new('RGB', (W * 4 + 30, H * 5 + 40), (30, 30, 30))
        for k, (n, im) in enumerate(made.items()):
            t = im.convert('RGB')
            for (fx, fy) in ((0.21, 0.89), (0.795, 0.42)):
                cx, cy = int(fx * W), int(fy * H)
                for dx in range(-4, 5):
                    for dy in range(-4, 5):
                        t.putpixel((cx + dx, cy + dy), (255, 0, 0))
            sheet.paste(t, ((k % 4) * (W + 10), (k // 4) * (H + 10)))
        sheet.save(os.path.join(ROOT, '.work', 'r71', 'fields.png'))


if __name__ == '__main__':
    main()
