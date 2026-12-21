# city_npcs2 v2 (2026-12-21) — v2: 24 메타몽 마니아 (보라 단발 · 보라 후드 · 메타몽 얼굴 무늬) 추가 / v1 (2026-12-20) — 원래 19명 (art/city-src/n24.png) 과 같은 양식 (16×24 칸 · 앞모습) 으로 새로 찍은 사람 5명.
#   역할과 옷이 안 맞던 자리를 채움: 19 사감쌤 (안경 · 회색 가디건) · 20 할머니 (은빛 쪽머리 · 숄) · 21 낚시꾼 (밀짚모자 · 조끼)
#   · 22 수영 선수 (수영모 · 물안경 · 수영복) · 23 도복 (머리띠 · 흰 도복 · 검은 띠)
#   build_city.py 가 npcs.png 뒤쪽 칸 (19~23) 에 붙임. 확인: python tools/city_npcs2.py → .work/r71/npcs2.png (8배)
from PIL import Image

O = (24, 24, 32, 255)                       # 테두리
SKIN, SKIN_SH, EYE = (248, 208, 168, 255), (216, 152, 104, 255), (32, 32, 40, 255)
# 몸 틀 (원본 3번 남학생과 같은 뼈대). 글자: a 테두리 · b 머리 · c 머리 밝은 곳 · d 살 · e 눈 · f 살 그늘 · g 옷 (밝은 쪽) · k 옷 (그늘 쪽)
#   h 장식 밝음 · j 장식 그늘 · i 안쪽 옷 · l 깃 · m 바지 밝음 · n 바지 그늘 · o 신발 그늘 · p 신발 밝음
BODY = [
    '....aaaaaaaa....',
    '...abbbbbbbba...',
    '..abbbbccbbbba..',
    '..abbbbbbbbbba..',
    '.abbbddddddbbba.',
    '.abbddeddeddbba.',
    '.abbddeddeddbba.',
    '..abddddddddba..',
    '...aafddddfaa...',
    '..aagghiijkkaa..',
    '.agaghliiljkaka.',
    '.agagghiijkkaka.',
    '.ahaggghjkkkaja.',
    '.adahhhhjjjjada.',
    '...ammmaannna...',
    '...aoopaapooa...',
    '....aaa..aaa....',
]


def person(pal, rows=None, top=None):
    """pal = 글자 → 색. rows = {줄 번호 (0 = 틀 첫 줄): 바꿀 줄}. top = 틀 위에 얹을 줄들 (모자 · 쪽머리)."""
    lines = list(BODY)
    for k, v in (rows or {}).items():
        lines[k] = v
    lines = list(top or []) + lines
    base = {'a': O, 'd': SKIN, 'e': EYE, 'f': SKIN_SH}
    base.update(pal)
    im = Image.new('RGBA', (16, 24), (0, 0, 0, 0))
    y0 = 24 - len(lines)
    for y, line in enumerate(lines):
        assert len(line) == 16, (len(line), line)
        for x, ch in enumerate(line):
            if ch != '.':
                im.putpixel((x, y0 + y), base[ch])
    return im


def teacher():                               # 19 사감쌤: 짧은 회갈색 머리 · 안경 · 회색 가디건 · 흰 셔츠 · 자주 넥타이
    return person({'b': (92, 84, 88, 255), 'c': (150, 140, 144, 255), 'F': (70, 78, 104, 255), 'w': (214, 232, 244, 255),
                   'g': (158, 160, 172, 255), 'k': (118, 120, 134, 255), 'h': (206, 208, 216, 255), 'j': (150, 152, 164, 255),
                   'i': (148, 48, 60, 255), 'l': (248, 248, 248, 255), 'm': (58, 62, 84, 255), 'n': (40, 44, 64, 255), 'o': (52, 44, 48, 255), 'p': (104, 92, 96, 255)},
                  rows={5: '.abbFFeFFeFFbba.', 6: '.abbFweFFewFbba.'})


def granny():                                # 20 할머니: 은빛 쪽머리 · 연보라 숄 · 긴 치마
    return person({'b': (196, 198, 208, 255), 'c': (236, 238, 244, 255),
                   'g': (166, 128, 184, 255), 'k': (128, 94, 148, 255), 'h': (236, 220, 168, 255), 'j': (196, 178, 122, 255),
                   'i': (118, 84, 138, 255), 'l': (244, 236, 220, 255), 'm': (108, 96, 124, 255), 'n': (80, 70, 96, 255), 'o': (72, 56, 60, 255), 'p': (124, 104, 108, 255)},
                  rows={14: '...ammmmmnnna...'},
                  top=['......aaaa......', '.....abccba.....'])


def fisher():                                # 21 낚시꾼: 밀짚모자 (빨간 띠) · 카키 조끼 · 장화
    return person({'Y': (232, 200, 120, 255), 'y': (196, 160, 84, 255), 'R': (200, 64, 56, 255), 'b': (88, 64, 48, 255),
                   'g': (126, 146, 92, 255), 'k': (94, 112, 68, 255), 'h': (222, 212, 170, 255), 'j': (176, 166, 124, 255),
                   'i': (236, 236, 228, 255), 'l': (248, 248, 248, 255), 'm': (112, 88, 64, 255), 'n': (84, 64, 46, 255), 'o': (44, 60, 52, 255), 'p': (84, 110, 96, 255)},
                  rows={0: '....aYYYYYYa....', 1: '....aYYyyYYa....', 2: '.aaaaRRRRRRaaaa.', 3: 'aYYYYYYYYYYYYyya', 4: '.aaabddddddbaaa.'},
                  top=['.....aaaaaa.....'])


def swimmer():                               # 22 수영 선수: 흰 수영모 (파란 줄) · 이마의 물안경 · 파란 수영복 · 맨팔 맨발
    return person({'b': (240, 242, 250, 255), 'c': (72, 132, 224, 255), 'G': (52, 60, 92, 255), 'w': (150, 214, 240, 255),
                   'g': (56, 112, 208, 255), 'k': (40, 84, 170, 255), 'h': (112, 168, 240, 255), 'j': (72, 124, 208, 255),
                   'i': (40, 84, 170, 255), 'l': (248, 248, 248, 255), 'm': (56, 112, 208, 255), 'n': (40, 84, 170, 255), 'o': SKIN_SH, 'p': SKIN},
                  rows={2: '..abccccccccba..', 3: '..aGwwGbbGwwGa..', 4: '.abGGGddddGGGba.',
                        9: '..aadghiijkdaa..', 10: '.adadhliiljkada.', 11: '.adadghiijkkada.', 12: '.adadgghjkkkada.', 13: '.adadhhhjjjjada.'})


def karate():                                # 23 도복: 검은 머리 · 빨간 머리띠 · 흰 도복 · 검은 띠 · 맨발
    return person({'b': (44, 44, 56, 255), 'c': (92, 92, 112, 255), 'R': (216, 56, 56, 255), 'r': (160, 36, 44, 255),
                   'g': (246, 246, 250, 255), 'k': (210, 212, 224, 255), 'h': (214, 216, 228, 255), 'j': (178, 180, 196, 255),
                   'i': (226, 228, 238, 255), 'l': (248, 208, 168, 255), 'B': (40, 40, 52, 255), 'm': (240, 240, 246, 255), 'n': (204, 206, 220, 255), 'o': SKIN_SH, 'p': SKIN},
                  rows={3: '..aRRRRRRRRRra..', 12: '.agaBBBBBBBBaka.', 13: '.adagggBBkkkada.'})


def dittofan():                              # 24 메타몽 마니아: 보라 단발 · 보라 후드 · 가슴에 메타몽 얼굴 (점 두 개)
    return person({'b': (104, 68, 148, 255), 'c': (164, 124, 208, 255), 'D': (72, 48, 104, 255),
                   'g': (178, 130, 218, 255), 'k': (134, 94, 178, 255), 'h': (216, 184, 242, 255), 'j': (172, 134, 210, 255),
                   'i': (232, 212, 248, 255), 'l': (248, 248, 248, 255), 'm': (96, 74, 132, 255), 'n': (70, 54, 102, 255), 'o': (60, 48, 72, 255), 'p': (122, 102, 142, 255)},
                  rows={7: '.abbddddddddbba.', 8: '..abafddddfaba..', 10: '.agaghiDiDjkaka.'})


NEW = [teacher, granny, fisher, swimmer, karate, dittofan]          # 그림 번호 19 · 20 · 21 · 22 · 23 · 24

if __name__ == '__main__':
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    old = Image.open(os.path.join(root, 'art', 'city-src', 'n24.png')).convert('RGBA')
    sh = Image.new('RGBA', (16 * (3 + len(NEW)), 24), (70, 120, 90, 255))
    for k, src in enumerate((3, 0, 6)):                    # 왼쪽 3명 = 원본 (비교용)
        c = old.crop((src * 16, 0, src * 16 + 16, 24)); bg = c.getpixel((0, 0))
        c.putdata([(0, 0, 0, 0) if p == bg else p for p in c.getdata()]); sh.alpha_composite(c, (k * 16, 0))
    for k, f in enumerate(NEW):
        sh.alpha_composite(f(), ((k + 3) * 16, 0))
    os.makedirs(os.path.join(root, '.work', 'r71'), exist_ok=True)
    sh.resize((sh.width * 8, sh.height * 8), Image.NEAREST).save(os.path.join(root, '.work', 'r71', 'npcs2.png'))
    print('ok', sh.size)
