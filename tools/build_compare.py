"""近隣・類似団体との比較データ（data/compare.json / .csv）を作り、index.html に埋め込む。

元データはすべて総務省の公開 xlsx。初回はダウンロードして tools/.cache/ に置く。
対象自治体・近隣自治体・類似団体・類似団体区分・都道府県コードは site.config.json から読み込む。
※ 都道府県は総務省「市町村別決算状況調」の対象外です。

使い方:
    python3 tools/build_compare.py

必要パッケージ:
    pip install openpyxl
"""
import json
import pathlib
import re
import statistics
import sys
import urllib.request

import openpyxl

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from embed import ROOT, embed, load_config  # noqa: E402

CACHE = ROOT / 'tools' / '.cache'
BASE = 'https://www.soumu.go.jp/main_content/'

# 市町村別決算状況調：年度ごとに [都市の5表, 町村の5表]（概況・歳入・目的別・性質別・地方債現在高等）
KESSAN = {
    'R2': ('r02', ['000800819', '000800820', '000800822', '000800823', '000800825'], ['000800826', '000800828', '000800830', '000800832', '000800834']),
    'R3': ('r03', ['000871018', '000871019', '000871020', '000871021', '000871022'], ['000871023', '000871024', '000871025', '000871026', '000871027']),
    'R4': ('r04', ['000937287', '000937288', '000937289', '000937290', '000937291'], ['000937292', '000937293', '000937294', '000937295', '000937296']),
    'R5': ('r05', ['000999900', '000999901', '000999902', '000999903', '000999904'], ['000999905', '000999906', '000999908', '000999910', '000999911']),
    'R6': ('r06', ['001061669', '001061670', '001061671', '001061672', '001061673'], ['001061674', '001061675', '001061676', '001061677', '001061678']),
}
# 年度別の類似団体一覧（都道府県別団体名一覧表）と住民基本台帳年齢階級別人口のファイル ID
RUIJI_LIST = {
    'R6': '001085446',  # 令和6年度 類似団体別市町村財政指数表 都道府県別団体名一覧表
}
AGE = {
    'R6': '001023715',  # 令和7年 住民基本台帳年齢階級別人口（市区町村別・総計）
}


def fetch(fid):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f'{fid}.xlsx'
    if not p.exists():
        req = urllib.request.Request(BASE + f'{fid}.xlsx', headers={'User-Agent': 'Mozilla/5.0'})
        p.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    return p


def load_table(fid):
    """決算状況調の1表を {団体コード: {見出し: 値}} にする。見出しは複数行を '/' でつなぐ。"""
    out = {}
    for ws in openpyxl.load_workbook(fetch(fid), read_only=True, data_only=True):
        rows = list(ws.iter_rows(values_only=True))
        h = next(i for i, r in enumerate(rows) if r and '団体名' in [str(c).strip() if c else '' for c in r])
        ncol = max(len(r) for r in rows)
        hdr = []
        for j in range(ncol):
            parts = [str(rows[i][j]).replace('\n', '').replace('　', '') for i in range(h, h + 6)
                     if j < len(rows[i]) and rows[i][j] not in (None, '')]
            hdr.append('/'.join(parts))
        for r in rows[h + 6:]:
            if r and len(r) > 14 and r[14] and re.fullmatch(r'\d{6}', str(r[14])):
                out.setdefault(str(r[14]), {}).update({hdr[j]: r[j] for j in range(15, len(r)) if r[j] is not None})
    return out


def pick(d, pat):
    for k, v in d.items():
        if re.search(pat, k):
            return v
    return None


def num(x, dash_as_zero=True):
    if isinstance(x, (int, float)):
        return x
    if x in ('-', '－', '―', '−'):
        return 0 if dash_as_zero else None
    return None


def indicators(t):
    """1団体1年度の5表から、ページに出す指標を計算する。金額は千円、1人あたりは円。"""
    g, rv, mk, se, sa = t
    pop = num(pick(g, r'^住民基本台帳登載人口'), dash_as_zero=False)
    ssk = num(pick(g, r'^標準財政規模'), dash_as_zero=False)
    zaicho = num(pick(sa, r'財政調整基金'))

    def pc(x):
        x = num(x)
        return None if (x is None or not pop) else round(x * 1000 / pop)

    shokuin = num(pick(se, r'職員総数'), dash_as_zero=False)
    return {
        'pop': pop,
        'zaiseiryoku': num(pick(g, r'^財政力指数'), dash_as_zero=False),
        'keijo': num(pick(g, r'^経常収支比率'), dash_as_zero=False),
        'jisshitsu_kosai': num(pick(g, r'実質公債費比率'), dash_as_zero=False),
        'shorai_futan': num(pick(g, r'将来負担比率'), dash_as_zero=True),
        'zaicho_ratio': round(zaicho / ssk * 100, 1) if (zaicho is not None and ssk) else None,
        'saishutsu_pc': pc(pick(g, r'^歳出総額')),
        'chihozei_pc': pc(pick(rv, r'^一/地方税$')),
        'furusato_pc': pc(pick(rv, r'ふるさと納税')),
        'chihosai_pc': pc(pick(sa, r'^地方債現在高')),
        'minsei_pc': pc(pick(mk, r'^三/民生費')),
        'kyoiku_pc': pc(pick(mk, r'^十/教育費')),
        'kensetsu_pc': pc(pick(se, r'^六/普通建設事業費')),
        'shokuin_pk': round(shokuin / pop * 1000, 2) if (shokuin is not None and pop) else None,
        # 以下は千円のまま（「基金と財政」タブ用。中央値は取らない）
        'ssk': ssk,
        'kikin_total': num(pick(sa, r'^積立金現在高$')),
        'kikin_zaicho': zaicho,
        'kikin_gensai': num(pick(sa, r'^減債基金')),
        'kikin_tokutei': num(pick(sa, r'その他特定目的基金')),
        'chihosai': num(pick(sa, r'^地方債現在高')),
        'tannendo': num(pick(g, r'^単年度収支')),
        'tsumitate': num(pick(g, r'^積立金/\(G\)')),
        'kuriage': num(pick(g, r'^繰上償還金')),
        'torikuzushi': num(pick(g, r'^積立金取崩し額')),
        'jisshitsu_tannendo': num(pick(g, r'^実質単年度収支')),
    }


RAW = ['ssk', 'kikin_total', 'kikin_zaicho', 'kikin_gensai', 'kikin_tokutei', 'chihosai',
       'tannendo', 'tsumitate', 'kuriage', 'torikuzushi', 'jisshitsu_tannendo']
RANK = {'zaiseiryoku': -1, 'keijo': 1, 'jisshitsu_kosai': 1, 'shorai_futan': 1, 'zaicho_ratio': -1}


def main():
    cfg = load_config()
    muni = cfg['municipality']
    if muni.get('category') == 'prefecture' or muni.get('type') in ('都', '道', '府', '県'):
        raise SystemExit('都道府県は総務省「市町村別決算状況調」の対象外です（市区町村向け）。')
    cmp_cfg = cfg['compare']
    feat = cfg.get('features', {})
    self_code = str(muni['code'])
    self_name = muni['name']
    kinrin = cmp_cfg.get('kinrinCodes', {}) if feat.get('kinrin', True) else {}
    ruiji = cmp_cfg.get('ruijiCodes', {}) if feat.get('ruiji', True) else {}
    group_name = cmp_cfg.get('ruijiGroup', '') if (feat.get('ruiji', True) or feat.get('kikin', True)) else ''
    pref_code = str(muni.get('prefCode', '') or '') if (feat.get('kinrin', True) and feat.get('kenCompare', True)) else ''
    ken_expected = cmp_cfg.get('kenExpectedCount')

    req_years = cmp_cfg.get('years') or list(KESSAN)
    years = [y for y in req_years if y in KESSAN]
    if not years:
        raise SystemExit(f'compare.years の年度が KESSAN 定義（{list(KESSAN)}）にありません: {req_years}')
    latest_y = years[-1]
    ruiji_fid = RUIJI_LIST.get(latest_y) or RUIJI_LIST[sorted(RUIJI_LIST)[-1]]
    age_fid = AGE.get(latest_y) or AGE[sorted(AGE)[-1]]
    if latest_y not in RUIJI_LIST:
        print(f'警告: {latest_y} の RUIJI_LIST が未登録のため {sorted(RUIJI_LIST)[-1]} の表を使います。', file=sys.stderr)
    if latest_y not in AGE:
        print(f'警告: {latest_y} の AGE が未登録のため {sorted(AGE)[-1]} の表を使います。', file=sys.stderr)

    # 類似団体区分
    group, excluded, all_groups = [], set(), set()
    self_actual_group = None
    if group_name:
        ws = openpyxl.load_workbook(fetch(ruiji_fid), read_only=True, data_only=True).active
        for r in ws.iter_rows(min_row=4, values_only=True):
            vals = [str(x).strip() for x in r if x is not None]
            row_grp = next((v for v in vals if re.match(r'^(都市|町村|中核市|施行時特例市|特例市|政令指定都市|特別区)', v)), None)
            if row_grp:
                all_groups.add(row_grp)
                if vals and vals[0] == self_code:
                    self_actual_group = row_grp
            if group_name in vals:
                group.append(vals[0])
                if '※' in vals:
                    excluded.add(vals[0])
        if not group:
            hint = f'\n総務省データ上の {self_name}（{self_code}）の類型は "{self_actual_group}" です。' if self_actual_group else ''
            cands = '、'.join(sorted(all_groups))
            raise SystemExit(
                f'類似団体区分 "{group_name}" に該当する団体が 0 件でした。表記（全角ハイフン等）を確認してください。{hint}\n'
                f'登録されている類型一覧: {cands}'
            )
        if self_code not in group:
            hint = f'（総務省データ上の類型は "{self_actual_group}" です）' if self_actual_group else ''
            raise SystemExit(
                f'自自治体（{self_name} / {self_code}）は類似団体区分 "{group_name}" に含まれていません{hint}。'
                'site.config.json の compare.ruijiGroup を正しい類型名に修正してください。'
            )
    selected = [c for c in group if c not in excluded]

    targets = {self_code: self_name, **kinrin, **ruiji}

    # 県内市一覧（prefCode 2桁。東京都 '13' は特別区 131xxx を除き市 132xxx のみ、他道府県は政令市 xx1xxx + 一般市 xx2xxx）
    ken_cities = {}
    if pref_code:
        city_digit = '2' if pref_code == '13' else '[12]'
        pat = re.compile(rf'^{re.escape(pref_code)}{city_digit}\d{{3}}$')
        for ws in openpyxl.load_workbook(fetch(KESSAN[latest_y][1][0]), read_only=True, data_only=True):
            for r in ws.iter_rows(values_only=True):
                if r and len(r) > 15 and r[14] and pat.fullmatch(str(r[14])) and r[15]:
                    ken_cities[str(r[14])] = str(r[15]).strip()
        if ken_expected is not None and len(ken_cities) != ken_expected:
            raise SystemExit(f'県内の市数が想定（{ken_expected}）と一致しません: {len(ken_cities)}')

    series, median, rank = {c: {} for c in targets}, {}, {}
    profile, ken = {}, {}

    for y in years:
        _, city, town = KESSAN[y]
        tables = [{**load_table(a), **load_table(b)} for a, b in zip(city, town)]
        per = {}
        for c in set(selected) | set(targets) | set(ken_cities):
            if c in tables[0]:
                per[c] = indicators([tb.get(c, {}) for tb in tables])
        for c in targets:
            if c not in per:
                raise SystemExit(f'{y}: 団体コード {c}（{targets[c]}）が決算状況調に見つかりません（都道府県は対象外です）')
            if y == latest_y:
                official = str(pick(tables[0][c], r'団体名') or '').strip()
                if official and re.sub(r'[\s　]+', '', official) != re.sub(r'[\s　]+', '', str(targets[c])):
                    raise SystemExit(
                        f'団体コード {c} の自治体名が総務省データと一致しません: '
                        f'設定="{targets[c]}" / 総務省="{official}"。site.config.json のコードと名前を確認してください。'
                    )
            series[c][y] = per[c]
        if selected:
            median[y] = {}
            for k in per[self_code]:
                if k == 'pop' or k in RAW:
                    continue
                vals = [per[c][k] for c in selected if c in per and per[c][k] is not None]
                median[y][k] = round(statistics.median(vals), 2) if vals else None
            rank[y] = {}
            if self_code not in excluded:
                for k, sign in RANK.items():
                    vals = [per[c][k] for c in selected if c in per and per[c][k] is not None]
                    me = per[self_code][k]
                    if me is None or not vals:
                        rank[y][k] = None
                    else:
                        rank[y][k] = {
                            'rank': 1 + sum(1 for v in vals if (v - me) * sign < 0),
                            'n': len(vals),
                            'ties': sum(1 for v in vals if v == me),
                        }
        if y == latest_y:
            if ken_cities:
                ken = {c: {'name': ken_cities[c], **{k: v for k, v in per[c].items() if k not in RAW}} for c in sorted(ken_cities) if c in per}
            for c in targets:
                g = tables[0][c]
                profile[c] = {
                    'area': num(pick(g, r'^面積'), dash_as_zero=False),
                    'ind1': num(pick(g, r'第１次'), dash_as_zero=False),
                    'ind2': num(pick(g, r'第２次'), dash_as_zero=False),
                    'ind3': num(pick(g, r'第３次'), dash_as_zero=False),
                }

    bad = [
        (c, y) for c in targets for y in years
        if series[c][y]['kikin_total'] is not None
        and None not in (series[c][y]['kikin_zaicho'], series[c][y]['kikin_gensai'], series[c][y]['kikin_tokutei'])
        and series[c][y]['kikin_total'] != series[c][y]['kikin_zaicho'] + series[c][y]['kikin_gensai'] + series[c][y]['kikin_tokutei']
    ]
    if bad:
        raise SystemExit(f'積立金現在高と内訳の合計が合わない: {bad}')

    # 高齢化率（65歳以上の割合）
    ws = openpyxl.load_workbook(fetch(age_fid), read_only=True, data_only=True).active
    for r in ws.iter_rows(values_only=True):
        if r[3] == '計' and str(r[0]) in targets and r[4]:
            profile[str(r[0])]['aging'] = round(sum(r[18:26]) / r[4] * 100, 1)

    out = {
        'isSample': False,
        'years': years,
        'names': targets,
        'self': self_code,
        'kinrin': list(kinrin),
        'ruiji': list(ruiji),
        'group': group_name,
        'group_total': len(group),
        'group_selected': len(selected),
        'self_excluded': self_code in excluded,
        'series': series,
        'median': median,
        'rank': rank,
        'profile': profile,
        'ken': ken,
    }
    (ROOT / 'data' / 'compare.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')

    keys = list(series[self_code][latest_y])
    lines = [','.join(['団体コード', '団体名', '年度'] + keys)]
    for c, name in targets.items():
        for y in years:
            lines.append(','.join([c, name, y] + ['' if series[c][y][k] is None else str(series[c][y][k]) for k in keys]))
    (ROOT / 'data' / 'compare.csv').write_text('\ufeff' + '\r\n'.join(lines) + '\r\n', encoding='utf-8')

    embed('cmp-data', 'KM_CMP', out)
    print('data/compare.json, data/compare.csv と index.html を更新しました。')


if __name__ == '__main__':
    main()
