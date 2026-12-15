"""선생님 얼굴 직접 조정 도구 (이 PC 에서만 열림: http://127.0.0.1:8150).

  python tools/face_adjust.py          # 서버를 켜고 브라우저를 엶 (얼굴조정.bat 이 이것을 실행)

화면 (tools/face_adjust.html):
  - 왼쪽 목록에서 포켓몬을 고르고, 가운데에서 얼굴을 끌어 옮기고 · 휠/슬라이더로 크기 · 회전 슬라이더로 돌리기
  - [저장] → tools/teacher_face_anchors.json 에 값 (cx, cy, fw, rot, use, flip) 을 쓰고, 그 종의 최종 그림 (보통 + 반짝이) 을 다시 만듦
  - [서버에 올리기] → 운영자 아이디 · 비밀번호를 그 화면에 넣으면 저장한 종만 올림 (tools/upload_teacher_faces.mjs --hd)
사진 · 이름 · 결과 그림은 저장소 밖 (<private>/teachers) 에만 있음. 이 도구는 127.0.0.1 에만 열려서 다른 기기에서는 못 봄.
"""
import io, json, math, os, re, subprocess, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teacher_portrait as tp
from teacher_face_v2 import load_index, base_sprite, on_canvas, ROOT, ANCHORS, CELL
from PIL import Image

PORT = int(os.environ.get('FACE_ADJUST_PORT', 8150))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(tp.TEACH, 'out_hd')
PENDING = os.path.join(OUT, '_pending.json')                       # 저장했지만 아직 안 올린 종
ORIG = os.path.join(tp.TEACH, 'teacher_face_anchors.orig.json')     # 처음 값 (되돌리기용)
MANUAL = ('cx', 'cy', 'fw', 'use', 'flip')
PREVIEW_FW = 360                                                    # 미리보기 머리 그림의 얼굴 폭 (px)

LOCK = threading.Lock()
faces = json.load(open(os.path.join(tp.TEACH, 'faces.json'), encoding='utf-8'))
rows = json.load(open(os.path.join(tp.TEACH, 'teacher_lines.json'), encoding='utf-8'))
ROW = {r['sp']: r for r in rows}
idx = load_index()
_heads = {}
_png = {}

def anchors():
    return json.load(open(ANCHORS, encoding='utf-8'))

def save_anchors(a):
    tmp = ANCHORS + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(a, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ANCHORS)

if not os.path.exists(ORIG):
    json.dump(anchors(), open(ORIG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def pending():
    try: return set(json.load(open(PENDING, encoding='utf-8')))
    except Exception: return set()

def set_pending(s):
    json.dump(sorted(s), open(PENDING, 'w', encoding='utf-8'))

def heads(name):
    if name not in _heads:
        _heads[name] = {k: tp.head_cut(name, faces[name], k) for k in ('front', 'side') if faces[name].get(k)}
    return _heads[name]

def png(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

def auto_layout(sp, adj):
    """저장한 값이 없을 때: 자동 규칙으로 정해지는 자리 · 크기 (빠르게 Z=4 로 계산)."""
    with LOCK:
        z = tp.Z; tp.Z = 4
        try:
            tp.compose(base_sprite(idx, [sp, ROW[sp].get('form_of')]), heads(ROW[sp]['teacher']), {k: v for k, v in adj.items() if k not in MANUAL})
            return dict(tp.compose.last)
        finally:
            tp.Z = z; tp._size_cache.clear()

def state(sp):
    a = anchors().get(str(sp), {})
    lay = auto_layout(sp, a)
    cur = dict(cx=lay['cx'], cy=lay['cy'], fw=lay['face_w'], rot=a.get('rot', 0), use=lay['kind'], flip=bool(lay['flip']))
    for k in MANUAL:
        if k in a: cur[k] = a[k]
    r = ROW[sp]
    return dict(sp=sp, name=r['name'], teacher=r['teacher'], kinds=sorted(heads(r['teacher'])), box=a.get('box'),
                cur=cur, manual=any(k in a for k in MANUAL), pending=sp in pending())

def render(sp, a):
    """최종 그림 (보통 + 반짝이, Z=16) 다시 만들기 → out_hd/<sp>.webp · -z · -s · -s-z. 다 만든 뒤에 한꺼번에 파일로 씀."""
    r = ROW[sp]; imgs = {}; info = None
    with LOCK:
        tp._size_cache.clear()
        try:
            for shiny in (False, True):
                base = base_sprite(idx, [sp, r.get('form_of')], shiny)
                if base is None: raise RuntimeError(f'포켓몬 그림이 없어요 (종 {sp}{" 반짝이" if shiny else ""})')
                imgs[f'{sp}-s' if shiny else f'{sp}'] = tp.compose(base, heads(r['teacher']), a)
                if not shiny: info = dict(tp.compose.last)
        finally:
            tp._size_cache.clear()
    for name, img in imgs.items():
        img.save(os.path.join(OUT, f'{name}-z.webp'), 'WEBP', quality=86, method=6)
        img.resize((tp.OUT_SMALL, tp.OUT_SMALL), Image.LANCZOS).save(os.path.join(OUT, f'{name}.webp'), 'WEBP', quality=88, method=6)
    return info

def num(v, lo, hi):
    x = float(v)
    if not math.isfinite(x): raise ValueError('숫자가 아니에요')
    return min(hi, max(lo, x))

OUT_FILE = re.compile(r'^\d+(-s)?(-z)?\.webp$')
HOSTS = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str): body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}')

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if self.headers.get('Host') not in HOSTS: return self.send(403, {'error': 'host'})
        try:
            if u.path == '/':
                return self.send(200, open(os.path.join(HERE, 'face_adjust.html'), 'rb').read(), 'text/html; charset=utf-8')
            if u.path == '/api/list':
                p = pending(); a = anchors()
                return self.send(200, [dict(sp=r['sp'], name=r['name'], teacher=r['teacher'], pending=r['sp'] in p,
                                            manual=any(k in a.get(str(r['sp']), {}) for k in MANUAL)) for r in rows])
            if u.path == '/api/state':
                return self.send(200, state(int(q['sp'])))
            if u.path == '/api/body':
                sp = int(q['sp']); key = ('b', sp, q.get('shiny') == '1')
                if key not in _png:
                    _png[key] = png(on_canvas(base_sprite(idx, [sp, ROW[sp].get('form_of')], key[2])))
                return self.send(200, _png[key], 'image/png')
            if u.path == '/api/head':
                sp = int(q['sp']); kind = q['kind']; flip = q.get('flip') == '1'
                key = ('h', ROW[sp]['teacher'], kind, flip)
                if key not in _png:
                    with LOCK:
                        _, _, head = tp.pick_head(heads(ROW[sp]['teacher']), dict(use=kind, flip=flip))
                        st, (cx, cy) = tp.sticker(head, PREVIEW_FW)
                    _png[key] = (png(st), dict(cx=cx, cy=cy, fw=PREVIEW_FW, w=st.width, h=st.height))
                if q.get('meta'): return self.send(200, _png[key][1])
                return self.send(200, _png[key][0], 'image/png')
            if u.path.startswith('/out/') and OUT_FILE.match(os.path.basename(u.path)):
                f = os.path.join(OUT, os.path.basename(u.path))
                if os.path.exists(f): return self.send(200, open(f, 'rb').read(), 'image/webp')
            return self.send(404, {'error': 'not found'})
        except Exception as e:
            return self.send(500, {'error': repr(e)})

    def do_POST(self):
        u = urlparse(self.path)
        # 이 PC 의 이 화면에서 온 요청만 (다른 웹페이지가 몰래 보내는 것 막기)
        if self.headers.get('Host') not in HOSTS or self.headers.get('X-Face-Adjust') != '1' \
                or not (self.headers.get('Content-Type') or '').startswith('application/json'):
            return self.send(403, {'error': 'forbidden'})
        try:
            d = self.body()
            if u.path == '/api/save':
                sp = int(d['sp'])
                if sp not in ROW: raise ValueError('없는 종')
                use = d['use'] if d.get('use') in heads(ROW[sp]['teacher']) else 'front'
                new = dict(cx=round(num(d['cx'], -40, 136), 2), cy=round(num(d['cy'], -40, 136), 2), fw=round(num(d['fw'], 6, 90), 2),
                           rot=round(num(d['rot'], -60, 60), 1), use=use, flip=bool(d['flip']))
                t = time.time()
                e = dict(anchors()[str(sp)], **new)
                info = render(sp, e)                                  # 그림이 다 만들어진 뒤에만 값 저장
                with LOCK:
                    a = anchors(); a[str(sp)] = e; save_anchors(a)
                    p = pending(); p.add(sp); set_pending(p)
                return self.send(200, dict(ok=True, sec=round(time.time() - t, 1), cover=info['cover'], vis=info['vis']))
            if u.path == '/api/reset':
                sp = int(d['sp'])
                if sp not in ROW: raise ValueError('없는 종')
                o = json.load(open(ORIG, encoding='utf-8')).get(str(sp), {})
                e = {k: v for k, v in anchors()[str(sp)].items() if k not in MANUAL and k != 'rot'}
                for k in MANUAL + ('rot',):
                    if k in o: e[k] = o[k]
                render(sp, e)
                with LOCK:
                    a = anchors(); a[str(sp)] = e; save_anchors(a)
                    p = pending(); p.add(sp); set_pending(p)
                return self.send(200, dict(ok=True))
            if u.path == '/api/upload':
                user = (d.get('id') or '').strip(); pw = d.get('password') or ''
                todo = sorted(pending())
                if not user or not pw: return self.send(400, {'error': '아이디와 비밀번호를 넣어 주세요'})
                if not todo: return self.send(200, dict(ok=True, log='올릴 것이 없어요 (저장한 종이 없음)'))
                env = dict(os.environ, ADMIN_EMAIL=user if '@' in user else f'{user}@id.local', ADMIN_PASSWORD=pw)
                r = subprocess.run(['node', os.path.join(HERE, 'upload_teacher_faces.mjs'), '--hd', ','.join(map(str, todo))],
                                   cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
                log = (r.stdout + r.stderr).strip().splitlines()
                ok = r.returncode == 0 and any('실패 0' in l for l in log)
                if ok:
                    with LOCK: set_pending(pending() - set(todo))   # 올리는 동안 새로 저장한 것은 남김
                return self.send(200 if ok else 500, dict(ok=ok, log='\n'.join(log[-6:]), done=todo if ok else []))
            return self.send(404, {'error': 'not found'})
        except Exception as e:
            return self.send(500, {'error': repr(e)})

if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    url = f'http://127.0.0.1:{PORT}/'
    print(f'얼굴 조정 도구: {url}  (끝내려면 이 창을 닫으세요)')
    if '--no-browser' not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
