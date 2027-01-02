#!/usr/bin/env python3
"""Checks the finished site in _site/: links between pages and topics, source numbers, and that each page really opens in Chrome."""
import functools, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '_site'
CFG = json.loads((ROOT / 'guides.json').read_text('utf-8'))
bad = []
topics = {g['id']: json.loads((OUT / g['id'] / 'topics.json').read_text('utf-8')) for g in CFG['guides']}
ids = {g: {t['id'] for t in T} for g, T in topics.items()}

for g, T in topics.items():
    if len(ids[g]) != len(T):
        bad.append(f'{g}: two topics share an id')
    for t in T:
        texts = [t['sum']] + [x.get('p') or x.get('b') or x.get('r') or '' for k in ('plain', 'versus', 'ops', 'dev') for x in t.get(k, [])] + [s['t'] for s in t['scene']['steps']]
        used = {int(n) for x in texts for n in re.findall(r'\[\^(\d+)\]', x)}
        if used != set(range(1, len(t['refs']) + 1)):
            bad.append(f'{g}/{t["id"]}: source numbers and source list do not match')
        for r in t['refs']:
            if not r['q'].strip() or not (r['u'] or r['g'] or '').startswith('https://'):
                bad.append(f'{g}/{t["id"]}: a source without a quote or a link')

for f in (OUT / 'index.html', OUT / 'notices.html'):
    for h in re.findall(r'href="([^"]+)"', re.sub(r'(?s)<script>.*?</script>', '', f.read_text('utf-8'))):
        if re.match(r'https?:|data:|#', h):
            continue
        path, _, frag = h.partition('#')
        p = OUT / path
        if not (p / 'index.html' if p.is_dir() else p).exists():
            bad.append(f'{f.name}: broken link {h}')
        elif frag and path.strip('/') in ids and frag not in ids[path.strip('/')]:
            bad.append(f'{f.name}: no such topic {h}')

chrome = next((c for c in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser')) if c), None)
if chrome:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(OUT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tests = [('', '<svg viewBox')]
    for g in CFG['guides']:
        t = next(t for t in topics[g['id']] if t['id'] == g['scene'])
        tests += [(f'{g["id"]}/', 'id="sim"'), (f'{g["id"]}/#{t["id"]}', f'<h1>{t["title"]}</h1>')]
    for url, want in tests:
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', f'--user-data-dir={tmp}', '--virtual-time-budget=4000',
                                '--dump-dom', f'http://127.0.0.1:{srv.server_port}/{url}'], capture_output=True, text=True, timeout=60)
        if want not in r.stdout:
            bad.append(f'/{url} did not open correctly: "{want}" is missing')
    print(f'{len(tests)} pages opened in Chrome')
elif os.environ.get('CI'):
    bad.append('Chrome is missing, so the pages were not opened')
else:
    print('Chrome not found: the pages were not opened')

print('\n'.join(bad) or 'All checks passed')
sys.exit(bool(bad))
