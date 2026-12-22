"""【参考スクリプト】事業ごとに議会会議録での言及回数と最近の発言を集め、data/gikai.json に書く。

議会会議録検索システム（kaigiroku.net / DiscussNet 等）は自治体ごとに仕様が異なります。
自自治体の会議録検索ツール（`--json` で検索結果を返す CLI）を用意したうえで、
環境変数 GIKAI_SEARCH_TOOL にパスを指定するか、このスクリプトを調整して使ってください。
会議録連携を使わない場合は site.config.json の features.gikai を false にしてください。

使い方:
    GIKAI_SEARCH_TOOL=/path/to/gikai_search.py python3 tools/build_gikai.py
"""
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from embed import ROOT, embed, load_config  # noqa: E402

CACHE = ROOT / 'tools' / '.cache' / 'gikai'
SKIP = re.compile(r'人件費|職員|一般管理|事務費|事務局費|公債費|予備費|^議会運営|^元金$|^利子$')


def term(name):
    t = re.sub(r'[（(].*?[）)]', '', name)
    t = re.sub(r'(等)?事業$', '', t)
    return t.strip()


def main():
    cfg = load_config()
    since = int(cfg.get('gikai', {}).get('sinceYear', 2023))
    tool = os.environ.get('GIKAI_SEARCH_TOOL')
    if not tool:
        raise SystemExit('環境変数 GIKAI_SEARCH_TOOL に会議録検索スクリプトのパスを指定してください。')

    CACHE.mkdir(parents=True, exist_ok=True)
    pj = json.loads((ROOT / 'data' / 'projects.json').read_text(encoding='utf-8'))
    out = {}
    for p in pj:
        if SKIP.search(p['name']):
            continue
        q = term(p['name'])
        if len(q) < 3:
            continue
        f = CACHE / (re.sub(r'[/\\]', '_', q) + '.json')
        if not f.exists():
            r = subprocess.run([sys.executable, tool, 'search', q, '--json'], capture_output=True, text=True, timeout=120)
            if r.returncode:
                print('失敗', q, r.stderr[:200], file=sys.stderr)
                continue
            f.write_text(r.stdout, encoding='utf-8')
        d = json.loads(f.read_text(encoding='utf-8'))
        n = sum(y['hit_count'] for y in d.get('by_year', []) if int(y['view_year']) >= since)
        if not n:
            continue
        hits = []
        for s in d.get('schedules', []):
            if int(s['year']) < since:
                continue
            for h in s['hits']:
                hits.append({
                    'when': re.sub(r'\s+', '', s['council']) + ' ' + s['schedule'].split('－')[0],
                    'who': h['speaker'],
                    'cid': s['council_id'],
                    'sid': s['schedule_id'],
                    'mid': h['minute_id'],
                })
                break
            if len(hits) >= 3:
                break
        out[p['id']] = {'q': q, 'n': n, 'hits': hits}
        print(p['id'], q, n, file=sys.stderr)
    (ROOT / 'data' / 'gikai.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    embed('gikai-data', 'KM_GIKAI', out)
    print(len(out), '件を data/gikai.json に書きました')


if __name__ == '__main__':
    main()
