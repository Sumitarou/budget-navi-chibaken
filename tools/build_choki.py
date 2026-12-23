"""自自治体の財政の長期推移を data/choki.json に書き、index.html に埋め込む。

元データは総務省「市町村別決算状況調」の表（概況・地方債現在高等）。
対象自治体の団体コードは site.config.json の municipality.code を使用します。
- 都市（政令指定都市・一般市・特別区）は H25〜R6 の表を読み込みます。
- 町村は R2〜R6 の町村表（build_compare.KESSAN）を読み込みます。
- H25〜H28 の .xls 変換には LibreOffice（soffice）が必要ですが、
  soffice が無い環境では自動的に .xlsx 年度（H29〜R6 等）のみで生成します。

使い方:
    python3 tools/build_choki.py
"""
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_compare as bc  # noqa: E402
from embed import ROOT, embed, load_config  # noqa: E402

# 年度: (都市の(概況, 地方債現在高等), 町村の(概況, 地方債現在高等) or None, 拡張子)
# ファイル ID は tools/ref/soumu_files.json から読み込む
FILES = {
    **{y: (tuple(v['city']), tuple(v['town']) if v.get('town') else None, v['ext']) for y, v in bc.SOUMU_FILES['choki_legacy'].items()},
    **{y: ((v[1][0], v[1][4]), (v[2][0], v[2][4]), 'xlsx') for y, v in bc.KESSAN.items()},
}


def ensure(fid, ext):
    """xls はダウンロードして xlsx に変換し、build_compare.fetch と同じ場所に置く。"""
    p = bc.CACHE / f'{fid}.xlsx'
    if ext == 'xlsx':
        return True
    if p.exists():
        if p.read_bytes()[:2] != b'PK':
            raise SystemExit(f'キャッシュが壊れています（{p}）。ファイルを削除して再実行してください。')
        return True
    if not shutil.which('soffice'):
        return False
    bc.CACHE.mkdir(parents=True, exist_ok=True)
    src = bc.CACHE / f'{fid}.xls'
    if src.exists():
        if src.read_bytes()[:4] != b'\xd0\xcf\x11\xe0':
            raise SystemExit(f'キャッシュが壊れています（{src}）。ファイルを削除して再実行してください。')
    else:
        url = bc.BASE + f'{fid}.xls'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            data = urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            raise SystemExit(f'総務省データの取得に失敗しました（{url}）: {e}')
        if data[:4] != b'\xd0\xcf\x11\xe0':
            raise SystemExit(f'総務省データの形式が想定と異なります（{url}）。URL 変更や一時エラーの可能性があります。')
        src.write_bytes(data)
    res = subprocess.run(
        ['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', str(bc.CACHE), str(src)],
        capture_output=True, text=True,
    )
    if res.returncode != 0 or not p.exists() or p.read_bytes()[:2] != b'PK':
        raise SystemExit(f'LibreOffice による .xls → .xlsx 変換に失敗しました（{src}）: {res.stderr.strip()}')
    return True


def main_prefecture(cfg):
    """都道府県版（category='prefecture'）の data/choki.json を生成する。"""
    muni = cfg['municipality']
    code = str(muni['code'])
    name = muni['name']
    if code not in bc.PREF_CODE_TO_NAME:
        raise SystemExit(f'都道府県コードが正しくありません: {code}（{name}）')
    out = {'_meta': {'code': code, 'isSample': False}}
    for y, fids in bc.PREF_KESSAN.items():
        r11, _ = bc.load_pref_rows(fids['t1_1'])
        r13, _ = bc.load_pref_rows(fids['t1_3'])
        r132, _ = bc.load_pref_rows(fids['t13_2'])
        r172, h172 = bc.load_pref_rows(fids['t17_2_3'])
        col_bond_start = bc.find_pref_col(h172, r'^総計（1～\d+）') or bc.require_pref_col(h172, r'^合計（1～\d+）', f'{y} 地方債合計')
        col_bond = bc.require_pref_col(h172, r'差引現在高', f'{y} 地方債差引現在高', start_col=col_bond_start)
        a11, a13, a132 = r11[code], r13[code], r132[code]
        z_idx = bc.num(a13[11], dash_as_zero=False)
        out[y] = {
            'keijo': bc.num(a13[8], dash_as_zero=False),
            'jinkenhi': None,
            'kosaihi': None,
            'zaiseiryoku': round(z_idx, 2) if z_idx is not None else None,
            'akaji': bc.num(a13[12], dash_as_zero=True),
            'renketsu': bc.num(a13[13], dash_as_zero=True),
            'jisshitsu_kosai': bc.num(a13[14], dash_as_zero=False),
            'shorai_futan': bc.num(a13[15], dash_as_zero=True),
            'ssk': bc.num(a13[5], dash_as_zero=False),
            'saishutsu': bc.num(a11[2], dash_as_zero=False),
            'kikin_zaicho': bc.num(a132[6]),
            'kikin_total': bc.num(a132[42]),
            'chihosai': bc.num(r172[code][col_bond]),
        }
        print(y, out[y])
    (ROOT / 'data' / 'choki.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    embed('choki-data', 'KM_CHOKI', out)
    print(f'都道府県版 data/choki.json（{len(out) - 1}年度分）と index.html を更新しました。')


def main():
    cfg = load_config()
    muni = cfg['municipality']
    if muni.get('category') == 'prefecture' or muni.get('type') in ('都', '道', '府', '県'):
        main_prefecture(cfg)
        return
    code = str(muni['code'])
    name = muni['name']
    is_town = muni.get('category') == 'town' or muni.get('type') in ('町', '村')
    out = {'_meta': {'code': code, 'isSample': False}}
    skipped = []

    for y, (city_ids, town_ids, ext) in FILES.items():
        if is_town:
            if not town_ids:
                continue
            g_map = bc.load_table(town_ids[0])
            s_map = bc.load_table(town_ids[1])
        else:
            if not ensure(city_ids[0], ext) or not ensure(city_ids[1], ext):
                skipped.append(f'{y}（soffice未導入）')
                continue
            g_map = bc.load_table(city_ids[0])
            s_map = bc.load_table(city_ids[1])
            if town_ids:
                g_map = {**g_map, **bc.load_table(town_ids[0])}
                s_map = {**s_map, **bc.load_table(town_ids[1])}
        g = g_map.get(code)
        sa = s_map.get(code)
        if not g or not sa:
            skipped.append(f'{y}（該当なし）')
            continue
        n = bc.num
        out[y] = {
            'keijo': n(bc.pick(g, r'^経常収支比率'), dash_as_zero=False),
            'jinkenhi': n(bc.pick(g, r'^左のうち/人件費') or bc.pick(g, r'経常収支比率.*人件費'), dash_as_zero=False),
            'kosaihi': n(bc.pick(g, r'^公債費/'), dash_as_zero=False),
            'zaiseiryoku': n(bc.pick(g, r'^財政力指数'), dash_as_zero=False),
            'akaji': n(bc.pick(g, r'(^|/)実質赤字比率')),
            'renketsu': n(bc.pick(g, r'連結実質赤字比率')),
            'jisshitsu_kosai': n(bc.pick(g, r'実質公債費比率'), dash_as_zero=False),
            'shorai_futan': n(bc.pick(g, r'将来負担比率')),
            'ssk': n(bc.pick(g, r'^標準財政規模'), dash_as_zero=False),
            'saishutsu': n(bc.pick(g, r'^歳出総額')),
            'kikin_zaicho': n(bc.pick(sa, r'財政調整基金')),
            'kikin_total': n(bc.pick(sa, r'^積立金現在高$')),
            'chihosai': n(bc.pick(sa, r'^地方債現在高')),
        }
        print(y, out[y])

    years_found = [k for k in out if k != '_meta']
    if not years_found:
        raise SystemExit(f'{name}（コード {code}）のデータがどの年度にも見つかりませんでした。')
    # W8: 途中の年度が欠けた場合、横軸が詰まらないよう null 埋めで線を切る
    all_order = [y for y in FILES if not is_town or FILES[y][1] is not None]
    i0, i1 = all_order.index(years_found[0]), all_order.index(years_found[-1])
    gap_years = [y for y in all_order[i0:i1 + 1] if y not in out]
    if gap_years:
        empty_row = {k: None for k in out[years_found[0]]}
        rebuilt = {'_meta': out['_meta']}
        for y in all_order[i0:i1 + 1]:
            rebuilt[y] = out.get(y, dict(empty_row))
        out = rebuilt
        print(f'警告: 途中の年度（{"、".join(gap_years)}）にデータが無いため、欠損（null）として出力しました。', file=sys.stderr)
    if skipped:
        print('スキップした年度:', '、'.join(skipped), file=sys.stderr)

    (ROOT / 'data' / 'choki.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    embed('choki-data', 'KM_CHOKI', out)
    print(f'data/choki.json（{len(years_found)}年度分）と index.html を更新しました。')


if __name__ == '__main__':
    main()
