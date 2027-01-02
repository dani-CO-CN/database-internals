#!/usr/bin/env python3
"""Builds the whole site into _site/: downloads the quoted sources, checks every quote, then writes the pages.

  python3 tools/build_site.py          everything
  python3 tools/build_site.py --fast   skip the quotes and reuse each guide's last topics.json (for work on the look only)
"""
import html, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '_site'
CFG = json.loads((ROOT / 'guides.json').read_text('utf-8'))
esc = lambda s: html.escape(str(s), quote=True)

ICON = ("<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' rx='7' fill='{c}'/%3E%3Cg fill='%2317120d'%3E%3Crect x='7' y='7' width='18' height='4.5' rx='1.5'/%3E"
        "%3Crect x='7' y='13.75' width='18' height='4.5' rx='1.5'/%3E%3Crect x='7' y='20.5' width='11' height='4.5' rx='1.5'/%3E%3C/g%3E%3C/svg%3E\">")

MENU_CSS = """<style>
.brand .long{white-space:pre}
.dbs{position:relative}
.dbs summary{list-style:none;display:inline-flex;align-items:center;gap:7px;cursor:pointer}
.dbs summary::-webkit-details-marker{display:none}
.dbs summary::after{content:"";width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:translateY(-2px) rotate(45deg)}
.dbs div{position:absolute;left:0;top:calc(100% + 6px);z-index:30;min-width:230px;background:var(--bg);color:var(--ink);border:1.5px solid var(--ink);border-radius:12px;padding:6px;box-shadow:0 10px 30px rgba(0,0,0,.22)}
header.top .dbs div a{display:flex;padding:0 12px;border-radius:7px;color:var(--ink)}
header.top .dbs div a:hover{background:var(--panel);text-decoration:underline}
.dbs div a[aria-current]{font-weight:680}
@media (max-width:740px){.brand .long{display:none}header.top{position:relative}.dbs{position:static}.dbs div{left:16px;right:16px;top:58px}}
@media (max-width:400px){header.top .tool{padding:0 9px}header.top .wrap{column-gap:6px}}
</style>"""

MENU_JS = """<script>
(function(){var d=document.querySelector('.dbs');
document.addEventListener('click',function(e){if(d.open&&!d.contains(e.target))d.open=false});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d.open){d.open=false;d.querySelector('summary').focus()}});
})();
</script>"""


def load(g, name):
    return json.loads((ROOT / 'guides' / g['id'] / name).read_text('utf-8'))


def plain(s, titles):
    """Topic text without source numbers, link marks and bold marks."""
    s = re.sub(r'\s*\[\^\d+\]', '', s)
    s = re.sub(r'\{([a-z0-9-]+)(?:\|([^}]*))?\}', lambda m: m[2] or titles.get(m[1], m[1]), s)
    return re.sub(r'\*\*?|`', '', s)


def lead(t, titles):
    m = re.search(r'\*\*(.+?)\*\*', t['sum'])
    return plain(m[1] if m else t['sum'], titles)


def slug(n):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', n.lower()))


def page(g):
    """The guide's page with the shared fonts, the database menu and the link to the notices."""
    f = ROOT / 'guides' / g['id'] / 'page.html'
    p = f.read_text('utf-8')

    def swap(old, new):
        nonlocal p
        if p.count(old) != 1:
            sys.exit(f'{f}: must contain exactly once: {old}')
        p = p.replace(old, new)

    links = '<a href="../">All guides</a>' + ''.join(
        f'<a href="../{x["id"]}/"{" aria-current=page" if x is g else ""}>{esc(x["name"])}</a>' for x in CFG['guides'])
    p = p.replace('<meta name="claude:search"', '<meta name="description"').replace('url(fonts/', 'url(../fonts/')
    swap('</head>', ICON.replace('{c}', g['color'].replace('#', '%23')) + MENU_CSS + '</head>')
    swap(f'<a class="brand" href="#home">{g["brand"]}</a>',
         f'<a class="brand" href="#home">{g["name"]}<span class="long">{g["brand"][len(g["name"]):]}</span></a>'
         f'<details class="dbs"><summary class="tool">Guides</summary><div>{links}</div></details>')
    swap('</div></footer>', '<p>Quotes and setting descriptions belong to their owners and keep their own licenses: <a href="../notices.html">notices</a>.</p></div></footer>')
    swap('</body>', MENU_JS + '</body>')
    d = OUT / g['id']
    d.mkdir()
    (d / 'index.html').write_text(p, 'utf-8')
    for n in ('topics.json', g['settings']):
        shutil.copyfile(ROOT / 'guides' / g['id'] / n, d / n)


def home():
    tiles, index, scenes, search, total = [], [], {}, [], 0
    for gi, g in enumerate(CFG['guides']):
        T = load(g, 'topics.json')
        P = load(g, g['settings'])
        by = {t['id']: t for t in T}
        titles = {t['id']: t['title'] for t in T}
        total += len(T)
        n = sum(len(t['refs']) for t in T)
        s = by[g['scene']]
        sc = json.loads(json.dumps(s['scene']))
        for st in sc['steps']:
            st['t'] = plain(st['t'], titles)
        scenes[g['id']] = sc
        style = f'--c:{g["color"]};--on:{g["ink"]}'
        tiles.append(
            f'<section class="tile" style="{style}" aria-labelledby="n-{g["id"]}"><div class="in"><h2 id="n-{g["id"]}"><a href="{g["id"]}/">{esc(g["name"])}</a></h2>'
            f'<p class="cov">{esc(g["covers"])}</p>'
            f'<div class="card" data-scene="{g["id"]}"><p class="st" aria-live="polite">{esc(sc["steps"][0]["t"])}</p><div class="stage"></div>'
            f'<div class="bar"><button class="play">Play</button><button class="prev" aria-label="Previous step">Back</button><button class="next" aria-label="Next step">Next</button>'
            f'<a href="{g["id"]}/#{s["id"]}">{esc(s["title"])}, with sources</a></div></div>'
            f'<p class="go"><a class="btn" href="{g["id"]}/">Open the {esc(g["name"])} guide</a><a href="{g["id"]}/#big-picture">Start with the big picture</a></p>'
            f'<p class="num">{len(T)} topics, {n:,} quoted sources, {len(P)} {esc(g["settings_word"])}</p></div></section>')
        cats = list(dict.fromkeys(t['cat'] for t in T))
        index.append(f'<div class="col" style="{style}"><h3>{esc(g["name"])}</h3>' + ''.join(
            f'<details{" open" if i == 0 else ""}><summary>{esc(c)} <span>{sum(t["cat"] == c for t in T)}</span></summary><ul>' + ''.join(
                f'<li><a href="{g["id"]}/#{t["id"]}">{esc(t["title"])}</a><span>{esc(lead(t, titles))}</span></li>' for t in T if t['cat'] == c)
            + '</ul></details>' for i, c in enumerate(cats)) + '</div>')
        for t in T:
            text = ' '.join([t['sum']] + [x.get('p') or x.get('b') or x.get('r') or x.get('c') or '' for k in ('plain', 'versus', 'ops', 'dev') for x in t.get(k, [])])
            search.append([gi, '#' + t['id'], t['title'], lead(t, titles), 0, plain(text, titles).lower()])
        for x in P:
            search.append([gi, g['settings_link'].format(name=x['n'], slug=slug(x['n'])), x['n'], '', 1])
    names = [g['name'] for g in CFG['guides']]
    other = ''.join(f'<section class="other"><div class="wrap"><h2>{esc(o["name"])}</h2><p>{esc(o["text"])} <a href="{esc(o["url"])}">Open {esc(o["url"].split("//")[1].strip("/"))}</a></p></div></section>'
                    for o in CFG['elsewhere'])
    p = (ROOT / 'site' / 'home.html').read_text('utf-8')
    fill = {'ICON': ICON.replace('{c}', '%23f47521'), 'TILES': '\n'.join(tiles), 'INDEX': '\n'.join(index), 'OTHER': other,
            'COLS': str(len(names) if len(names) < 3 else 2 if len(names) == 4 else 3), 'TOTAL': str(total), 'LIST': ' and '.join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names),
            'SCENES': json.dumps(scenes, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'),
            'GUIDES': json.dumps([[g['id'], g['name'], g['settings_word']] for g in CFG['guides']], ensure_ascii=False)}
    p = re.sub(r'\{\{([A-Z]+)\}\}', lambda m: fill[m[1]], p)
    (OUT / 'index.html').write_text(p, 'utf-8')
    (OUT / 'search.json').write_text(json.dumps(search, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    print(f'{len(CFG["guides"])} guides, {total} topics, {len(search)} search entries')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--fast']):
        sys.exit(__doc__)
    if '--fast' not in sys.argv:
        subprocess.run([sys.executable, ROOT / 'tools' / 'fetch_sources.py'], check=True)
        jobs = [(g, subprocess.Popen([sys.executable, ROOT / 'guides' / g['id'] / 'build.py'], stdout=subprocess.PIPE, text=True)) for g in CFG['guides']]
        for g, j in jobs:
            print(f'{g["name"]}: {j.communicate()[0].strip()}')
        if any(j.returncode for _, j in jobs):
            sys.exit('Stopped: see the errors above. A quote must be word for word in its source.')
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / 'site', OUT, ignore=shutil.ignore_patterns('home.html'))
    for g in CFG['guides']:
        page(g)
    home()
