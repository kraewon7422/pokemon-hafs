"""진짜 포켓몬으로 바꾸기 (0032) → supabase/seed_pokemon.sql + .work/pokemon/sprites.json

자료: PokeAPI CSV (https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv) 를 .work/pokeapi/ 에 받아 둔 것.
  - 1~7세대 (도감 1~809) 전부 (0049: 멜탄 808 · 멜메탈 809 는 뺌, 계열 440 은 빈 번호). 진화 계열 = 한 줄(1~3단계). 갈래 진화는 첫 갈래가 계열을 잇고, 나머지는 따로 1단계 계열.
  - 갈래 진화 (0037): 첫 갈래가 아닌 진화 (이브이 → 쥬피썬더 …)도 원래 계열 안에 '갈래 종'으로 한 번 더 넣음
    (species.id = 10000 + 전국도감 번호, 같은 계열 · 다음 단계). 진화 길은 public.evolutions (from → to, level | item).
    따로 1단계 계열로 있던 것 (야생 쥬피썬더 등)은 그대로 둠 → 도감은 전국도감 번호마다 한 칸.
  - 선생님 계열 68개(1~34, 43~76)는 과목에 어울리는 포켓몬 (퀴즈는 그대로), 특별 계열(35~42, 77~82)은 정해진 전설·환상,
    나머지는 83번부터 '야생' 계열.
  - 이름·분류·키·몸무게·도감 설명 = 공식 한국어 (PokeAPI). 종족값 = 실제 값. 타입 = 실제 타입 ('불꽃/비행' 처럼 / 로 이음).
  - 기술 = tools/gen_battle_data.py 의 247개 (효과 그대로) 를 실제 타입·위력·명중·PP·분류로. 고르는 4개·배우는 기술 = 실제 배우는 기술 중에서.
  - 상성 = 실제 18타입 표. 물건 = 실제 포켓몬 물건 이름.

사용법: python tools/gen_pokemon.py   → supabase/seed_pokemon.sql (SQL 편집기에서 실행) + tools/pokemon_sprites.json (node tools/upload_pokemon_sprites.mjs 로 그림 올리기)
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import gen_battle_data as GB  # noqa: E402  (기술 목록 M · 효과 · 고정 번호 MOVE_ID · SIGNATURE)
from roster import BTYPE  # noqa: E402

# ── 0039: 날씨 기술 · 변신 (gen_battle_data 의 247개 뒤에 덧붙임 → 번호 248~ 는 바뀌지 않음) ──
for _m in GB.M:
    if _m['name'] == '비바라기':        # 예전: 특수공격·스피드↑ → 실제 효과 (5턴 비)
        _m['effect'] = {'weather': 'rain'}
        _m['desc'] = '5턴 동안 비를 내리게 한다. 물 타입 기술이 강해지고 불꽃 타입 기술이 약해진다.'
NEW_MOVES = ['쾌청', '모래바람', '싸라기눈', '변신']
GB.mv('쾌청', '불꽃', 'status', 'status', 0, None, 5, 0, {'weather': 'sun'}, '5턴 동안 햇살을 강하게 한다. 불꽃 타입 기술이 강해지고 물 타입 기술이 약해진다.')
GB.mv('모래바람', '바위', 'status', 'status', 0, None, 10, 0, {'weather': 'sand'},
      '5턴 동안 모래바람을 일으킨다. 바위·땅·강철 타입이 아니면 매 턴 데미지를 입는다. 바위 타입의 특수방어가 오른다.')
GB.mv('싸라기눈', '얼음', 'status', 'status', 0, None, 10, 0, {'weather': 'hail'}, '5턴 동안 싸라기눈을 내리게 한다. 얼음 타입이 아니면 매 턴 데미지를 입는다.')
GB.mv('변신', '노말', 'status', 'status', 0, None, 10, 0, {'transform': True},
      '상대 포켓몬으로 변신한다. 모습·타입·능력치(HP 빼고)·능력 변화·특성·기술(PP 5)이 똑같아진다. 배틀이 끝나면 돌아온다.')
for _m in GB.M:
    GB.MOVE_ID.setdefault(_m['name'], max(GB.MOVE_ID.values()) + 1)
DITTO = 132

D = os.path.join(ROOT, '.work', 'pokeapi')
KO = '3'
MAXDEX = 809


def rd(name):
    return list(csv.DictReader(open(os.path.join(D, name + '.csv'), encoding='utf-8')))


# ── 기본 자료 ──
SPEC = {int(r['id']): r for r in rd('pokemon_species') if int(r['id']) <= MAXDEX}
POKE = {int(r['species_id']): r for r in rd('pokemon') if r['is_default'] == '1' and int(r['species_id']) <= MAXDEX}
PID = {sid: int(p['id']) for sid, p in POKE.items()}
NAME, GENUS = {}, {}
for r in rd('pokemon_species_names'):
    if r['local_language_id'] == KO and int(r['pokemon_species_id']) <= MAXDEX:
        NAME[int(r['pokemon_species_id'])] = r['name'].strip()
        GENUS[int(r['pokemon_species_id'])] = r['genus'].strip()
VERS = {r['id']: r['identifier'] for r in rd('versions')}
VPREF = ['ultra-sun', 'ultra-moon', 'sun', 'moon', 'omega-ruby', 'alpha-sapphire', 'x', 'y', 'lets-go-pikachu', 'lets-go-eevee', 'sword', 'shield']
FLAV = defaultdict(dict)
for r in rd('pokemon_species_flavor_text'):
    if r['language_id'] == KO and int(r['species_id']) <= MAXDEX:
        FLAV[int(r['species_id'])][VERS[r['version_id']]] = ' '.join(r['flavor_text'].split())
# ── 이벤트 포켓몬 (0044): 이상한 소포로만 받음. 도감 번호 = 809 다음 (새 번호), 계열 하나씩 (진화 없음).
#    lines.bonus = true + legend_src 'gift' + legendary → 야생 · QR · 사파리 · 알 · 배틀 상대 · 메타몽 변신 어디에도 안 나오고, 도감 완성 수에도 안 들어감.
#    자료 = 그 폼의 PokeAPI pokemon id (종족값 · 타입 · 특성 · 키/몸무게 · 배우는 기술). 그림 = smogon gen5 폼 그림 (마지막 칸).
#    (도감 번호, 계열, pokemon id, 이름, 분류, 설명, 고른 기술 4개, smogon 그림 이름)
#    물수리검 · 일렉트릭볼 (0047 에서 기술 목록에 넣음; 그 전에는 파도타기 · 번개였음).
EVENT = [
    (810, 441, 10117, '지우개굴닌자', '닌자포켓몬',
     '트레이너와의 유대가 깊어져 모습이 바뀐 개굴닌자. 등에 커다란 물수리검을 짊어지고, 트레이너와 같은 것을 보고 같은 것을 느끼며 싸운다.',
     ['물수리검', '악의파동', '깜짝베기', '섀도클로'], 'greninja-oash'),
    (811, 442, 10094, '지우의 피카츄', '쥐포켓몬',
     '오랜 여행을 함께한 트레이너의 모자를 쓴 피카츄. 몬스터볼에 들어가는 것을 싫어하고, 늘 트레이너의 어깨 위에 있다. 진화하지 않는다.',
     ['10만볼트', '전광석화', '아이언테일', '일렉트릭볼'], 'pikachu-ooriginal'),
]
EVENT_DEX = {e[0]: e for e in EVENT}
# 0052 폼: 이벤트 포켓몬은 그 가족의 도감 번호로 (지우개굴닌자 = 658 개굴닌자, 지우의 피카츄 = 25 피카츄). 안에서는 810 · 811 을 열쇠로 그대로 씀 (그림 · 자료)
EVENT_REAL_DEX = {810: 658, 811: 25}
EVENT_LINE = {e[1]: e for e in EVENT}
for _r in rd('pokemon'):
    for _e in EVENT:
        if int(_r['id']) == _e[2]:
            PID[_e[0]], POKE[_e[0]] = _e[2], _r
for _e in EVENT:
    NAME[_e[0]], GENUS[_e[0]], FLAV[_e[0]] = _e[3], _e[4], {'event': _e[5]}
TYPE_KO = {int(r['type_id']): r['name'].strip() for r in rd('type_names') if r['local_language_id'] == KO and int(r['type_id']) <= 18}
REAL_TYPES = [TYPE_KO[i] for i in range(1, 19)]
PTYPES = defaultdict(list)
for r in sorted(rd('pokemon_types'), key=lambda r: int(r['slot'])):
    PTYPES[int(r['pokemon_id'])].append(TYPE_KO[int(r['type_id'])])
STATS = defaultdict(dict)
for r in rd('pokemon_stats'):
    STATS[int(r['pokemon_id'])][int(r['stat_id'])] = int(r['base_stat'])
CHART = {(TYPE_KO[int(r['damage_type_id'])], TYPE_KO[int(r['target_type_id'])]): int(r['damage_factor']) / 100
         for r in rd('type_efficacy') if int(r['damage_type_id']) <= 18 and int(r['target_type_id']) <= 18}

# ── 특성 (0039): 7세대 기준 (pokemon_abilities 는 최신 세대 → pokemon_abilities_past 로 7세대 때 특성으로 되돌림) ──
AB_ID = {r['id']: r for r in rd('abilities')}
AB_BY = {r['identifier']: i for i, r in AB_ID.items()}
AB_KO = {r['ability_id']: ' '.join(r['name'].split()) for r in rd('ability_names') if r['local_language_id'] == KO}
_abf = defaultdict(dict)
for r in rd('ability_flavor_text'):
    if r['language_id'] == KO:
        _abf[r['ability_id']][int(r['version_group_id'])] = ' '.join(r['flavor_text'].split())


def ab_desc(aid):
    f = _abf[aid]
    for v in (18, 17, 16, 15):
        if v in f:
            return f[v]
    return f[max(f)] if f else ''


_pab = {}
for r in rd('pokemon_abilities'):
    _pab[(int(r['pokemon_id']), int(r['slot']))] = r['ability_id']
_past = defaultdict(list)
for r in rd('pokemon_abilities_past'):
    if int(r['generation_id']) >= 7:        # 'generation' = 그 특성이었던 마지막 세대 → 7 이상 중 가장 이른 것 = 7세대 때 특성
        _past[(int(r['pokemon_id']), int(r['slot']))].append((int(r['generation_id']), r['ability_id']))
for _k, _v in _past.items():
    _aid = min(_v)[1]
    if _aid:
        _pab[_k] = _aid
    else:
        _pab.pop(_k, None)


def abilities_of(sid):
    """([보통 특성 key 1~2개], 숨겨진 특성 key 또는 None)"""
    pid = PID[sid]

    def key(slot):
        return AB_ID[_pab[(pid, slot)]]['identifier'] if (pid, slot) in _pab else None
    normal = list(dict.fromkeys(x for x in (key(1), key(2)) if x))
    hid = key(3)
    assert normal, sid
    for x in normal + [hid]:
        if x:
            assert int(AB_ID[AB_BY[x]]['generation_id']) <= 7, (sid, x)
    return normal, (hid if hid not in normal else None)


def ability_rows(dexes):
    used = sorted({x for d in dexes for x in abilities_of(d)[0] + [abilities_of(d)[1]] if x})
    return [(k, AB_KO[AB_BY[k]], ab_desc(AB_BY[k])) for k in used]


def flavor(sid):
    f = FLAV[sid]
    for v in VPREF:
        if v in f:
            return f[v]
    return next(iter(f.values()), '')


def types_of(sid):
    return PTYPES[PID[sid]]


def stats_of(sid):
    s = STATS[PID[sid]]
    return [s[1], s[2], s[3], s[4], s[5], s[6]]          # hp atk def spa spd spe


def hw(sid):
    p = POKE[sid]
    h, w = int(p['height']) / 10, int(p['weight']) / 10
    return f'{h:g}m', f'{w:g}kg'


# ── 진화 레벨 (실제 레벨 진화면 그 레벨, 돌·교환·친밀도면 단계에 맞춘 레벨) ──
EVO_MIN = {}
for r in rd('pokemon_evolution'):
    e = int(r['evolved_species_id'])
    if e <= MAXDEX and r['evolution_trigger_id'] == '1' and r['minimum_level']:
        EVO_MIN[e] = min(EVO_MIN.get(e, 999), int(r['minimum_level']))
# 진화의 돌(아이템)로 진화하는 포켓몬 (예: 라이츄 · 픽시 · 샤미드): 레벨로는 진화하지 않고 진화의 돌 1개로 100% 진화 (0034)
EVO_ITEM = {int(r['evolved_species_id']) for r in rd('pokemon_evolution')
            if r['evolution_trigger_id'] == '3' and int(r['evolved_species_id']) <= MAXDEX} - set(EVO_MIN)


def evo_levels(path):
    """[None, 2단계 진화 레벨, 3단계 진화 레벨] — 진화의 돌로 진화하는 단계는 None (레벨로 진화 안 함).
    교환 · 친밀도 · 시간 진화는 이 게임에 없으므로 단계에 맞춘 레벨 (2단계 25 · 3단계 40 근처)로 바꿈."""
    out, prev = [None], 5
    for st, sid in enumerate(path[1:], start=2):
        lv = evo_lv_raw(sid, st, prev)
        out.append(None if sid in EVO_ITEM else lv)
        prev = lv
    return out


def evo_lv_raw(sid, st, prev):
    """단계 st 의 sid 가 되는 레벨 (prev = 앞 단계가 된 레벨, 1단계면 5). 돌 진화도 다음 단계 계산용으로 레벨을 돌려줌."""
    return max(EVO_MIN.get(sid) or max(prev + 10, {2: 25, 3: 40}[st]), prev + 1)


# ── 진화 계열 → 한 줄씩 ──
CHILD = defaultdict(list)
for sid, r in SPEC.items():
    if r['evolves_from_species_id'] and int(r['evolves_from_species_id']) in SPEC:
        CHILD[int(r['evolves_from_species_id'])].append(sid)
for k in CHILD:
    CHILD[k].sort()
ROOTS = sorted(sid for sid, r in SPEC.items() if not r['evolves_from_species_id'] or int(r['evolves_from_species_id']) not in SPEC)


def paths_from(root):
    """root 부터: 첫 갈래 = 이어지는 계열, 다른 갈래는 그 자리에서 새 계열 (1단계부터)."""
    out = []
    main = [root]
    cur = root
    while CHILD.get(cur):
        kids = CHILD[cur]
        for other in kids[1:]:
            out += paths_from(other)
        cur = kids[0]
        main.append(cur)
    return [main[:3]] + out + ([main[3:]] if len(main) > 3 else [])


ALL_PATHS = []
for r in ROOTS:
    ALL_PATHS += paths_from(r)
PATH_OF = {p[0]: p for p in ALL_PATHS}
assert sum(len(p) for p in ALL_PATHS) == len(SPEC) == MAXDEX

# ── 특별 계열 (전설·환상): 원래 몬스터의 성격에 맞춤 ──
SPECIAL = {
    35: 487,   # 학교 그림자 전설 → 기라티나
    36: 493,   # 학교 수호 전설 → 아르세우스
    37: 151,   # 비밀 (지도에 없는 곳에 숨음) → 뮤
    38: 146,   # 아침 전설 → 파이어
    39: 145,   # 한낮 전설 → 썬더
    40: 144,   # 노을 전설 → 프리저
    41: 150,   # 과제연구기초 · 도감 50% → 뮤츠 (연구로 태어난 포켓몬)
    42: 718,   # 창의적문제해결 · 도감 100% → 지가르데 (100% 퍼펙트폼)
    77: 716,   # 야자 1 → 제르네아스
    78: 717,   # 야자 2 → 이벨타르
    79: 721,   # HAFS 환상 (파란 물결 + 꺼지지 않는 횃불) → 볼케니온
    80: 490,   # 국제 과정 (바다를 건너는 등대) → 마나피
    81: 648,   # 인문 과정 (사람의 이야기) → 메로엣타
    82: 251,   # 자연 과정 (숲 가장자리에서 관찰) → 세레비
}
# ── 선생님 계열: 과목 → 어울리는 계열 (첫 포켓몬 도감 번호) ──
PREF = {
    '국어': [63, 280, 16, 92, 396, 517, 102, 79, 96, 177],
    '수학': [81, 374, 304, 599, 220, 361, 582, 436, 343, 613, 459],
    '영어': [21, 41, 163, 276, 333, 519, 173, 209, 682, 627],
    '물리': [172, 179, 403, 595],
    '화학': [29, 32, 88],
    '생명': [10, 13, 43, 69],
    '지구': [74, 246],
    '지리': [60, 116],
    '정치경제': [551, 228, 261],
    '윤리': [175, 360],
    '외국어': [1, 4, 7, 152, 155, 158],
    '정보': [137, 100, 602],
    '역사': [147, 371, 443],
    '음악': [174],
    '체육': [66, 236, 447, 532],
}
TEACHER_LINES = [l for l in sorted(BTYPE) if not (35 <= l <= 42 or l >= 77)]
assert len(TEACHER_LINES) == 68
used = set(SPECIAL.values())
LINE_PATH = {l: [sid] for l, sid in SPECIAL.items()}
it = {t: iter(v) for t, v in PREF.items()}
for l in TEACHER_LINES:
    root = next(it[BTYPE[l]])
    assert root in PATH_OF, (l, root, NAME.get(root))
    LINE_PATH[l] = PATH_OF[root]
    used.update(PATH_OF[root])
for t, v in it.items():
    assert next(v, None) is None, f'{t}: 남은 후보'
WILD = [p for p in ALL_PATHS if not used.intersection(p)]
assert all(not used.intersection(p) for p in WILD)
WILD.sort(key=lambda p: p[0])
nid = 83
for p in WILD:
    LINE_PATH[nid] = p
    nid += 1
assert sorted(s for p in LINE_PATH.values() for s in p) == list(range(1, MAXDEX + 1)), '모든 포켓몬이 한 번씩'
for _e in EVENT:                     # 이벤트 포켓몬 (0044): 야생 계열 다음 번호
    assert _e[1] == nid, ('이벤트 계열 번호', _e[1], nid)
    LINE_PATH[nid] = [_e[0]]
    nid += 1
# 0049: 멜탄 · 멜메탈 (도감 808 · 809, 계열 440) 은 게임에서 뺌 — 계열 번호는 비워 둠 (다른 번호 · 이벤트 계열 441 · 442 는 그대로)
REMOVED_DEX = {808, 809}
REMOVED_LINES = sorted(l for l, p in LINE_PATH.items() if REMOVED_DEX.intersection(p))
assert REMOVED_LINES == [440] and LINE_PATH[440] == [808, 809], ('멜탄 계열', REMOVED_LINES)
for _l in REMOVED_LINES:
    del LINE_PATH[_l]
SPECIES_OF_DEX = {}       # 도감 번호 → (line, stage)
for l, p in LINE_PATH.items():
    for i, s in enumerate(p):
        SPECIES_OF_DEX[s] = (l, i + 1)


def sp_id(line, stage):
    return (line - 1) * 3 + stage


# ── 갈래 진화 (0037): 계열 안의 '다른 갈래' 종 → id 10000 + 전국도감 번호 ──
BRANCH_BASE = 10000
BRANCHES = []          # (id, line, stage, 도감 번호, 부모 species.id, 진화 레벨 또는 None, 돌 진화?)


def _branch_walk(line, parent_id, parent_sid, stage, prev_lv, skip):
    for k, c in enumerate(CHILD.get(parent_sid, [])):
        if c == skip or stage > 3:
            continue
        lv = evo_lv_raw(c, stage, prev_lv)
        bid = BRANCH_BASE + c
        BRANCHES.append((bid, line, stage, c, parent_id, None if c in EVO_ITEM else lv, c in EVO_ITEM, k))
        _branch_walk(line, bid, c, stage + 1, lv, None)


for _l in sorted(LINE_PATH):
    _p = LINE_PATH[_l]
    _prev = 5
    for _i, _sid in enumerate(_p):
        _nxt = _p[_i + 1] if _i + 1 < len(_p) else None
        _branch_walk(_l, sp_id(_l, _i + 1), _sid, _i + 2, _prev, _nxt)
        if _nxt:
            _prev = evo_lv_raw(_nxt, _i + 2, _prev)
assert len({b[0] for b in BRANCHES}) == len(BRANCHES), '갈래 종 번호가 겹침'


def evolutions_rows():
    """(from, to, how, lv, sort): 계열의 곧은 진화 + 갈래 진화"""
    out = []
    for l, p in LINE_PATH.items():
        evl = evo_levels(p)
        for st in range(2, len(p) + 1):
            out.append((sp_id(l, st - 1), sp_id(l, st), 'item' if p[st - 1] in EVO_ITEM else 'level', evl[st - 1], 0))
    for bid, l, st, dex, par, lv, item, k in BRANCHES:
        out.append((par, bid, 'item' if item else 'level', lv, k))
    return sorted(out)


def rarity_of(line, path):
    if line in SPECIAL or line in EVENT_LINE:
        return 'legendary'
    if 20 <= line <= 24 or line == 75:
        return 'rare'
    if any(SPEC[s]['is_legendary'] == '1' or SPEC[s]['is_mythical'] == '1' for s in path):
        return 'legendary'
    if line >= 83 and (sum(stats_of(path[-1])) >= 590 or path[0] in (1, 4, 7, 152, 155, 158, 252, 255, 258, 387, 390, 393, 495, 498, 501,
                                                                      650, 653, 656, 722, 725, 728)):
        return 'rare'
    return 'common'


# ── 0047: 기술 넓히기 — 3~7세대 실제 기술을 PokeAPI 에서 골라 덧붙임 (번호 252~, 앞 번호는 그대로) ──
#   고르는 법: 7세대 게임(썬·문 / 울트라썬·울트라문)에서 이 게임 포켓몬이 레벨업 · 기술머신으로 배우는 기술 중
#   엔진이 그대로 할 수 있는 효과만 (2턴 모으기 · 숨기 · 일격필살 · 묶기 · 날씨/필드 조건 · 물건 · 특성 바꾸기 등은 뺌).
#   새 엔진 효과 (0047): spd_pow (일렉트릭볼 · 자이로볼), fixed (나이트헤드 · 지구던지기 = 레벨, 용의분노 40, 소닉붐 20),
#   double_if (객기 · 베놈쇼크 · 소금물 · 애크러뱃), bond (물수리검: 지우개굴닌자는 위력 20 으로 반드시 3번),
#   vs_def (사이코쇼크류: 상대 방어로 계산), ignore_stg (상대 능력 변화 무시), ignore_ab (상대 특성 무시), crash (빗나가면 반동).
#   설명 = 공식 한국어 기술 설명 (울트라썬·울트라문). 효과를 조금 줄인 기술(묶기 · 교체 등)은 설명을 새로 씀.
#   고르는 기본 기술 4개 (species_moves) 는 예전 그대로 (pick4 에서 새 기술 뺌) → 이미 잡은 포켓몬의 기술이 사라지지 않음.
EVENT_GRENINJA_LINE = 441
_ok_eff = {1, 104, 18, 379, 406, 44, 289, 30, 45, 78, 32, 151, 3, 5, 6, 7, 77, 203, 210, 201, 274, 275, 276, 69, 70, 71, 72, 73, 74, 21, 272, 297,
           139, 140, 277, 141, 183, 219, 205, 230, 4, 49, 199, 254, 263, 270, 81, 2, 67, 68, 50, 168, 34, 200, 33, 133, 215, 372,
           294, 220, 88, 42, 131, 170, 284, 222, 318, 361, 283, 304, 411, 46}
_approx_eff = {385, 393, 394, 402, 373, 374, 229}     # 피해는 그대로, 덧붙은 효과 (묶기 · 소리 막기 · 교체 등) 없음 → 설명을 새로 씀
_skip_eff = {9, 340, 367, 392, 268}                   # 꿈먹기 (잠든 상대만) · 일구기 · 자기장조작 · 어시스트기어 (조건) · 수다
_BAD = re.compile(r"\bif\b|only|turns|switch|ally|allies|gender|item|berry|faint|next turn|charge|type|abilit|HP|weight|field|Spikes|"
                  r"terrain|random|every|average|swap|copies|steal|protect", re.I)
_AIL = {1: 'par', 2: 'slp', 3: 'frz', 4: 'brn', 5: 'psn', 6: 'cnf'}
_STAT = {2: 'atk', 3: 'def', 4: 'spa', 5: 'spd', 6: 'spe', 7: 'acc', 8: 'eva'}
_CAT = {'1': 'status', '2': 'physical', '3': 'special'}
_EN_WORD = {1: '온몸', 2: '격투 기술', 3: '바람', 4: '독', 5: '땅의 힘', 6: '바위', 7: '벌레의 힘', 8: '그림자', 9: '강철', 10: '불꽃', 11: '물',
            12: '풀', 13: '전기', 14: '염동력', 15: '얼음', 16: '용의 힘', 17: '어둠의 힘', 18: '요정의 힘'}
_ALIAS0 = {'메탈크로우': '메탈클로', '깨트리기': '깨뜨리다', '섀도크루': '섀도클로', '드릴부리': '회전부리', '드래곤크루': '드래곤클로',
           '자가재생': 'HP회복', '태만함': '게으름피우기'}   # = 아래 ALIAS


def _ro(w):   # (으)로: 받침 있으면 '으로' (ㄹ 받침은 '로')
    c = w[-1]
    j = (ord(c) - 0xAC00) % 28 if '가' <= c <= '힣' else 0
    return w + ('으로' if j and j != 8 else '로')


def _new_moves_0047():
    mv = {int(r['id']): r for r in rd('moves')}
    meta = {int(r['move_id']): r for r in rd('move_meta')}
    sc = defaultdict(dict)
    for r in rd('move_meta_stat_changes'):
        sc[int(r['move_id'])][_STAT[int(r['stat_id'])]] = int(r['change'])
    prose = {int(r['move_effect_id']): r['short_effect'] for r in rd('move_effect_prose') if r['local_language_id'] == '9'}
    ko, ko_id = {}, {}
    for r in rd('move_names'):
        if r['local_language_id'] == KO:
            ko[int(r['move_id'])] = ' '.join(r['name'].split())
            ko_id.setdefault(' '.join(r['name'].split()), int(r['move_id']))
    fl = {}
    for r in rd('move_flavor_text'):
        if r['language_id'] == KO and r['version_group_id'] == '18':
            fl[int(r['move_id'])] = ' '.join(r['flavor_text'].split())
    pids = set(PID.values())
    used = defaultdict(int)
    for r in rd('pokemon_moves'):
        if r['version_group_id'] in ('17', '18') and r['pokemon_move_method_id'] in ('1', '4') and int(r['pokemon_id']) in pids:
            used[int(r['move_id'])] += 1
    have_names = {m['name'] for m in GB.M} | {_ALIAS0.get(m['name'], m['name']) for m in GB.M}
    have_ids = {ko_id.get(n) for n in have_names}
    out = []
    for i in sorted(mv):
        r = mv[i]
        if i > 742 or int(r['generation_id']) > 7 or i in have_ids or not used[i] or int(r['type_id']) > 18 or i not in meta:
            continue
        e_id = int(r['effect_id'])
        m = meta[i]
        cat_id = int(m['meta_category_id'])
        ail = int(m['meta_ailment_id'])
        ok = e_id in _ok_eff or e_id in _approx_eff or (cat_id in (1, 2, 3, 4, 6, 7, 8) and not _BAD.search(prose.get(e_id, '')) and 0 <= ail <= 6)
        if not ok or e_id in _skip_eff:
            continue
        cat = _CAT[r['damage_class_id']]
        name = ko[i]
        assert name not in have_names, name
        eff = {}
        chance = None
        if 1 <= ail <= 6 and cat_id in (1, 4):
            eff['foe_status'] = _AIL[ail]
            ch = int(m['ailment_chance'] or 0) or 100
            if cat != 'status' and ch < 100:
                chance = ch
        if int(m['flinch_chance'] or 0):
            eff['flinch'] = int(m['flinch_chance'])
        if sc[i] and cat_id in (2, 6, 7):
            mine = cat_id == 7 or (cat_id == 2 and int(r['target_id']) in (4, 5, 7, 13))
            eff['self' if mine else 'foe'] = dict(sc[i])
            s_ch = int(m['stat_chance'] or 0) or 100
            if cat != 'status':
                chance = s_ch if chance is None else max(chance, s_ch)
        if cat != 'status' and ('self' in eff or 'foe' in eff or 'foe_status' in eff):
            eff['chance'] = chance or 100
        crit = int(m['crit_rate'] or 0)
        if crit >= 3:
            eff['always_crit'] = True
        elif crit >= 1:
            eff['high_crit'] = True
        dr = int(m['drain'] or 0)
        if dr > 0:
            eff['drain'] = dr
        elif dr < 0:
            eff['recoil'] = round(100 / -dr)
        if cat_id == 3 and int(m['healing'] or 0) > 0:
            eff['heal'] = int(m['healing'])
        if e_id == 81:
            eff['recharge'] = True
        if m['min_hits']:
            lo, hi = int(m['min_hits']), int(m['max_hits'])
            eff['hits'] = 5 if (lo, hi) == (2, 5) else hi
        # 0047 새 엔진 효과
        if e_id in (294, 220):
            eff['spd_pow'] = 'electro' if e_id == 294 else 'gyro'
        if e_id in (88, 42, 131):
            eff['fixed'] = {88: 'lv', 42: 40, 131: 20}[e_id]
        if e_id in (170, 284, 222, 318):
            eff['double_if'] = {170: 'self_st', 284: 'foe_psn', 222: 'foe_half', 318: 'no_item'}[e_id]
        if e_id == 361:
            eff['bond'] = {'line': EVENT_GRENINJA_LINE, 'hits': 3, 'power': 20}
        if e_id == 283:
            eff['vs_def'] = True
        if e_id == 304:
            eff['ignore_stg'] = True
        if e_id == 411:
            eff['ignore_ab'] = True
        if e_id == 46:
            eff['crash'] = 50
        power = int(r['power']) if r['power'] and cat != 'status' else 0
        acc = int(r['accuracy']) if r['accuracy'] else None
        if cat == 'status':
            if not eff:
                continue
            kind = 'defense' if eff.get('heal') or ('self' in eff and set(eff['self']) <= {'def', 'spd', 'eva'}) else 'status'
        else:
            kind = 'attack'
        word = _ro(_EN_WORD[int(r['type_id'])]) + ' 공격한다.'
        if e_id in _approx_eff or not fl.get(i):
            desc = word
        else:
            desc = fl[i]
            if eff.get('chance') and eff['chance'] < 100:
                desc += f" ({eff['chance']}% 확률)"
            elif 'flinch' in eff and eff['flinch'] < 100:
                desc += f" (풀죽음 {eff['flinch']}% 확률)"
            if e_id == 361:
                desc += ' 지우개굴닌자가 쓰면 위력 20으로 반드시 3번 공격한다.'
        out.append(dict(name=name, type=TYPE_KO[int(r['type_id'])], cat=cat, kind=kind, power=power, acc=acc, pp=int(r['pp'] or 10),
                        prio=int(r['priority'] or 0), effect=eff, desc=desc))
    return out


NEW_0047 = []
for _m in _new_moves_0047():
    GB.M.append(_m)
    GB.MOVE_ID[_m['name']] = max(GB.MOVE_ID.values()) + 1
    NEW_0047.append(_m['name'])
for _m in GB.M:     # 사이코쇼크 (0047): 특수 기술이지만 상대의 방어로 계산 (실제 효과)
    if _m['name'] == '사이코쇼크':
        _m['effect'] = {'vs_def': True}
        _m['desc'] = '신비한 염동력을 실체화하여 상대를 공격한다. 물리적인 데미지를 준다.'

# ── 기술: gen_battle_data 의 247개를 실제 자료로 ──
MV_KO = {}
for r in rd('move_names'):
    if r['local_language_id'] == KO:
        MV_KO.setdefault(' '.join(r['name'].split()), int(r['move_id']))
MOVES_CSV = {int(r['id']): r for r in rd('moves')}
ALIAS = {'메탈크로우': '메탈클로', '깨트리기': '깨뜨리다', '섀도크루': '섀도클로', '드릴부리': '회전부리', '드래곤크루': '드래곤클로',
         '자가재생': 'HP회복', '태만함': '게으름피우기'}   # 옛 표기 → 공식 한국어 이름 (게임에도 공식 이름으로 넣음)
MV_REAL = {}
missing = []
for m in GB.M:
    mid = MV_KO.get(ALIAS.get(m['name'], m['name']))
    if mid is None:
        missing.append(m['name'])
        continue
    MV_REAL[m['name']] = mid
CAT = {'1': 'status', '2': 'physical', '3': 'special'}


def real_move(m):
    """효과·설명은 그대로, 타입·분류·위력·명중·PP·우선도는 실제 값."""
    mid = MV_REAL.get(m['name'])
    if mid is None:
        return dict(m)
    r = MOVES_CSV[mid]
    x = dict(m)
    x['official'] = ALIAS.get(m['name'], m['name'])
    x['type'] = TYPE_KO[int(r['type_id'])] if int(r['type_id']) <= 18 else '노말'
    cat = CAT[r['damage_class_id']]
    if m['kind'] == 'attack' and cat != 'status':
        x['cat'] = cat
        if r['power']:
            x['power'] = int(r['power'])
    if r['accuracy']:
        x['acc'] = None if m['acc'] is None else int(r['accuracy'])
    if r['pp']:
        x['pp'] = int(r['pp'])
    x['prio'] = int(r['priority'] or 0)
    return x


_names = {m['name'] for m in GB.M}
DUP = {old: new for old, new in ALIAS.items() if new in _names}      # 옛 표기 기술이 공식 이름 기술과 같은 것 → 하나로 합침
MOVES = [real_move(m) for m in GB.M if m['name'] not in DUP]


def MID(name):
    return GB.MOVE_ID[DUP.get(name, name)]


MV = {m['name']: m for m in MOVES}
for _o, _n in DUP.items():
    MV[_o] = MV[_n]
MID_TO_NAME = {mid: n for n, mid in MV_REAL.items()}

# 실제로 배우는 기술 (1~7세대 게임 전체: 레벨·기술머신·가르침·알)
LEARN_ANY = defaultdict(set)
LEVEL = defaultdict(dict)          # pokemon id → {기술 이름: 레벨} (가장 최근 게임 기준)
VG_ORDER = {str(i): i for i in range(1, 19)}
best_vg = defaultdict(dict)
for r in rd('pokemon_moves'):
    vg = r['version_group_id']
    if vg not in VG_ORDER or vg in ('12', '13'):
        continue
    mid = int(r['move_id'])
    n = MID_TO_NAME.get(mid)
    if not n:
        continue
    pid = int(r['pokemon_id'])
    LEARN_ANY[pid].add(n)
    if r['pokemon_move_method_id'] == '1':
        v = int(vg)
        if best_vg[pid].get(n, 0) <= v:
            best_vg[pid][n] = v
            LEVEL[pid][n] = max(1, int(r['level'] or 1))


def learnable(sid):
    return LEARN_ANY[PID[sid]]


# ── 고르는 기술 4개: 공격 2 (자속 + 다른 타입) + 상태 1 + 방어 1 ──
def score(m, phys):
    good = (m['cat'] == 'physical') == phys
    return (m['power'] or 0) * ((m['acc'] or 100) / 100) * (1 if good else 0.6)


def pick4(sid, stage, n_stages):
    st = stats_of(sid)
    phys = st[1] >= st[3]
    ts = types_of(sid)
    if sid == DITTO:          # 메타몽: 실제처럼 변신 하나뿐 (0039)
        return ['변신']
    if sid in EVENT_DEX:      # 이벤트 포켓몬 (0044): 정해 둔 4개
        return list(EVENT_DEX[sid][6])
    can = [MV[n] for n in sorted(learnable(sid)) if n in MV and n not in GB.SIGNATURE and n not in NEW_MOVES and n not in NEW_0047]
    cap = 999 if stage == n_stages else (70 if stage == 1 and n_stages >= 2 else 95)
    atk = [m for m in can if m['kind'] == 'attack' and (m['power'] or 0) <= cap and (m['acc'] or 100) >= 70]
    stab = sorted((m for m in atk if m['type'] in ts), key=lambda m: (-score(m, phys), m['name']))
    out = []
    if stab:
        out.append(stab[0]['name'])
    else:   # 배우는 자속기가 247개 안에 없으면: 같은 타입의 기술 중 위력이 알맞은 것
        pool = sorted((m for m in MOVES if m['kind'] == 'attack' and m['type'] == ts[0] and m['name'] not in GB.SIGNATURE and m['name'] not in NEW_0047
                       and (m['power'] or 0) <= cap), key=lambda m: (-score(m, phys), m['name']))
        out.append((pool or [MV['몸통박치기']])[0]['name'])
    first_type = MV[out[0]]['type']
    cov = sorted((m for m in atk if m['type'] != first_type and m['name'] not in out), key=lambda m: (-score(m, phys), m['name']))
    if len(ts) > 1:        # 두 번째 타입 자속기를 먼저
        cov.sort(key=lambda m: (m['type'] != ts[1], -score(m, phys), m['name']))
    out.append((cov[0] if cov else MV['몸통박치기' if '몸통박치기' not in out else '전광석화'])['name'])
    stat = sorted((m for m in can if m['kind'] == 'status'), key=lambda m: (m['type'] not in ts, m['name']))
    out.append(stat[0]['name'] if stat else '울음소리')
    dfn = sorted((m for m in can if m['kind'] == 'defense'), key=lambda m: (m['name'] != '방어', m['type'] not in ts, m['name']))
    out.append(dfn[0]['name'] if dfn else '방어')
    return out


# ── 기술머신: 타입마다 강한 물리·특수 1개씩 + 누구나 쓰는 기술 ──
def tm_list():
    out = []
    for t in REAL_TYPES:
        atk = sorted((m for m in MOVES if m['type'] == t and m['kind'] == 'attack' and m['name'] not in GB.SIGNATURE and m['name'] not in NEW_0047
                      and 70 <= (m['power'] or 0) <= 120
                      and (m['acc'] or 100) >= 85), key=lambda m: (-((m['power'] or 0) * (m['acc'] or 100)), m['name']))
        out += [m['name'] for m in [x for x in atk if x['cat'] == 'physical'][:1] + [x for x in atk if x['cat'] == 'special'][:1]]
    out += [n for n in GB.TM_GENERAL if n in MV]
    out = list(dict.fromkeys(out))
    assert len(out) == 51, len(out)          # 기술머신01~51 은 예전 그대로 (가방의 tmNN 이 같은 기술)
    return out + [n for n in NEW_TMS_0047 if n in MV]     # 0047: 7세대 기술머신 중 새 기술 → 기술머신52~


NEW_TMS_0047 = ['객기', '유턴', '베놈쇼크', '차지빔', '애크러뱃', '로킥', '자이로볼', '세차게휘두르기', '스마트혼']
TMS = tm_list()

# ── 물건: 실제 포켓몬 물건 ──
BOOST = [('노말', '실크스카프'), ('불꽃', '목탄'), ('물', '신비의물방울'), ('풀', '기적의씨'), ('전기', '자석'), ('얼음', '녹지않는얼음'),
         ('격투', '검은띠'), ('독', '독바늘'), ('땅', '부드러운모래'), ('비행', '예리한부리'), ('에스퍼', '휘어진스푼'), ('벌레', '은빛가루'),
         ('바위', '딱딱한돌'), ('고스트', '저주의부적'), ('드래곤', '용의이빨'), ('악', '검은안경'), ('강철', '금속코트'), ('페어리', '요정깃털')]
ITEM_ICON = {}   # key → PokeAPI 물건 그림 이름 (sprites/items/<name>.png)


def item_rows():
    icon_en = {'실크스카프': 'silk-scarf', '목탄': 'charcoal', '신비의물방울': 'mystic-water', '기적의씨': 'miracle-seed', '자석': 'magnet',
               '녹지않는얼음': 'never-melt-ice', '검은띠': 'black-belt', '독바늘': 'poison-barb', '부드러운모래': 'soft-sand', '예리한부리': 'sharp-beak',
               '휘어진스푼': 'twisted-spoon', '은빛가루': 'silver-powder', '딱딱한돌': 'hard-stone', '저주의부적': 'spell-tag', '용의이빨': 'dragon-fang',
               '검은안경': 'black-glasses', '금속코트': 'metal-coat', '요정깃털': 'fairy-feather'}
    I = []
    for i, (t, n) in enumerate(BOOST):
        k = f'boost{i + 1:02d}'
        ITEM_ICON[k] = icon_en[n]
        I.append((k, n, 'hold', f'지니게 하면 {t} 타입 기술의 위력이 1.2배가 된다.', {'boost': t}, {'place': 3, 'battle': 2}))
    extra = [
        ('glasses', '광각렌즈', 'wide-lens', 'hold', '지니게 하면 기술의 명중률이 조금 오른다 (1.1배).', {'acc': 110}, {'place': 3, 'battle': 2}),
        ('lucky', '초점렌즈', 'scope-lens', 'hold', '지니게 하면 급소에 맞히기 쉬워진다.', {'crit': 1}, {'place': 2, 'battle': 2}),
        ('choco', '자뭉열매', 'sitrus-berry', 'hold', 'HP가 절반 이하가 되면 먹어서 최대 HP의 1/4을 회복한다. 배틀마다 한 번.', {'pinch_heal': 25}, {'place': 4, 'battle': 2}),
        ('cushion', '먹다남은음식', 'leftovers', 'hold', '턴이 끝날 때마다 최대 HP의 1/16을 회복한다.', {'leftovers': 16}, {'place': 2, 'battle': 2}),
        ('clock', '선제공격손톱', 'quick-claw', 'hold', '가끔(20%) 상대보다 먼저 움직일 수 있다.', {'quick': 20}, {'place': 2, 'battle': 2}),
        ('mask', '복슝열매', 'pecha-berry', 'hold', '지니고 있으면 독 상태가 되지 않는다.', {'immune': 'psn'}, {'place': 2}),
        ('hotpack', '복분열매', 'aspear-berry', 'hold', '지니고 있으면 얼음 상태가 되지 않는다.', {'immune': 'frz'}, {'place': 2}),
        ('bandage', '상처약', 'potion', 'med', '배틀 중에 쓰면 HP를 최대 HP의 30% 회복한다.', {'heal': 30}, {'place': 8, 'battle': 6, 'practice': 8, 'quiz': 3}),
        ('ointment', '고급상처약', 'super-potion', 'med', '배틀 중에 쓰면 HP를 최대 HP의 60% 회복한다.', {'heal': 60}, {'place': 4, 'battle': 5, 'practice': 4, 'quiz': 2}),
        ('iv', '회복약', 'full-restore', 'med', '배틀 중에 쓰면 HP와 상태 이상을 모두 회복한다.', {'heal': 100, 'cure': True}, {'place': 1, 'battle': 2, 'raid': 3}),
        ('mint', '만병통치제', 'full-heal', 'med', '배틀 중에 쓰면 상태 이상과 혼란을 모두 고친다.', {'cure': True}, {'place': 5, 'battle': 3, 'practice': 4, 'quiz': 2}),
        ('energy', 'PP에이드', 'elixir', 'med', '배틀 중에 쓰면 모든 기술의 PP가 10씩 돌아온다.', {'pp': 10}, {'place': 3, 'battle': 3, 'practice': 2}),
        ('firstaid', '기력의조각', 'revive', 'med', '배틀 중에 쓰면 기절한 포켓몬이 HP 절반으로 되살아난다.', {'revive': 50}, {'place': 1, 'battle': 2, 'raid': 2}),
        ('candy', '이상한사탕', 'rare-candy', 'tool', '포켓몬 하나의 레벨이 1 오른다.', {'level': 1}, {'place': 1, 'battle': 2, 'quiz': 3, 'raid': 4}),
    ]
    for k, n, ic, pk, d, e, dr in extra:
        ITEM_ICON[k] = ic
        I.append((k, n, pk, d, e, dr))
    for i, n in enumerate(TMS):
        k = f'tm{i + 1:02d}'
        ITEM_ICON[k] = 'tm-' + {v: k2 for k2, v in TYPE_EN.items()}[MV[n]['type']]
        I.append((k, f'기술머신{i + 1:02d}', 'tm', f"{MV[n].get('official', n)}: {MV[n]['desc']}", {}, {'place': 1, 'quiz': 3, 'battle': 1}, n))
    for i, n in enumerate(GB.SIGNATURE):
        k = f'sp{i + 1:02d}'
        ITEM_ICON[k] = 'tm-' + {v: k2 for k2, v in TYPE_EN.items()}[MV[n]['type']]
        I.append((k, f'특별 기술머신{i + 1:02d}', 'tm', f"{MV[n].get('official', n)}: {MV[n]['desc']} (전설의 기술 — 누구나 배울 수 있다)", {}, {'raid': 1}, n))
    for i, n in enumerate(GB.PERMANENT_TM):
        k = f'pm{i + 1:02d}'
        ITEM_ICON[k] = 'tm-' + {v: k2 for k2, v in TYPE_EN.items()}[MV[n]['type']]
        I.append((k, f'영구 기술머신{i + 1:02d}', 'tm', f"{MV[n].get('official', n)}: {MV[n]['desc']} (써도 없어지지 않는다 — 여러 포켓몬에게 가르칠 수 있다)",
                  {'permanent': True}, {'raid': 0.4, 'battle': 0.15}, n))
    return [x if len(x) == 7 else x + (None,) for x in I]


TYPE_EN = {r['identifier']: TYPE_KO[int(r['id'])] for r in rd('types') if int(r['id']) <= 18}

# 시간표 칸 (배틀 필드, 0039): 그 시간에 시작한 배틀의 날씨 · 필드 (실제 포켓몬 효과, 배틀 내내 바탕)
#   sun 쾌청 · rain 비 · sand 모래바람 · hail 싸라기눈 · electric 일렉트릭필드 · grassy 그래스필드 · misty 미스트필드 · psychic 사이코필드
FIELDS = [
    {'from': '08:00', 'to': '10:00', 'name': '아침 조회', 'env': 'sun'},          # 아침 햇살
    {'from': '10:00', 'to': '12:00', 'name': '오전 수업', 'env': 'psychic'},      # 머리 쓰는 시간
    {'from': '12:00', 'to': '13:30', 'name': '점심시간', 'env': 'grassy'},        # 잔디밭에서 쉬기
    {'from': '13:30', 'to': '16:00', 'name': '오후 수업', 'env': 'electric'},     # 졸면 안 됨 (잠듦 방지)
    {'from': '16:00', 'to': '18:30', 'name': '방과후', 'env': 'sand'},            # 운동장 흙먼지
    {'from': '18:30', 'to': '23:00', 'name': '야간 자율학습', 'env': 'misty'},     # 밤안개
]


def q(s):
    return 'null' if s is None else "'" + str(s).replace("'", "''") + "'"


def main():
    print('기술 이름이 PokeAPI 에 없는 것:', missing)
    lines_sql, species_rows, sm_rows, learn_rows, sprites = [], [], [], [], {}
    line_ids = sorted(LINE_PATH)
    for l in line_ids:
        p = LINE_PATH[l]
        n = len(p)
        btype_line = '/'.join(types_of(p[-1]))
        lines_sql.append((l, len(p), rarity_of(l, p), btype_line, l >= 83 and l not in EVENT_LINE))
        lv_line = {}
        evl = evo_levels(p)
        for st, sid in enumerate(p, start=1):
            h, w = hw(sid)
            species_rows.append((sp_id(l, st), l, st, NAME[sid], GENUS[sid], flavor(sid), h, w, '/'.join(types_of(sid)), stats_of(sid), sid, evl[st - 1], sid in EVO_ITEM,
                                 abilities_of(sid)))
            mv4 = pick4(sid, st, n)
            assert len(set(mv4)) == (1 if sid == DITTO else 4), (sid, mv4)
            for k, x in enumerate(mv4):
                sm_rows.append((sp_id(l, st), k + 1, MID(x)))
            for x, lv in LEVEL[PID[sid]].items():
                if x in GB.SIGNATURE:
                    continue
                lv_line[x] = min(lv_line.get(x, 999), lv)
            for x in mv4:                   # 고른 기술은 꼭 배울 수 있게
                lv_line.setdefault(x, 1 if st == 1 else 5 + 15 * (st - 1))
            sprites[sp_id(l, st)] = sid
        for bid, bl, st, sid, par, ev, item, k in BRANCHES:      # 갈래 종 (0037): 같은 계열 안에
            if bl != l:
                continue
            h, w = hw(sid)
            species_rows.append((bid, l, st, NAME[sid], GENUS[sid], flavor(sid), h, w, '/'.join(types_of(sid)), stats_of(sid), sid, ev, item, abilities_of(sid)))
            mv4 = pick4(sid, st, st if not CHILD.get(sid) else 3)
            assert len(set(mv4)) == 4, (sid, mv4)
            for kk, x in enumerate(mv4):
                sm_rows.append((bid, kk + 1, MID(x)))
            for x, lv in LEVEL[PID[sid]].items():
                if x in GB.SIGNATURE:
                    continue
                lv_line[x] = min(lv_line.get(x, 999), lv)
            for x in mv4:
                lv_line.setdefault(x, 5 + 15 * (st - 1))
            sprites[bid] = sid
        for x, lv in sorted(lv_line.items()):
            learn_rows.append((l, MID(x), lv, 'level'))
        can = set().union(*(learnable(s) for s in p + [b[3] for b in BRANCHES if b[1] == l]))
        for x in TMS:
            if x in can or MV[x]['type'] == '노말' and x in ('방어', '스피드스타', '그림자분신', '잠자기'):
                learn_rows.append((l, MID(x), 0, 'tm'))
    items = item_rows()
    # ── SQL ──
    S = ['-- GENERATED by tools/gen_pokemon.py — 진짜 포켓몬 (0032). migration 0032 다음에 실행 (사람이 없을 때).', 'begin;']
    S.append('delete from public.species_moves where true; delete from public.learnset where true; delete from public.type_chart where true;')
    S.append('insert into public.types (name, sort) values ' + ', '.join(f'({q(t)}, {i})' for i, t in enumerate(REAL_TYPES))
             + ' on conflict (name) do update set sort = excluded.sort;')
    S.append('insert into public.moves (id, name, type, category, kind, power, accuracy, pp, priority, effect, description) values')
    S.append(',\n'.join(f" ({MID(m['name'])}, {q(m.get('official', m['name']))}, {q(m['type'])}, {q(m['cat'])}, {q(m['kind'])}, {m['power'] or 0}, "
                        f"{'null' if m['acc'] is None else m['acc']}, {m['pp']}, {m['prio']}, {q(json.dumps(m['effect'], ensure_ascii=False))}, {q(m['desc'])})"
                        for m in MOVES))
    S.append('on conflict (id) do update set name = excluded.name, type = excluded.type, category = excluded.category, kind = excluded.kind, '
             'power = excluded.power, accuracy = excluded.accuracy, pp = excluded.pp, priority = excluded.priority, effect = excluded.effect, '
             'description = excluded.description;')
    # 계열: 선생님·특별 계열은 그대로 두고 단계·희귀도·타입만, 야생 계열은 새로
    S.append('insert into public.lines (id, teacher, subject, rarity, active, max_stage, btype, bonus, mythic, secret) values')
    S.append(',\n'.join(f" ({l}, '야생 포켓몬', '야생', {q(r)}, true, {n}, {q(bt)}, false, false, false)" for l, n, r, bt, wild in lines_sql if wild))
    S.append('on conflict (id) do update set max_stage = excluded.max_stage, rarity = excluded.rarity, btype = excluded.btype;')
    S.append('update public.lines l set max_stage = v.n, rarity = v.r, btype = v.bt from (values ' + ', '.join(
        f'({l}, {n}, {q(r)}, {q(bt)})' for l, n, r, bt, wild in lines_sql if not wild and l not in EVENT_LINE) + ') v(id, n, r, bt) where l.id = v.id;')
    S.append('-- 이벤트 포켓몬 (0044): 이상한 소포로만. bonus = 도감 수에 안 셈 · 모든 무작위 풀에서 빠짐, legend_src gift')
    S.append('insert into public.lines (id, teacher, subject, rarity, active, max_stage, btype, bonus, mythic, secret, ultra, legend_src) values '
             + ', '.join(f"({l}, '이벤트 포켓몬', '야생', {q(r)}, true, {n}, {q(bt)}, true, false, false, false, 'gift')"
                         for l, n, r, bt, wild in lines_sql if l in EVENT_LINE)
             + ' on conflict (id) do update set teacher = excluded.teacher, subject = excluded.subject, rarity = excluded.rarity, max_stage = excluded.max_stage,'
             ' btype = excluded.btype, bonus = true, mythic = false, secret = false, ultra = false, legend_src = excluded.legend_src;')
    S.append("-- 예전 데이터의 '비밀 몬스터' (계열 37 = 뮤) → 포켓몬 이름으로 (도감 상세 '정체' 칸에 보임)")
    S.append("update public.lines set teacher = '비밀 포켓몬' where id = 37 and teacher = '비밀 몬스터';")
    S.append(f'delete from public.lines where id > {max(line_ids)} and id < 1000;   -- 0052: 1000+ = 폼 계열 (일반 폼 복사본 · 운영자가 만든 선생님 폼) 은 남김')
    abr = ability_rows([r[10] for r in species_rows])
    S.append('-- 특성 (0039): 7세대 기준 한국어 이름 · 설명 (PokeAPI)')
    S.append('insert into public.abilities (key, name, description) values ' + ',\n'.join(f'({q(k)}, {q(n)}, {q(d)})' for k, n, d in abr)
             + ' on conflict (key) do update set name = excluded.name, description = excluded.description;')
    S.append('insert into public.species (id, line_id, stage, name, category, flavor, height, weight, btype, hp, atk, def, spa, spd, spe, dex, evo_lv, evo_item, '
             'abilities, hidden_ability) values')
    S.append(',\n'.join(f" ({i}, {l}, {st}, {q(nm)}, {q(cat)}, {q(fl)}, {q(h)}, {q(w)}, {q(bt)}, {', '.join(map(str, v))}, {EVENT_REAL_DEX.get(dex, dex)}, {ev if ev else 'null'}, "
                        f"{'true' if it else 'false'}, array[{', '.join(q(x) for x in ab[0])}]::text[], {q(ab[1])})"
                        for i, l, st, nm, cat, fl, h, w, bt, v, dex, ev, it, ab in species_rows))
    S.append('on conflict (id) do update set line_id = excluded.line_id, stage = excluded.stage, name = excluded.name, category = excluded.category, '
             'flavor = excluded.flavor, height = excluded.height, weight = excluded.weight, btype = excluded.btype, hp = excluded.hp, atk = excluded.atk, '
             'def = excluded.def, spa = excluded.spa, spd = excluded.spd, spe = excluded.spe, dex = excluded.dex, evo_lv = excluded.evo_lv, evo_item = excluded.evo_item, '
             'abilities = excluded.abilities, hidden_ability = excluded.hidden_ability;')
    S.append('-- 단계가 줄어든 계열: 남는 단계 줄은 (기록이 가리키지 않으면) 지우고, 가리키면 마지막 단계와 똑같이')
    S.append('delete from public.species s using public.lines l where l.id = s.line_id and s.stage > l.max_stage'
             ' and not exists (select 1 from public.tickets t where t.result_species = s.id or t.fixed_species = s.id)'
             ' and not exists (select 1 from public.raids r where r.species_id = s.id)'
             ' and not exists (select 1 from public.raid_encounters e where e.species_id = s.id);')
    S.append('update public.species s set name = x.name, category = x.category, flavor = x.flavor, height = x.height, weight = x.weight, '
             'btype = x.btype, hp = x.hp, atk = x.atk, def = x.def, spa = x.spa, spd = x.spd, spe = x.spe, dex = x.dex, evo_lv = x.evo_lv, evo_item = x.evo_item, sprite = x.sprite, sprite_shiny = x.sprite_shiny, abilities = x.abilities, hidden_ability = x.hidden_ability '
             'from public.lines l, public.species x where l.id = s.line_id and s.stage > l.max_stage and x.line_id = s.line_id and x.stage = l.max_stage;')
    S.append('-- 단계가 줄어든 계열: 이미 잡은 것은 마지막 단계로')
    S.append('update public.collection c set stage = l.max_stage from public.lines l where l.id = c.line_id and c.stage > l.max_stage;')
    S.append('-- 갈래 진화 (0037): 진화 길 전부 (곧은 진화 + 갈래). 진화할 때 서버가 이것만 봄')
    S.append('delete from public.evolutions where true;')
    S.append('insert into public.evolutions (from_species, to_species, how, lv, sort) values ' + ',\n'.join(
        f"({a}, {b}, {q(hw_)}, {lv if lv else 'null'}, {k})" for a, b, hw_, lv, k in evolutions_rows()) + ';')
    S.append('insert into public.species_moves (species_id, slot, move_id) values ' + ',\n'.join(f'({a}, {b}, {c})' for a, b, c in sm_rows) + ';')
    S.append('insert into public.learnset (line_id, move_id, lv, how) values ' + ',\n'.join(f"({a}, {b}, {c}, {q(d)})" for a, b, c, d in learn_rows)
             + ' on conflict do nothing;')
    S.append('insert into public.items (key, name, pocket, description, effect, drops, move_id, sort) values')
    S.append(',\n'.join(f" ({q(k)}, {q(n)}, {q(pk)}, {q(d)}, {q(json.dumps(e, ensure_ascii=False))}, {q(json.dumps(dr))}, "
                        f"{MID(mvn) if mvn else 'null'}, {i})" for i, (k, n, pk, d, e, dr, mvn) in enumerate(items)))
    S.append('on conflict (key) do update set name = excluded.name, pocket = excluded.pocket, description = excluded.description, '
             'effect = excluded.effect, drops = excluded.drops, move_id = excluded.move_id, sort = excluded.sort;')
    S.append('delete from public.items where key not in (' + ', '.join(q(x[0]) for x in items) + ');')
    S.append(f"update public.settings set value = {q(json.dumps(FIELDS, ensure_ascii=False))}::jsonb, updated_at = now() where key = 'battle_fields';")
    for o, n in DUP.items():     # 합친 기술: 학생 몬스터가 기억하는 번호도 바꿈
        S.append(f'update public.collection set moves = array_replace(moves, {GB.MOVE_ID[o]}, {GB.MOVE_ID[n]}), '
                 f'learned = array_replace(learned, {GB.MOVE_ID[o]}, {GB.MOVE_ID[n]}) where {GB.MOVE_ID[o]} = any(moves) or {GB.MOVE_ID[o]} = any(learned);')
    S.append('delete from public.moves where id in (' + ', '.join(str(GB.MOVE_ID[o]) for o in DUP) + ');')
    S.append('delete from public.types where name not in (' + ', '.join(q(t) for t in REAL_TYPES) + ');')
    S.append('insert into public.type_chart (atk, def, mult) values ' + ', '.join(
        f'({q(a)}, {q(d)}, {m:g})' for (a, d), m in sorted(CHART.items()) if m != 1) + ';')
    S.append('-- 특성 (0039): 종의 특성 목록이 바뀌었을 수 있음 → 포켓몬마다 다시 맞춤 (트리거 _col_ability, 자리 ability_slot 은 그대로)')
    S.append('update public.collection set ability = null where true;')
    S.append('-- 0052 폼: 선생님 계열의 일반 폼 복사본 (1000+) · 가족 · 이벤트 폼을 다시 맞춤 (0052 를 넣은 뒤에만 — 함수가 없으면 건너뜀)')
    S.append("do $$ begin if to_regproc('public._forms_build') is not null then perform public._forms_build(); end if; end $$;")
    S.append('commit;')
    out = os.path.join(ROOT, 'supabase', 'seed_pokemon.sql')
    open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(S) + '\n')
    # 그림 올리기용 표 (tools/upload_pokemon_sprites.mjs): species.id → 전국도감 번호 · 영어 이름
    ident = {int(r['id']): r['identifier'] for r in rd('pokemon_species') if int(r['id']) <= MAXDEX and int(r['id']) not in REMOVED_DEX}
    forms = {}                                   # 이벤트 포켓몬 (0044): 도감 번호 → smogon gen5 그림 이름 (s<이름>.png, 색이 다른 것 s<이름>-s.png)
    for e in EVENT:
        ident[e[0]] = POKE[e[0]]['identifier']
        forms[str(e[0])] = e[7]
    json.dump({'species': {str(k): v for k, v in sorted(sprites.items())}, 'ident': {str(k): v for k, v in sorted(ident.items())}, 'items': ITEM_ICON,
               'forms': forms},
              open(os.path.join(ROOT, 'tools', 'pokemon_sprites.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'갈래 종 {len(BRANCHES)}: ' + ', '.join(f"{NAME[b[3]]}({b[0]}, 계열 {b[1]} {b[2]}단계, {'돌' if b[6] else 'Lv.' + str(b[5])})" for b in BRANCHES))
    print(f'{out}: lines {len(lines_sql)} (wild {sum(1 for x in lines_sql if x[4])}), species {len(species_rows)}, '
          f'moves {len(MOVES)}, learn {len(learn_rows)}, items {len(items)} (TM {len(TMS)})')
    for l in list(range(1, 6)) + [20, 35, 36, 41, 42, 77, 79, 83, 84, 439] + [e[1] for e in EVENT]:
        print(' ', l, [NAME[s] for s in LINE_PATH[l]], evo_levels(LINE_PATH[l]), lines_sql[line_ids.index(l)][2:4])


if __name__ == '__main__':
    main()
