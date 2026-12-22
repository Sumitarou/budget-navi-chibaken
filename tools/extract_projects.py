"""【参考スクリプト】予算書 PDF から事業（◎）を抜き出すスクリプト。

自治体ごとに予算書 PDF のページ範囲や列の x 座標が異なるため、
対象自治体の PDF に合わせて調整して使ってください。

使い方:
    python3 tools/extract_projects.py work/budget.pdf <開始頁(0始まり)> <終了頁(排他)> > data/projects.json
必要パッケージ:
    pip install pdfplumber
"""
import json
import re
import sys
from collections import defaultdict

import pdfplumber


def num(s):
    s = s.replace(',', '').replace('△', '-')
    try:
        return int(s)
    except ValueError:
        return None


def main():
    print('警告: extract_projects.py は小諸市の予算書 PDF 形式（◎記号・列座標）を前提とした参考スクリプトです。別自治体で使う場合は必ず出力を予算書と照合してください。', file=sys.stderr)
    if len(sys.argv) < 4:
        raise SystemExit('使い方: python3 tools/extract_projects.py <budget.pdf> <start_page> <end_page>')
    pdf_path, start_p, end_p = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    p = pdfplumber.open(pdf_path)
    proj, kan, kou = [], None, None
    for pn in range(start_p, end_p):
        pg = p.pages[pn]
        ws = pg.extract_words()
        rows = {}
        for w in ws:
            rows.setdefault(round(w['top'] / 4), []).append(w)
        keys = sorted(rows)
        for idx, k in enumerate(keys):
            r = sorted(rows[k], key=lambda w: w['x0'])
            line = ' '.join(w['text'] for w in r)
            m = re.search(r'（款）\s*(\d+)\s*(\S+)\s*（項）\s*(\d+)\s*(\S+)', line)
            if not m and '（款）' in line and idx + 1 < len(keys):
                nl = ' '.join(w['text'] for w in sorted(rows[keys[idx + 1]], key=lambda w: w['x0']))
                m2 = re.match(r'(\d+)\s*(\S+)\s+(\d+)\s*(\S+)', nl)
                if m2:
                    kan = (int(m2.group(1)), m2.group(2))
                    kou = (int(m2.group(3)), m2.group(4))
                    continue
            if m:
                kan = (int(m.group(1)), m.group(2))
                kou = (int(m.group(3)), m.group(4))
                continue
            for w in r:
                if w['text'].startswith('◎') and w['x0'] > 590 and kan and kou:
                    amt = [x for x in r if x['x0'] > w['x1'] and x['x1'] > 770]
                    name = ''.join(x['text'] for x in r if x['x0'] >= w['x0'] and x['x1'] < 770)
                    v = num(amt[0]['text']) if amt else None
                    if v is None and idx + 1 < len(keys):
                        nr = sorted(rows[keys[idx + 1]], key=lambda w: w['x0'])
                        name += ''.join(
                            x['text'] for x in nr
                            if 600 <= x['x0'] and x['x1'] < 770
                            and not x['text'].startswith(('・', '◎'))
                            and not re.match(r'^\d\d$', x['text'])
                        )
                        a2 = [x for x in nr if x['x1'] > 770]
                        v = num(a2[0]['text']) if a2 else None
                    proj.append(dict(kan=kan[1], kou=kou[1], name=name[1:], amount=v, page=pn + 1, prev_budget=None, prev_kessan=None, prev_page=None))

    proj.sort(key=lambda x: -(x['amount'] or 0))
    for i, x in enumerate(proj, 1):
        x['id'] = f'P{i:03d}'
    ordered = [
        {k: x[k] for k in ('id', 'kan', 'kou', 'name', 'amount', 'page', 'prev_budget', 'prev_kessan', 'prev_page')}
        for x in proj
    ]

    s = defaultdict(int)
    for x in ordered:
        s[(x['kan'], x['kou'])] += x['amount'] or 0
    print(f'抽出件数: {len(ordered)}, 金額未取得: {sum(1 for x in ordered if x["amount"] is None)}', file=sys.stderr)
    for (k, ko), tot in s.items():
        print(f'  {k} / {ko}: {tot:,}千円', file=sys.stderr)
    json.dump(ordered, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
