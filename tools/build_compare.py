"""近隣・類似団体との比較データ（data/compare.json / .csv）を作り、index.html に埋め込む。

元データはすべて総務省の公開 xlsx。初回はダウンロードして tools/.cache/ に置く。
対象自治体・近隣自治体・類似団体・類似団体区分・都道府県コードは site.config.json から読み込む。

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

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from embed import ROOT, embed, load_config, valid_muni_code  # noqa: E402

CACHE = ROOT / 'tools' / '.cache'
BASE = 'https://www.soumu.go.jp/main_content/'

# 総務省ファイル ID 定義は tools/ref/soumu_files.json から読み込む（年度更新時にコード改変不要）
SOUMU_FILES = json.loads((ROOT / 'tools' / 'ref' / 'soumu_files.json').read_text(encoding='utf-8'))
KESSAN = {y: (v['label'], v['city'], v['town']) for y, v in SOUMU_FILES['kessan'].items()}
RUIJI_LIST = SOUMU_FILES['ruiji_list']
AGE = SOUMU_FILES['age']


def fetch(fid):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f'{fid}.xlsx'
    if p.exists():
        if p.read_bytes()[:2] != b'PK':
            raise SystemExit(f'キャッシュが壊れています: {p}\nこのファイルを削除して再実行してください。')
        return p
    url = BASE + f'{fid}.xlsx'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        raw = urllib.request.urlopen(req, timeout=60).read()
    except Exception as e:
        raise SystemExit(f'総務省データの取得に失敗しました（{url}）: {e}')
    if raw[:2] != b'PK':
        raise SystemExit(f'総務省データ（{url}）が有効な Excel（xlsx）ではありません。URL やネットワーク環境を確認してください。')
    p.write_bytes(raw)
    return p


def open_wb(fid):
    """キャッシュ済み Excel を開く。破損や途中切れなら日本語で案内して止める。"""
    try:
        import openpyxl
    except ImportError:
        raise SystemExit('openpyxl がインストールされていません。pip install openpyxl を実行してください。')
    p = fetch(fid)
    try:
        return openpyxl.load_workbook(p, read_only=True, data_only=True)
    except Exception as e:
        raise SystemExit(f'Excel の読み込みに失敗しました（{p}）: {e}\nファイルを削除して再実行してください。')


PREF_TABLE_TITLE_PATS = {
    't1_1': (r'(?:1|１)[-－](?:1|１)', r'単年度収支'),
    't1_2': (r'(?:1|１)[-－](?:2|２)|単年度収支', None),
    't1_3': (r'(?:1|１)[-－](?:3|３)|実質収支比率', None),
    't3_2': (r'(?:3|３)[-－](?:2|２)|歳入内訳', None),
    't5_2': (r'(?:5|５)[-－](?:2|２)|目的別歳出', None),
    't6_2': (r'(?:6|６)[-－](?:2|２)|性質別歳出', None),
    't13_2': (r'(?:13|１３)[-－](?:2|２)|基金の状況', None),
    't17_2_3': (r'(?:17|１７)[-－](?:2|２)|差引現在高', None),
}

MUNI_TABLE_TITLE_PATS = [
    r'概況',
    r'歳入',
    r'目的別',
    r'性質別',
    r'積立金|地方債|現在高',
]


def _norm_digits(s):
    return str(s).translate(str.maketrans('０１２３４５６７８９', '0123456789'))


def validate_soumu_files(soumu=None):
    """soumu_files.json 内で異なる年度・表に同じファイル ID が重複登録されていないか検証する。"""
    sf = SOUMU_FILES if soumu is None else soumu
    for sec in ('kessan', 'pref_kessan'):
        seen = {}
        for y, body in (sf.get(sec) or {}).items():
            if not isinstance(body, dict):
                continue
            items = []
            if sec == 'kessan':
                for kind in ('city', 'town'):
                    for idx, fid in enumerate(body.get(kind) or []):
                        items.append((f'{y}.{kind}[{idx}]', str(fid)))
            else:
                for k, fid in body.items():
                    items.append((f'{y}.{k}', str(fid)))
            for loc, fid in items:
                if fid in seen:
                    raise SystemExit(
                        f'tools/ref/soumu_files.json の {sec} で同じファイル ID（{fid}）が重複しています: '
                        f'{seen[fid]} と {loc}。年度や表の取り違えがないか確認してください。'
                    )
                seen[fid] = loc


def load_table(fid, expected_year=None, expected_idx=None):
    """決算状況調の1表を {団体コード: {見出し: 値}} にする。見出しは複数行を '/' でつなぐ。"""
    out = {}
    wb = open_wb(fid)
    checked_meta = False
    for ws in wb:
        rows = list(ws.iter_rows(values_only=True))
        if not checked_meta and rows:
            checked_meta = True
            head_txt = _norm_digits(' '.join(
                str(c).replace('\n', '') for r in rows[:16] if r for c in r if c is not None
            ))
            if expected_idx is not None and 0 <= expected_idx < len(MUNI_TABLE_TITLE_PATS):
                pat = MUNI_TABLE_TITLE_PATS[expected_idx]
                if not re.search(pat, head_txt):
                    raise SystemExit(
                        f'総務省ファイル {fid} の表題が想定（{pat}）と一致しません。'
                        'tools/ref/soumu_files.json の配列順序を確認してください。'
                    )
            if expected_year and re.fullmatch(r'R(\d+)', expected_year):
                exp_n = int(expected_year[1:])
                fy_hits = {int(m.group(1)) for m in re.finditer(r'令和(\d+)年度', head_txt)}
                if not fy_hits:
                    fy_hits = {int(m.group(1)) for m in re.finditer(r'令(\d+)\.10\.1現在', head_txt)}
                if fy_hits and exp_n not in fy_hits:
                    raise SystemExit(
                        f'総務省ファイル {fid} の見出し年度（令和{sorted(fy_hits)}年度）が指定年度（{expected_year}）と一致しません。'
                        'tools/ref/soumu_files.json のファイル ID を確認してください。'
                    )
        h = next((i for i, r in enumerate(rows) if r and '団体名' in [str(c).strip() if c else '' for c in r]), None)
        if h is None:
            continue
        ncol = max(len(r) for r in rows)
        hdr = []
        for j in range(ncol):
            parts = [str(rows[i][j]).replace('\n', '').replace('　', '') for i in range(h, h + 6)
                     if j < len(rows[i]) and rows[i][j] not in (None, '')]
            hdr.append('/'.join(parts))
        for r in rows[h + 6:]:
            if r and len(r) > 14 and r[14] and re.fullmatch(r'\d{6}', str(r[14])):
                out.setdefault(str(r[14]), {}).update({hdr[j]: r[j] for j in range(15, len(r)) if r[j] is not None})
    if not out:
        raise SystemExit(f'総務省の表（{fid}）からデータを読み込めませんでした。表の見出し形式が変わったか、ファイルが破損している可能性があります。')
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


PREF_KESSAN = SOUMU_FILES.get('pref_kessan', {})
PREF_PROFILE = SOUMU_FILES.get('pref_profile', {})
PREF_NAMES = [
    '北海道', '青森県', '岩手県', '宮城県', '秋田県', '山形県', '福島県',
    '茨城県', '栃木県', '群馬県', '埼玉県', '千葉県', '東京都', '神奈川県',
    '新潟県', '富山県', '石川県', '福井県', '山梨県', '長野県', '岐阜県',
    '静岡県', '愛知県', '三重県', '滋賀県', '京都府', '大阪府', '兵庫県',
    '奈良県', '和歌山県', '鳥取県', '島根県', '岡山県', '広島県', '山口県',
    '徳島県', '香川県', '愛媛県', '高知県', '福岡県', '佐賀県', '長崎県',
    '熊本県', '大分県', '宮崎県', '鹿児島県', '沖縄県',
]


def _pref_code(idx):
    base = f'{idx:02d}000'
    cd = (11 - sum(int(d) * w for d, w in zip(base, (6, 5, 4, 3, 2))) % 11) % 10
    return f'{base}{cd}'


PREF_NAME_TO_CODE = {nm: _pref_code(i) for i, nm in enumerate(PREF_NAMES, 1)}
PREF_CODE_TO_NAME = {c: nm for nm, c in PREF_NAME_TO_CODE.items()}


def load_pref_rows(fid, expected_key=None, expected_year=None):
    """都道府県決算状況調の1表から {団体コード: row_tuple} とヘッダ行群を返す。"""
    wb = open_wb(fid)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if expected_key in PREF_TABLE_TITLE_PATS:
        head_txt = _norm_digits(' '.join(
            str(c).replace('\n', '') for r in rows[:6] if r for c in r if c is not None
        ))
        inc_pat, exc_pat = PREF_TABLE_TITLE_PATS[expected_key]
        if not re.search(inc_pat, head_txt) or (exc_pat and re.search(exc_pat, head_txt)):
            raise SystemExit(
                f'都道府県決算状況調ファイル {fid}（キー: {expected_key}）の表題が想定と一致しません。'
                'tools/ref/soumu_files.json のキーとファイル ID の対応を確認してください。'
            )
        if expected_year and re.fullmatch(r'R(\d+)', expected_year):
            exp_n = int(expected_year[1:])
            fy_hits = {int(m.group(1)) for m in re.finditer(r'令和(\d+)年度', head_txt)}
            if fy_hits and exp_n not in fy_hits:
                raise SystemExit(
                    f'都道府県決算状況調ファイル {fid}（{expected_key}）の見出し年度（令和{sorted(fy_hits)}年度）が'
                    f'指定年度（{expected_year}）と一致しません。tools/ref/soumu_files.json を確認してください。'
                )
    out = {}
    first_idx = None
    for idx, r in enumerate(rows):
        if not r or r[0] is None:
            continue
        nm = re.sub(r'[\s　]+', '', str(r[0]))
        if nm in PREF_NAME_TO_CODE:
            code = PREF_NAME_TO_CODE[nm]
            if code in out:
                raise SystemExit(f'都道府県決算状況調（{fid}）に「{nm}」の行が重複しています。')
            if first_idx is None:
                first_idx = idx
            out[code] = r
    # R2 等の分冊シート（17-2 その3 等）は都道府県名列が省略され、'(A)' 見出し直後から47都道府県が JIS 順に並ぶ
    if not out:
        a_idx = next((i for i, r in enumerate(rows) if r and any(str(c).strip() == '(A)' for c in r[:5])), None)
        if a_idx is not None and a_idx + 1 + len(PREF_NAMES) <= len(rows):
            first_idx = a_idx + 1
            for offset, nm in enumerate(PREF_NAMES):
                out[PREF_NAME_TO_CODE[nm]] = rows[first_idx + offset]
    if len(out) != len(PREF_NAMES):
        raise SystemExit(f'都道府県決算状況調（{fid}）から 47 都道府県分の行を読み込めませんでした（取得: {len(out)}件）。')
    return out, rows[:first_idx]


def load_aging_map(age_fid, targets):
    """年齢階級別人口 Excel の見出し行から列位置を検出し、{団体コード: 高齢化率(%)} を返す。"""
    ws = open_wb(age_fid).active
    rows = list(ws.iter_rows(values_only=True))
    col_code = col_sex = col_total = None
    cols_65 = []
    for r in rows[:6]:
        if not r:
            continue
        for j, cell in enumerate(r):
            if cell is None:
                continue
            s = re.sub(r'[\s　]+', '', str(cell))
            if s == '団体コード' and col_code is None:
                col_code = j
            elif s == '性別' and col_sex is None:
                col_sex = j
            elif s == '総数' and col_total is None:
                col_total = j
            elif re.match(r'^(?:65|70|75|80|85|90|95|100)歳', s) and j not in cols_65:
                cols_65.append(j)
    if None in (col_code, col_sex, col_total) or len(cols_65) != 8:
        raise SystemExit(
            f'年齢階級別人口（{age_fid}）の見出し列を検出できませんでした'
            f'（code={col_code}, sex={col_sex}, total={col_total}, 65+列={len(cols_65)}）。'
        )
    max_col = max(col_code, col_sex, col_total, max(cols_65))
    aging = {}
    for r in rows:
        if not r or len(r) <= max_col or r[col_sex] != '計':
            continue
        c = str(r[col_code])
        if c in targets and r[col_total]:
            vals = [num(r[j], dash_as_zero=True) or 0 for j in cols_65]
            aging[c] = round(sum(vals) / r[col_total] * 100, 1)
    return aging


def find_pref_col(hdr_rows, pat, start_col=1):
    """複数行ヘッダを縦に結合して正規表現に一致する列番号を返す。"""
    ncol = max((len(r) for r in hdr_rows), default=0)
    for j in range(start_col, ncol):
        h = '/'.join(
            re.sub(r'[\s　]+', '', str(r[j]))
            for r in hdr_rows
            if j < len(r) and r[j] not in (None, '')
        )
        if re.search(pat, h):
            return j
    return None


def require_pref_col(hdr_rows, pat, label, start_col=1):
    """複数行ヘッダから必須の列番号を取得する。見つからなければエラー終了する。"""
    col = find_pref_col(hdr_rows, pat, start_col=start_col)
    if col is None:
        raise SystemExit(
            f'都道府県決算状況調の表から「{label}」の列（パターン: {pat}）が見つかりませんでした。'
            '総務省の様式変更またはキャッシュ破損の可能性があります。'
        )
    return col


def load_pref_juki_pops(prof_fids):
    """都道府県財政指数表 第1表の各年度ファイルから、年度(R2等)→{団体コード: 翌年1月1日住基人口} を構築する。"""
    pops_by_year = {}
    for _, fid in sorted(prof_fids.items()):
        ws = open_wb(fid).active
        rows = list(ws.iter_rows(values_only=True))
        col_to_fy = {}
        for r in rows[:10]:
            if not r:
                continue
            for j, cell in enumerate(r):
                if not cell:
                    continue
                s = re.sub(r'[\s　]+', '', str(cell))
                m = re.search(r'人口[（(]令(\d+)\.1\.1[）)]', s)
                if m:
                    fy_num = int(m.group(1)) - 1
                    if fy_num >= 1:
                        col_to_fy[j] = f'R{fy_num}'
        if not col_to_fy:
            raise SystemExit(f'都道府県財政指数表（{fid}）から住民基本台帳人口の列見出し（人口(令X.1.1)）を検出できませんでした。')
        for r in rows:
            if not r or len(r) <= max(col_to_fy) or not r[1]:
                continue
            nm = re.sub(r'[\s　]+', '', str(r[1]))
            if nm in PREF_NAME_TO_CODE:
                c = PREF_NAME_TO_CODE[nm]
                for j, fy in col_to_fy.items():
                    val = num(r[j], dash_as_zero=False)
                    if val is not None:
                        pops_by_year.setdefault(fy, {})[c] = int(val)
    return pops_by_year


def main_prefecture(cfg):
    """都道府県版（category='prefecture'）の data/compare.json・compare.csv を生成する。"""
    validate_soumu_files()
    muni = cfg['municipality']
    cmp_cfg = cfg['compare']
    feat = cfg.get('features', {})
    self_code = str(muni['code'])
    self_name = muni['name']
    if self_code not in PREF_CODE_TO_NAME:
        raise SystemExit(f'都道府県コードが正しくありません: {self_code}（{self_name}）')
    kinrin = cmp_cfg.get('kinrinCodes', {}) if feat.get('kinrin', True) else {}
    ruiji = cmp_cfg.get('ruijiCodes', {}) if feat.get('ruiji', True) else {}
    if self_code in kinrin:
        raise SystemExit(f'compare.kinrinCodes に自団体コード（{self_code}）が含まれています。自団体を除いてください。')
    if self_code in ruiji:
        raise SystemExit(f'compare.ruijiCodes に自団体コード（{self_code}）が含まれています。自団体を除いてください。')
    group_name = cmp_cfg.get('ruijiGroup', '') if (feat.get('ruiji', True) or feat.get('kikin', True)) else ''

    req_years = cmp_cfg.get('years') or list(PREF_KESSAN)
    missing_y = [y for y in req_years if y not in PREF_KESSAN]
    if missing_y:
        raise SystemExit(
            f'compare.years に未登録の年度が含まれています: {missing_y}。'
            f'tools/ref/soumu_files.json の pref_kessan（現在: {list(PREF_KESSAN)}）に追記してください。'
        )
    years = list(req_years)
    latest_y = years[-1]
    if latest_y not in PREF_PROFILE:
        raise SystemExit(
            f'最新年度 {latest_y} の都道府県財政指数表が tools/ref/soumu_files.json の pref_profile に登録されていません。'
        )
    prof_fid = PREF_PROFILE[latest_y]
    age_fid = AGE.get(latest_y) or AGE[sorted(AGE)[-1]]
    if latest_y not in AGE:
        print(f'警告: {latest_y} の AGE が未登録のため {sorted(AGE)[-1]} の表を使います。', file=sys.stderr)

    # 財政指数表 第1表（各年度の翌年1月1日時点の住民基本台帳人口・最新年度の面積・産業・B1〜E/Fグループ）
    pops_by_year = load_pref_juki_pops(PREF_PROFILE)
    missing_pop_y = [y for y in years if len(pops_by_year.get(y, {})) < len(PREF_NAMES)]
    if missing_pop_y:
        raise SystemExit(
            f'compare.years のうち住民基本台帳人口が取得できない年度があります: {missing_pop_y}。'
            'tools/ref/soumu_files.json の pref_profile に該当年度（または翌年度）のファイル ID を追記してください。'
        )

    prof_wb = open_wb(prof_fid)
    prof_ws = prof_wb.active
    prof_data, groups_map = {}, {}
    cur_grp = None
    for r in prof_ws.iter_rows(values_only=True):
        if r and r[0] and re.fullmatch(r'[A-F]\d?|東京都', str(r[0]).strip()):
            cur_grp = str(r[0]).strip()
        if not r or len(r) < 22 or not r[1]:
            continue
        nm = re.sub(r'[\s　]+', '', str(r[1]))
        if nm in PREF_NAME_TO_CODE:
            c = PREF_NAME_TO_CODE[nm]
            grp = 'F' if nm == '東京都' else (cur_grp or '')
            groups_map[c] = grp
            prof_data[c] = {
                'area': num(r[10], dash_as_zero=False),
                'ind1': num(r[17], dash_as_zero=False),
                'ind2': num(r[19], dash_as_zero=False),
                'ind3': num(r[21], dash_as_zero=False),
            }

    group = [c for c, g in groups_map.items() if group_name and g == group_name]
    if group_name:
        if not group:
            cands = '、'.join(sorted({g for g in groups_map.values() if g}))
            hint = f'\n総務省データ上の {self_name} のグループは "{groups_map.get(self_code)}" です。' if self_code in groups_map else ''
            raise SystemExit(f'都道府県グループ "{group_name}" に該当する団体が 0 件でした。{hint}\n登録されているグループ一覧: {cands}')
        if self_code not in group:
            raise SystemExit(
                f'自団体（{self_name} / {self_code}）はグループ "{group_name}" に含まれていません'
                f'（総務省データ上のグループは "{groups_map.get(self_code)}" です）。'
            )
        outside = [f'{c}（{nm}）' for c, nm in ruiji.items() if c not in group]
        if outside:
            print(
                f'警告: compare.ruijiCodes のうちグループ "{group_name}" 外の団体があります: '
                + '、'.join(outside) + '。必要なら compare.ruijiNote に理由を記載してください。',
                file=sys.stderr,
            )

    targets = {self_code: self_name, **kinrin, **ruiji}
    for c, nm in targets.items():
        if c not in PREF_CODE_TO_NAME:
            raise SystemExit(f'都道府県コード {c}（{nm}）が不正です。')
        if re.sub(r'[\s　]+', '', PREF_CODE_TO_NAME[c]) != re.sub(r'[\s　]+', '', str(nm)):
            raise SystemExit(f'団体コード {c} の自治体名が一致しません: 設定="{nm}" / 総務省="{PREF_CODE_TO_NAME[c]}"')

    series, median, rank = {c: {} for c in targets}, {}, {}
    profile, ken = {}, {}
    prev_bond_end = {}
    prev_bond_y = None

    for y in years:
        fids = PREF_KESSAN[y]
        r11, _ = load_pref_rows(fids['t1_1'], 't1_1', y)
        r12, _ = load_pref_rows(fids['t1_2'], 't1_2', y)
        r13, _ = load_pref_rows(fids['t1_3'], 't1_3', y)
        r32, h32 = load_pref_rows(fids['t3_2'], 't3_2', y)
        r52, h52 = load_pref_rows(fids['t5_2'], 't5_2', y)
        r62, h62 = load_pref_rows(fids['t6_2'], 't6_2', y)
        r132, _ = load_pref_rows(fids['t13_2'], 't13_2', y)
        r172, h172 = load_pref_rows(fids['t17_2_3'], 't17_2_3', y)

        col_tax = require_pref_col(h32, r'一/地方税', f'{y} 地方税')
        col_minsei = require_pref_col(h52, r'三/民生費', f'{y} 民生費')
        col_kyoiku = require_pref_col(h52, r'十一/教育費', f'{y} 教育費')
        col_kensetsu = require_pref_col(h62, r'六/普通建設事業費', f'{y} 普通建設事業費')
        # 17-2-3: 公式決算カード一致のため「総計（1～31/30）」があれば総計、なければ「合計（1～30）」を採用。
        # 年度間連続性の検算は R2〜R6 共通の「合計（1～30/29）」どうしで行う。
        col_bond_sum_start = require_pref_col(h172, r'^合計（1～\d+）', f'{y} 地方債合計')
        col_bond_sum = require_pref_col(h172, r'差引現在高', f'{y} 地方債合計差引現在高', start_col=col_bond_sum_start)
        col_bond_total_start = find_pref_col(h172, r'^総計（1～\d+）')
        col_bond = (
            require_pref_col(h172, r'差引現在高', f'{y} 地方債総計差引現在高', start_col=col_bond_total_start)
            if col_bond_total_start is not None else col_bond_sum
        )
        is_consecutive = (
            prev_bond_y is not None
            and re.fullmatch(r'R\d+', prev_bond_y)
            and re.fullmatch(r'R\d+', y)
            and int(y[1:]) - int(prev_bond_y[1:]) == 1
        )
        if prev_bond_end and is_consecutive:
            bad_cont = []
            for c in PREF_CODE_TO_NAME:
                prev_e = prev_bond_end.get(c)
                cur_s = num(r172[c][col_bond_sum_start])
                if prev_e and cur_s is not None and abs(cur_s - prev_e) / prev_e > 0.01:
                    bad_cont.append(f'{PREF_CODE_TO_NAME[c]}({prev_bond_y}末={prev_e:,} / {y}期首={cur_s:,})')
            if bad_cont:
                raise SystemExit(
                    f'地方債残高の年度間連続性エラー（{prev_bond_y}→{y}で1%超の乖離）: ' + '、'.join(bad_cont[:3])
                )
        prev_bond_end = {c: num(r172[c][col_bond_sum]) for c in PREF_CODE_TO_NAME}
        prev_bond_y = y

        per = {}
        for c in PREF_CODE_TO_NAME:
            pop = pops_by_year[y].get(c)
            def pc(x):
                x = num(x)
                return None if (x is None or not pop) else round(x * 1000 / pop)
            a11, a12, a13 = r11[c], r12[c], r13[c]
            a132 = r132[c]
            ssk = num(a13[5], dash_as_zero=False)
            zaicho = num(a132[6])
            gensai = num(a132[18])
            tokutei = num(a132[30])
            ktot = num(a132[42])
            bond = num(r172[c][col_bond])
            z_idx = num(a13[11], dash_as_zero=False)
            per[c] = {
                'pop': pop,
                'zaiseiryoku': round(z_idx, 2) if z_idx is not None else None,
                'keijo': num(a13[8], dash_as_zero=False),
                'jisshitsu_kosai': num(a13[14], dash_as_zero=False),
                'shorai_futan': num(a13[15], dash_as_zero=True),
                'zaicho_ratio': round(zaicho / ssk * 100, 1) if (zaicho is not None and ssk) else None,
                'saishutsu_pc': pc(a11[2]),
                'chihozei_pc': pc(r32[c][col_tax]),
                'furusato_pc': None,
                'chihosai_pc': pc(bond),
                'minsei_pc': pc(r52[c][col_minsei]),
                'kyoiku_pc': pc(r52[c][col_kyoiku]),
                'kensetsu_pc': pc(r62[c][col_kensetsu]),
                'shokuin_pk': None,
                'ssk': ssk,
                'kikin_total': ktot,
                'kikin_zaicho': zaicho,
                'kikin_gensai': gensai,
                'kikin_tokutei': tokutei,
                'chihosai': bond,
                'tannendo': num(a12[1]),
                'tsumitate': num(a12[3]),
                'kuriage': num(a12[4]),
                'torikuzushi': num(a12[5]),
                'jisshitsu_tannendo': num(a12[6]),
            }
        for c in targets:
            series[c][y] = per[c]
        if group:
            median[y] = {}
            for k in per[self_code]:
                if k == 'pop' or k in RAW:
                    continue
                vals = [per[c][k] for c in group if per[c][k] is not None]
                median[y][k] = round(statistics.median(vals), 2) if vals else None
            rank[y] = {}
            for k, sign in RANK.items():
                vals = [per[c][k] for c in group if per[c][k] is not None]
                me = per[self_code][k]
                rank[y][k] = None if (me is None or not vals) else {
                    'rank': 1 + sum(1 for v in vals if (v - me) * sign < 0),
                    'n': len(vals),
                    'ties': sum(1 for v in vals if v == me),
                }
        if y == latest_y:
            if feat.get('kinrin', True) and feat.get('kenCompare', True):
                ken = {c: {'name': PREF_CODE_TO_NAME[c], **{k: v for k, v in per[c].items() if k not in RAW}} for c in PREF_CODE_TO_NAME}
            for c in targets:
                pd = prof_data.get(c, {})
                profile[c] = {'area': pd.get('area'), 'ind1': pd.get('ind1'), 'ind2': pd.get('ind2'), 'ind3': pd.get('ind3')}

    # 高齢化率（65歳以上の割合）
    for c, ag in load_aging_map(age_fid, targets).items():
        profile[c]['aging'] = ag

    out = {
        'isSample': False,
        'years': years,
        'names': targets,
        'self': self_code,
        'kinrin': list(kinrin),
        'ruiji': list(ruiji),
        'group': group_name,
        'group_total': len(group),
        'group_selected': len(group),
        'self_excluded': False,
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
    print('都道府県版 data/compare.json, data/compare.csv と index.html を更新しました。')


def main():
    cfg = load_config()
    muni = cfg['municipality']
    if muni.get('category') == 'prefecture' or muni.get('type') in ('都', '道', '府', '県'):
        main_prefecture(cfg)
        return
    cmp_cfg = cfg['compare']
    feat = cfg.get('features', {})
    self_code = str(muni['code'])
    self_name = muni['name']
    kinrin = cmp_cfg.get('kinrinCodes', {}) if feat.get('kinrin', True) else {}
    ruiji = cmp_cfg.get('ruijiCodes', {}) if feat.get('ruiji', True) else {}
    if self_code in kinrin:
        raise SystemExit(f'compare.kinrinCodes に自団体コード（{self_code}）が含まれています。自団体を除いてください。')
    if self_code in ruiji:
        raise SystemExit(f'compare.ruijiCodes に自団体コード（{self_code}）が含まれています。自団体を除いてください。')
    group_name = cmp_cfg.get('ruijiGroup', '') if (feat.get('ruiji', True) or feat.get('kikin', True)) else ''
    pref_code = (
        str(muni.get('prefCode', '') or '')
        if (feat.get('kinrin', True) and feat.get('kenCompare', True) and muni.get('category', 'city') in ('city', 'designated'))
        else ''
    )
    ken_expected = cmp_cfg.get('kenExpectedCount')

    validate_soumu_files()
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
        ws = open_wb(ruiji_fid).active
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
        outside = [f'{c}（{nm}）' for c, nm in ruiji.items() if c not in group]
        if outside:
            print(
                f'警告: compare.ruijiCodes のうち類似団体区分 "{group_name}" 外の自治体があります: '
                + '、'.join(outside)
                + '。あえて区分外を比較先に含める場合は、その理由を site.config.json の compare.ruijiNote に記載してください。',
                file=sys.stderr,
            )
    selected = [c for c in group if c not in excluded]

    targets = {self_code: self_name, **kinrin, **ruiji}

    # 県内市一覧（prefCode 2桁。東京都 '13' は特別区 131xxx を除き市 132xxx のみ、他道府県は政令市 xx1xxx + 一般市 xx2xxx）
    ken_cities = {}
    if pref_code:
        city_digit = '2' if pref_code == '13' else '[12]'
        pat = re.compile(rf'^{re.escape(pref_code)}{city_digit}\d{{3}}$')
        for ws in open_wb(KESSAN[latest_y][1][0]):
            for r in ws.iter_rows(values_only=True):
                if r and len(r) > 15 and r[14] and pat.fullmatch(str(r[14])) and r[15]:
                    ken_cities[str(r[14])] = str(r[15]).strip()
        if ken_expected is not None and len(ken_cities) != ken_expected:
            raise SystemExit(f'県内の市数が想定（{ken_expected}）と一致しません: {len(ken_cities)}')

    series, median, rank = {c: {} for c in targets}, {}, {}
    profile, ken = {}, {}

    for y in years:
        _, city, town = KESSAN[y]
        tables = [{**load_table(a, y, idx), **load_table(b, y, idx)} for idx, (a, b) in enumerate(zip(city, town))]
        per = {}
        for c in set(selected) | set(targets) | set(ken_cities):
            if c in tables[0]:
                per[c] = indicators([tb.get(c, {}) for tb in tables])
        for c in targets:
            if c not in per:
                hints = []
                if not valid_muni_code(c):
                    hints.append('6桁コードの末尾の検査数字（チェックディジット）が誤っています。')
                elif re.fullmatch(r'\d{2}000\d', str(c)):
                    hints.append('都道府県コードは総務省「市町村別決算状況調」の対象外です。')
                key = re.sub(r'[\s　]+', '', str(targets[c])).rstrip('市区町村')
                if key:
                    cands = []
                    for code_k, row in tables[0].items():
                        nm = str(pick(row, r'団体名') or '').strip()
                        if nm and key in re.sub(r'[\s　]+', '', nm):
                            cands.append(f'{code_k}（{nm}）')
                    if cands:
                        hints.append('近い名前の候補: ' + '、'.join(cands[:5]))
                hint_txt = ('\n' + '\n'.join(hints)) if hints else ''
                raise SystemExit(f'{y}: 団体コード {c}（{targets[c]}）が決算状況調に見つかりません。{hint_txt}')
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
    for c, ag in load_aging_map(age_fid, targets).items():
        profile[c]['aging'] = ag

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
