# build_badges v1 (2026-12-20) — 합스 시티 체육관 배지 8개 (48×48 — 원본 도트 크기와 거의 같아 무늬가 그대로 남음) → web/img/city/badges.png (가로 8칸, 체육관 1~8 순서)
#   원본 = art/city-src/badges.png (직접 준비한 배지 그림 · 순서: 물 불 고스트 격투 / 풀 전기 페어리 드래곤).
#   칸 배경 (남색) 을 가장자리에서부터 지우고 → 배지만 잘라 → 44px 안에 맞게 줄이고 → 색을 28개로 정리 → 1px 어두운 테두리.
#   실행: python tools/build_badges.py   (미리 보기: .work/r70/badges_prev.png 8배)
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XS = [(162, 523), (602, 958), (1037, 1398), (1477, 1836)]
YS = [(367, 738), (892, 1263)]
SRC_ORDER = ['water', 'fire', 'ghost', 'fight', 'grass', 'electric', 'fairy', 'dragon']
GYM_ORDER = ['water', 'fight', 'ghost', 'fire', 'grass', 'electric', 'fairy', 'dragon']      # 체육관 1~8
S, IN = 48, 44
OUT = (30, 26, 48, 255)


def cut(im, k):
    (x0, x1), (y0, y1) = XS[k % 4], YS[k // 4]
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(int)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    bg = (R < 72) & (G < 74) & (B > 60) & (B < 120) & (B - R > 22) & (abs(R - G) < 16)
    lab, n = ndi.label(bg)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    keep = ~np.isin(lab, [e for e in edge if e])
    med = np.median(a[~keep], axis=0)                                  # 칸 배경색 — 배지 안쪽에 갇힌 배경 (번개 사이 등) 도 지움
    near = (np.abs(a - med).sum(axis=2) < 66) & keep
    l3, n3 = ndi.label(near)
    for i, v in enumerate(ndi.sum(near, l3, range(1, n3 + 1))):
        if v > 120: keep[l3 == i + 1] = False
    keep = ndi.binary_opening(keep, iterations=2)
    lab2, n2 = ndi.label(keep)
    if n2 > 1:                                    # 작은 부스러기 버리기 (큰 덩어리의 2% 미만)
        sz = ndi.sum(keep, lab2, range(1, n2 + 1)); big = sz.max()
        keep = np.isin(lab2, [i + 1 for i, v in enumerate(sz) if v > big * 0.04])
    ys, xs = np.where(keep)
    bx = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgba = np.dstack([a, np.where(keep, 255, 0)]).astype('uint8')
    return Image.fromarray(rgba, 'RGBA').crop(bx)


def small(big):
    k = IN / max(big.size)
    w, h = max(1, round(big.width * k)), max(1, round(big.height * k))
    arr = np.asarray(big).astype(float)
    pm = arr.copy(); pm[..., :3] *= arr[..., 3:4] / 255.0            # 알파를 곱해 줄여야 가장자리 색이 안 번짐
    sm = np.asarray(Image.fromarray(pm.astype('uint8'), 'RGBA').resize((w, h), Image.BOX)).astype(float)
    al = sm[..., 3]
    rgb = np.where(al[..., None] > 0, sm[..., :3] * 255.0 / np.maximum(al[..., None], 1), 0).clip(0, 255).astype('uint8')
    solid = al >= 128
    q = Image.fromarray(rgb, 'RGB').quantize(28, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ox, oy = (S - w) // 2, (S - h) // 2
    px = out.load(); qp = q.load()
    for y in range(h):
        for x in range(w):
            if solid[y, x]:
                px[ox + x, oy + y] = qp[x, y] + (255,)
    m = np.asarray(out)[..., 3] > 0                                   # 1px 테두리 (바깥쪽)
    ring = ndi.binary_dilation(m) & ~m
    for y, x in zip(*np.where(ring)):
        px[int(x), int(y)] = OUT
    return out


def main():
    im = Image.open(os.path.join(ROOT, 'art', 'city-src', 'badges.png')).convert('RGB')
    got = {name: small(cut(im, k)) for k, name in enumerate(SRC_ORDER)}
    sheet = Image.new('RGBA', (S * 8, S), (0, 0, 0, 0))
    for i, name in enumerate(GYM_ORDER):
        sheet.alpha_composite(got[name], (i * S, 0))
    sheet.save(os.path.join(ROOT, 'web', 'img', 'city', 'badges.png'), optimize=True)
    prev = Image.new('RGBA', (S * 8, S * 2), (44, 48, 88, 255))
    prev.alpha_composite(sheet, (0, 0))
    dark = Image.new('RGBA', (S * 8, S), (250, 246, 228, 255)); dark.alpha_composite(sheet); prev.alpha_composite(dark, (0, S))
    prev.resize((S * 8 * 4, S * 2 * 4), Image.NEAREST).save(os.path.join(ROOT, '.work', 'r70', 'badges_prev.png'))
    print('badges', sheet.size)


if __name__ == '__main__':
    main()
