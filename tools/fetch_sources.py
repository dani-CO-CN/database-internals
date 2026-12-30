#!/usr/bin/env python3
"""Downloads the source files that the guides quote, at their pinned versions, into .sources/ (not part of the repository).

Files that are already there are kept. If a pinned version changes, that guide's files are downloaded again.
"""
import hashlib, importlib.util, json, os, re, shutil, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent


def get(url):
    """The file's bytes, or None if there is no such file."""
    for wait in (2, 5, 15, None):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except OSError as e:
            err = e
        if wait is None:
            raise SystemExit(f'cannot download {url}: {err}')
        time.sleep(wait)


def aliases(folder):
    out = set()
    for f in folder.glob('content/*.txt'):
        for line in re.findall(r'(?m)^src:(.*)$', f.read_text('utf-8')):
            out |= {x.split('=', 1)[1] for x in line.split()}
    return sorted(out)


def fetch(folder):
    spec = importlib.util.spec_from_file_location('srclib_' + folder.name, folder / 'srclib.py')
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    root = Path(os.path.normpath(lib.S))
    pins, stamp = hashlib.sha256(json.dumps(lib.BASE, sort_keys=True).encode()).hexdigest(), root / '.pins'
    if root.exists() and (not stamp.exists() or stamp.read_text() != pins):
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    stamp.write_text(pins)
    new = 0

    def one(alias):
        alias = alias.replace('~', ' ')
        tries = lib.candidates(alias)
        if any(os.path.isfile(f) for f in tries):
            return 0
        for f in tries:
            rel = os.path.relpath(os.path.normpath(f), root)
            base = next((b for b in lib.BASE if rel.startswith(b)), None)
            data = base and get(lib.BASE[base] + quote(rel[len(base):], safe='/%'))
            if data:
                Path(root, rel).parent.mkdir(parents=True, exist_ok=True)
                Path(root, rel).write_bytes(data)
                return 1
        return alias

    with ThreadPoolExecutor(12) as pool:
        res = list(pool.map(one, aliases(folder)))
    lost = [r for r in res if isinstance(r, str)]
    print(f'{folder.name}: {len(res)} source files, {sum(r for r in res if isinstance(r, int))} downloaded')
    return [f'{folder.name}: no file for {a}' for a in lost]


if __name__ == '__main__':
    guides = [g['id'] for g in json.loads((ROOT / 'guides.json').read_text('utf-8'))['guides']]
    lost = [x for g in guides for x in fetch(ROOT / 'guides' / g)]
    # a missing file only matters if a quote needs it, and then the guide's build.py stops
    print('\n'.join(lost))
