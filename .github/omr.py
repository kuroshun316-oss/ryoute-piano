# りょうてピアノ：GAS から 楽譜の 画像を もらい、Audiveris で MusicXML に して GAS に かえす
import os, re, sys, json, base64, subprocess, glob, urllib.request, urllib.parse

ID = os.environ.get('ID', '')
GAS = os.environ['GAS']
AUD = os.environ.get('AUD', '')

def post(o):
    req = urllib.request.Request(GAS, data=json.dumps(o).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    try:
        urllib.request.urlopen(req, timeout=120).read()
    except Exception as e:
        print('post failed:', type(e).__name__)

def fail(msg):
    post({'action': 'omr_put', 'id': ID, 'error': msg})
    print('error:', msg)
    sys.exit(0)

if not re.fullmatch(r'[0-9a-f-]{36}', ID):
    sys.exit('bad id')
try:
    j = json.loads(urllib.request.urlopen(GAS + '?' + urllib.parse.urlencode({'action': 'omr_img', 'id': ID}), timeout=120).read())
except Exception as e:
    fail('がぞうを うけとれませんでした')
if not j.get('image'):
    fail('がぞうが みつかりません（じかんぎれ）')
os.makedirs('work', exist_ok=True)
ext = 'png' if j.get('mime') == 'image/png' else 'jpg'
src = f'work/page.{ext}'
with open(src, 'wb') as f:
    f.write(base64.b64decode(j['image']))
if not AUD or not os.path.exists(AUD):
    fail('Audiveris が みつかりません')
cmd = ['xvfb-run', '-a', AUD, '-batch', '-export', '-output', 'out', '--', src]
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    print((r.stdout or '')[-4000:])
    print((r.stderr or '')[-4000:])
except subprocess.TimeoutExpired:
    fail('Audiveris が じかんぎれに なりました')
files = sorted(glob.glob('out/**/*.mxl', recursive=True), key=os.path.getsize, reverse=True)
if not files:
    fail('Audiveris が がくふを みつけられませんでした')
if len(files) > 1:
    fail('がくふの ならびを よめませんでした（写真が ななめ・くらい かも）')
print('result:', files[0], os.path.getsize(files[0]), 'bytes')
with open(files[0], 'rb') as f:
    post({'action': 'omr_put', 'id': ID, 'mxl': base64.b64encode(f.read()).decode()})
print('done')
