# りょうてピアノ：GAS から 楽譜の 画像を もらい、Audiveris（＋写真なら homr）で MusicXML に して GAS に かえす
import os, re, sys, json, gzip, base64, subprocess, glob, shutil, threading, urllib.request, urllib.parse

ID = os.environ.get('ID', '')
GAS = os.environ['GAS']
AUD = os.environ.get('AUD', '')
SRC = os.environ.get('SRC', 'photo')

def post(o):
    req = urllib.request.Request(GAS, data=json.dumps(o).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    for _ in range(3):
        try:
            urllib.request.urlopen(req, timeout=120).read(); return
        except Exception as e:
            print('post failed:', type(e).__name__)

if not re.fullmatch(r'[0-9a-f-]{36}', ID):
    sys.exit('bad id')
if not os.path.exists('work/page.jpg'):
    post({'action': 'omr_put', 'id': ID, 'error': 'がぞうが みつかりません（じかんぎれ）'}); sys.exit(0)

res = {}

def audiveris():
    src = 'work/page.jpg'
    if SRC == 'photo':
        try:
            subprocess.run(['python3', '.github/prep.py', 'work/page.jpg', 'work/prep.png'], check=True, timeout=120)
            src = 'work/prep.png'
        except Exception as e:
            print('prep failed:', e)
    if not AUD or not os.path.exists(AUD):
        res['error'] = 'Audiveris が みつかりません'; return
    try:
        r = subprocess.run(['xvfb-run', '-a', AUD, '-batch', '-export', '-output', 'out', '--', src], capture_output=True, text=True, timeout=600)
        print('[audiveris]', (r.stdout or '')[-2500:], (r.stderr or '')[-1500:])
    except subprocess.TimeoutExpired:
        res['error'] = 'Audiveris が じかんぎれに なりました'; return
    files = sorted(glob.glob('out/**/*.mxl', recursive=True), key=os.path.getsize, reverse=True)
    if not files:
        res['error'] = 'Audiveris が がくふを みつけられませんでした'; return
    if len(files) > 1:
        res['error'] = 'がくふの ならびを よめませんでした（写真が ななめ・くらい かも）'; return
    with open(files[0], 'rb') as f:
        res['mxl'] = base64.b64encode(f.read()).decode()

def homr():
    if SRC != 'photo' or not shutil.which('homr'):
        return
    os.makedirs('hw', exist_ok=True)
    shutil.copy('work/page.jpg', 'hw/page.jpg')
    try:
        r = subprocess.run(['homr', 'hw/page.jpg'], capture_output=True, text=True, timeout=600)
        print('[homr]', (r.stdout or '')[-2000:], (r.stderr or '')[-2000:])
    except subprocess.TimeoutExpired:
        res['herr'] = 'homr が じかんぎれ'; return
    files = glob.glob('hw/*.musicxml') + glob.glob('hw/*.xml')
    if not files:
        res['herr'] = 'homr が よめませんでした'; return
    with open(files[0], 'rb') as f:
        res['homr'] = base64.b64encode(gzip.compress(f.read())).decode()

ts = [threading.Thread(target=audiveris), threading.Thread(target=homr)]
for t in ts: t.start()
for t in ts: t.join()
out = {'action': 'omr_put', 'id': ID}
for k in ('mxl', 'error', 'homr', 'herr'):
    if k in res: out[k] = res[k]
if 'mxl' not in res and 'homr' in res:
    out['error'] = res.get('error', '')
post(out)
print('done', {k: (len(v) if k in ('mxl', 'homr') else v) for k, v in res.items()})
