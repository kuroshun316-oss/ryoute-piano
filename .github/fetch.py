# GAS から 画像と しゅるい（pdf / photo）を もらう
import os, re, sys, json, base64, urllib.request, urllib.parse
ID = os.environ.get('ID', ''); GAS = os.environ['GAS']
if not re.fullmatch(r'[0-9a-f-]{36}', ID): sys.exit('bad id')
src = 'photo'
try:
    j = json.loads(urllib.request.urlopen(GAS + '?' + urllib.parse.urlencode({'action': 'omr_img', 'id': ID}), timeout=120).read())
    if j.get('image'):
        os.makedirs('work', exist_ok=True)
        with open('work/page.jpg', 'wb') as f: f.write(base64.b64decode(j['image']))
        src = 'pdf' if j.get('src') == 'pdf' else 'photo'
except Exception as e:
    print('fetch failed:', type(e).__name__)
with open(os.environ['GITHUB_ENV'], 'a') as f: f.write('SRC=%s\n' % src)
print('src:', src)
