"""小諸市の財政の長期推移（平成25〜令和6年度）を data/choki.json に書き、index.html に埋め込む。

元データは総務省「市町村別決算状況調」の都市の表（概況・地方債現在高等）。
平成25〜28年度は .xls なので、LibreOffice（soffice）で .xlsx に変換してから読む。
    python3 tools/build_choki.py
"""
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_compare as bc  # noqa: E402
from embed import embed  # noqa: E402

ROOT = bc.ROOT
# 年度: (概況, 地方債現在高等, 拡張子)
FILES = {
    'H25': ('000348614', '000348618', 'xls'),
    'H26': ('000402330', '000402334', 'xls'),
    'H27': ('000473891', '000473895', 'xls'),
    'H28': ('000539364', '000539368', 'xls'),
    'H29': ('000607403', '000607407', 'xlsx'),
    'H30': ('000676020', '000676024', 'xlsx'),
    'R1': ('000738076', '000738080', 'xlsx'),
    **{y: (v[1][0], v[1][4], 'xlsx') for y, v in bc.KESSAN.items()},
}


def ensure(fid, ext):
    """xls はダウンロードして xlsx に変換し、build_compare.fetch と同じ場所に置く。"""
    p = bc.CACHE / f'{fid}.xlsx'
    if ext == 'xlsx' or p.exists():
        return
    bc.CACHE.mkdir(parents=True, exist_ok=True)
    src = bc.CACHE / f'{fid}.xls'
    if not src.exists():
        import urllib.request
        req = urllib.request.Request(bc.BASE + f'{fid}.xls', headers={'User-Agent': 'Mozilla/5.0'})
        src.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    subprocess.run(['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', str(bc.CACHE), str(src)],
                   check=True, capture_output=True)


def main():
    out = {}
    for y, (g_id, s_id, ext) in FILES.items():
        ensure(g_id, ext)
        ensure(s_id, ext)
        g = bc.load_table(g_id).get(bc.KOMORO)
        sa = bc.load_table(s_id).get(bc.KOMORO)
        if not g or not sa:
            raise SystemExit(f'{y}: 小諸市の行が見つからない')
        n = bc.num
        out[y] = {
            'keijo': bc.pick(g, r'^経常収支比率'),
            'jinkenhi': bc.pick(g, r'人件費'),
            'kosaihi': bc.pick(g, r'^公債費/'),
            'zaiseiryoku': bc.pick(g, r'^財政力指数'),
            'akaji': n(bc.pick(g, r'(^|/)実質赤字比率')),
            'renketsu': n(bc.pick(g, r'連結実質赤字比率')),
            'jisshitsu_kosai': bc.pick(g, r'実質公債費比率'),
            'shorai_futan': n(bc.pick(g, r'将来負担比率')),
            'ssk': bc.pick(g, r'^標準財政規模'),
            'saishutsu': n(bc.pick(g, r'^歳出総額')),
            'kikin_zaicho': n(bc.pick(sa, r'財政調整基金')),
            'kikin_total': n(bc.pick(sa, r'^積立金現在高$')),
            'chihosai': n(bc.pick(sa, r'^地方債現在高')),
        }
        print(y, out[y])
    (ROOT / 'data' / 'choki.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    embed('choki-data', 'KM_CHOKI', out)


if __name__ == '__main__':
    main()
