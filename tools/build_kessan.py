"""【参考スクリプト】事業一覧に「前年度の当初予算と決算」を足すスクリプト。

自治体ごとに前年度予算書・成果説明書のレイアウトが異なるため、
自自治体の PDF 形式に合わせて正規表現や座標を調整して使ってください。
成果説明書が公開されていない場合は site.config.json の features.prevKessan を false にしてください。

使い方:
    pdftotext -layout prev_budget.pdf prev_budget.txt
    pdftotext -bbox prev_seika.pdf prev_seika.html
    python3 tools/build_kessan.py prev_budget.txt prev_seika.html
    python3 tools/build_site.py    # data/projects.csv と data/kessan_prev.csv もここで更新される
"""
import html as html_lib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from embed import load_config  # noqa: E402


def to_fullwidth_digits(s):
    return s.translate(str.maketrans('0123456789', '０１２３４５６７８９'))


def main():
    print('警告: build_kessan.py は小諸市の前年度予算書・成果説明書 PDF 形式（◎記号・列座標）を前提とした参考スクリプトです。別自治体で使う場合は必ず出力を予算書と照合してください。', file=sys.stderr)
    if len(sys.argv) < 3:
        raise SystemExit('使い方: python3 tools/build_kessan.py <前年度予算書txt> <前年度成果説明書bboxHTML>')
    cfg = load_config()
    prev_fy = cfg['municipality'].get('prevFiscalYear', '令和7年度')
    prev_fy_fw = to_fullwidth_digits(prev_fy)
    prev_txt, seika_txt = sys.argv[1], sys.argv[2]

    # 前年度当初予算書の「◎」事業
    b7 = {}
    lines = open(prev_txt, encoding='utf-8').read().split('\n')
    for i, l in enumerate(lines):
        m = re.search(r'◎(\S+(?:\s\S+)?)\s+([\d,]+)\s*$', l)
        if m:
            n = m.group(1).replace(' ', '')
            b7[n] = b7.get(n, 0) + int(m.group(2).replace(',', ''))
            continue
        m = re.search(r'◎(\S+)\s*$', l)
        if m and i + 1 < len(lines):
            m2 = re.search(r'(\S+)\s+([\d,]+)\s*$', lines[i + 1].strip())
            if m2:
                n = m.group(1) + m2.group(1)
                b7[n] = b7.get(n, 0) + int(m2.group(2).replace(',', ''))

    # 成果説明書の事務事業（一般会計のみ）
    k7 = {}
    src = open(seika_txt, encoding='utf-8').read()
    for pno, pg in enumerate(src.split('<page ')[1:], 1):
        ws = [(float(a), float(b), float(c), float(d), html_lib.unescape(t)) for a, b, c, d, t in
              re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<', pg)]
        heads = [w for w in ws if '会計・款・項・目' in w[4]]
        for e in [w for w in ws if w[4] == '年度別事業費']:
            y = e[1]
            hd = max([w for w in heads if w[1] < y], key=lambda w: w[1], default=None)
            if not hd:
                continue
            cand = [w for w in ws if 4 < hd[1] - w[1] < 20 and w[0] < 330]
            if not cand:
                continue
            ny = max(w[1] for w in cand)
            name = ''.join(w[4] for w in sorted([w for w in cand if abs(w[1] - ny) < 2], key=lambda w: w[0]))
            acct = ''.join(w[4] for w in sorted([w for w in ws if 4 < w[1] - hd[1] < 20 and w[0] < 120], key=lambda w: w[0]))
            if not acct.startswith('一般会計'):
                continue
            hdrs = [w for w in ws if (w[4].startswith(prev_fy_fw) or w[4].startswith(prev_fy)) and 0 < y - w[1] < 16]
            nums = [w for w in ws if abs(w[1] - y) < 2 and re.match(r'^[\d,]+$', w[4])]
            if not hdrs or not nums:
                continue
            n = min(nums, key=lambda w: abs(w[2] - hdrs[0][2]))
            if abs(n[2] - hdrs[0][2]) > 30:
                continue
            k7[name] = (int(n[4].replace(',', '')), pno)

    proj_json_path = ROOT / 'data' / 'projects.json'
    proj = json.loads(proj_json_path.read_text(encoding='utf-8'))
    for p in proj:
        n = p['name']
        b, k = b7.get(n), k7.get(n)
        p['prev_budget'] = b if b is not None else None
        p['prev_kessan'] = k[0] if k else None
        p['prev_page'] = k[1] if k else None

    proj_json_path.write_text(json.dumps(proj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    hit = sum(1 for p in proj if p['prev_kessan'] is not None)
    print(f'事業 {len(proj)} 件のうち、前年度決算 {hit} 件、前年度当初 {sum(1 for p in proj if p["prev_budget"] is not None)} 件を更新しました。')
    print('続けて python3 tools/build_site.py && python3 tools/check.py を実行してください。')


if __name__ == '__main__':
    main()
