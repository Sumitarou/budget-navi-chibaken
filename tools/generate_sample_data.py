"""架空の自治体「サンプル市」の整合データを生成するスクリプト。

テンプレートの動作確認用データ（総額 300.0 億円、前年度 285.0 億円、人口 50,000 人）を生成し、
data/*.json, data/*.csv, tools/ref/*.json を出力します。

使い方:
    python3 tools/generate_sample_data.py
    python3 tools/build_site.py
    python3 tools/check.py
"""
import csv
import json
import pathlib
import struct
import sys
import zlib

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        try:
            _stream.reconfigure(encoding='utf-8')
        except Exception:
            pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
REF = ROOT / 'tools' / 'ref'


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def write_csv(path, rows):
    if not rows:
        return
    fields = [k for k in rows[0].keys() if k != 'isSample']
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ('' if r.get(k) is None else r.get(k)) for k in fields})


def build_budget_data():
    # 総額: 30,000,000千円（300.0億円） / 前年度: 28,500,000千円（285.0億円）
    rev_kan = [
        {'no': 1, 'kan': '市税', 'amount': 7800000, 'prev': 7650000, 'group': '市税'},
        {'no': 2, 'kan': '地方譲与税', 'amount': 280000, 'prev': 270000, 'group': '譲与税・各種交付金'},
        {'no': 3, 'kan': '利子割交付金', 'amount': 10000, 'prev': 8000, 'group': '譲与税・各種交付金'},
        {'no': 4, 'kan': '配当割交付金', 'amount': 30000, 'prev': 25000, 'group': '譲与税・各種交付金'},
        {'no': 5, 'kan': '株式等譲渡所得割交付金', 'amount': 30000, 'prev': 22000, 'group': '譲与税・各種交付金'},
        {'no': 6, 'kan': '法人事業税交付金', 'amount': 120000, 'prev': 115000, 'group': '譲与税・各種交付金'},
        {'no': 7, 'kan': '地方消費税交付金', 'amount': 1250000, 'prev': 1200000, 'group': '地方消費税交付金'},
        {'no': 8, 'kan': '地方特例交付金', 'amount': 80000, 'prev': 60000, 'group': '譲与税・各種交付金'},
        {'no': 9, 'kan': '地方交付税', 'amount': 5800000, 'prev': 5600000, 'group': '地方交付税'},
        {'no': 10, 'kan': '分担金及び負担金', 'amount': 150000, 'prev': 140000, 'group': 'その他の収入'},
        {'no': 11, 'kan': '使用料及び手数料', 'amount': 420000, 'prev': 410000, 'group': 'その他の収入'},
        {'no': 12, 'kan': '国庫支出金', 'amount': 6200000, 'prev': 5900000, 'group': '国庫支出金'},
        {'no': 13, 'kan': '県支出金', 'amount': 1800000, 'prev': 1700000, 'group': '県支出金'},
        {'no': 14, 'kan': '財産収入', 'amount': 120000, 'prev': 110000, 'group': 'その他の収入'},
        {'no': 15, 'kan': '寄附金', 'amount': 550000, 'prev': 520000, 'group': 'その他の収入'},
        {'no': 16, 'kan': '繰入金', 'amount': 2100000, 'prev': 1850000, 'group': '基金の取り崩しなど'},
        {'no': 17, 'kan': '繰越金', 'amount': 300000, 'prev': 280000, 'group': 'その他の収入'},
        {'no': 18, 'kan': '諸収入', 'amount': 960000, 'prev': 940000, 'group': 'その他の収入'},
        {'no': 19, 'kan': '市債', 'amount': 2000000, 'prev': 1700000, 'group': '市債'},
    ]
    assert sum(r['amount'] for r in rev_kan) == 30000000
    assert sum(r['prev'] for r in rev_kan) == 28500000

    rev_kou = [
        {'kan': '市税', 'kou': '市民税', 'amount': 3400000},
        {'kan': '市税', 'kou': '固定資産税', 'amount': 3300000},
        {'kan': '市税', 'kou': '軽自動車税', 'amount': 250000},
        {'kan': '市税', 'kou': '市たばこ税', 'amount': 450000},
        {'kan': '市税', 'kou': '都市計画税', 'amount': 400000},
        {'kan': '地方譲与税', 'kou': '自動車重量譲与税', 'amount': 200000},
        {'kan': '地方譲与税', 'kou': '森林環境譲与税', 'amount': 80000},
        {'kan': '利子割交付金', 'kou': '利子割交付金', 'amount': 10000},
        {'kan': '配当割交付金', 'kou': '配当割交付金', 'amount': 30000},
        {'kan': '株式等譲渡所得割交付金', 'kou': '株式等譲渡所得割交付金', 'amount': 30000},
        {'kan': '法人事業税交付金', 'kou': '法人事業税交付金', 'amount': 120000},
        {'kan': '地方消費税交付金', 'kou': '地方消費税交付金', 'amount': 1250000},
        {'kan': '地方特例交付金', 'kou': '地方特例交付金', 'amount': 80000},
        {'kan': '地方交付税', 'kou': '地方交付税', 'amount': 5800000},
        {'kan': '分担金及び負担金', 'kou': '負担金', 'amount': 150000},
        {'kan': '使用料及び手数料', 'kou': '使用料', 'amount': 240000},
        {'kan': '使用料及び手数料', 'kou': '手数料', 'amount': 180000},
        {'kan': '国庫支出金', 'kou': '国庫負担金', 'amount': 3200000},
        {'kan': '国庫支出金', 'kou': '国庫補助金', 'amount': 2950000},
        {'kan': '国庫支出金', 'kou': '委託金', 'amount': 50000},
        {'kan': '県支出金', 'kou': '県負担金', 'amount': 1050000},
        {'kan': '県支出金', 'kou': '県補助金', 'amount': 650000},
        {'kan': '県支出金', 'kou': '委託金', 'amount': 100000},
        {'kan': '財産収入', 'kou': '財産運用収入', 'amount': 120000},
        {'kan': '寄附金', 'kou': '寄附金', 'amount': 550000},
        {'kan': '繰入金', 'kou': '基金繰入金', 'amount': 2100000},
        {'kan': '繰越金', 'kou': '繰越金', 'amount': 300000},
        {'kan': '諸収入', 'kou': '貸付金元利収入', 'amount': 600000},
        {'kan': '諸収入', 'kou': '雑入', 'amount': 360000},
        {'kan': '市債', 'kou': '市債', 'amount': 2000000},
    ]

    rev_kikin = [
        {'fund': '財政調整基金', 'type': 'zaicho', 'amount': 1500000, 'prev': 1400000},
        {'fund': '学校施設整備基金', 'amount': 450000, 'prev': 300000},
        {'fund': '地域振興基金', 'amount': 120000, 'prev': 120000},
        {'fund': '福祉基金', 'amount': 30000, 'prev': 30000},
    ]

    # 歳出の款（財源内訳の合計: kenkoku=7,850,000, chihousai=2,000,000, sonota=2,750,000, ippan=17,400,000 -> 計30,000,000）
    exp_kan = [
        {'no': 1, 'kan': '議会費', 'amount': 240000, 'prev': 235000, 'kenkoku': 0, 'chihousai': 0, 'sonota': 0, 'ippan': 240000, 'group': '議会費'},
        {'no': 2, 'kan': '総務費', 'amount': 3200000, 'prev': 3050000, 'kenkoku': 250000, 'chihousai': 100000, 'sonota': 450000, 'ippan': 2400000, 'group': '総務費'},
        {'no': 3, 'kan': '民生費', 'amount': 9600000, 'prev': 9200000, 'kenkoku': 4500000, 'chihousai': 100000, 'sonota': 300000, 'ippan': 4700000, 'group': '民生費'},
        {'no': 4, 'kan': '衛生費', 'amount': 3400000, 'prev': 3300000, 'kenkoku': 900000, 'chihousai': 200000, 'sonota': 300000, 'ippan': 2000000, 'group': '衛生費'},
        {'no': 5, 'kan': '労働費', 'amount': 80000, 'prev': 80000, 'kenkoku': 0, 'chihousai': 0, 'sonota': 50000, 'ippan': 30000, 'group': 'その他の款'},
        {'no': 6, 'kan': '農林水産業費', 'amount': 720000, 'prev': 700000, 'kenkoku': 180000, 'chihousai': 50000, 'sonota': 90000, 'ippan': 400000, 'group': '農林水産業費'},
        {'no': 7, 'kan': '商工費', 'amount': 1350000, 'prev': 1300000, 'kenkoku': 120000, 'chihousai': 50000, 'sonota': 680000, 'ippan': 500000, 'group': '商工費'},
        {'no': 8, 'kan': '土木費', 'amount': 3300000, 'prev': 3150000, 'kenkoku': 700000, 'chihousai': 600000, 'sonota': 300000, 'ippan': 1700000, 'group': '土木費'},
        {'no': 9, 'kan': '消防費', 'amount': 950000, 'prev': 930000, 'kenkoku': 50000, 'chihousai': 50000, 'sonota': 50000, 'ippan': 800000, 'group': '消防費'},
        {'no': 10, 'kan': '教育費', 'amount': 4800000, 'prev': 4150000, 'kenkoku': 1150000, 'chihousai': 850000, 'sonota': 530000, 'ippan': 2270000, 'group': '教育費'},
        {'no': 11, 'kan': '災害復旧費', 'amount': 10000, 'prev': 10000, 'kenkoku': 0, 'chihousai': 0, 'sonota': 0, 'ippan': 10000, 'group': 'その他の款'},
        {'no': 12, 'kan': '公債費', 'amount': 2250000, 'prev': 2300000, 'kenkoku': 0, 'chihousai': 0, 'sonota': 0, 'ippan': 2250000, 'group': '公債費'},
        {'no': 13, 'kan': '予備費', 'amount': 100000, 'prev': 95000, 'kenkoku': 0, 'chihousai': 0, 'sonota': 0, 'ippan': 100000, 'group': 'その他の款'},
    ]
    assert sum(r['amount'] for r in exp_kan) == 30000000
    assert sum(r['prev'] for r in exp_kan) == 28500000
    for r in exp_kan:
        assert r['kenkoku'] + r['chihousai'] + r['sonota'] + r['ippan'] == r['amount']

    # 事業一覧（項の合計と完全一致させる）
    raw_projects = [
        ('議会費', '議会費', '議員報酬及び議会運営費', 240000, 12, 235000, 231000, 10),
        ('総務費', '総務管理費', '一般管理費人件費', 1150000, 18, 1100000, 1085000, 14),
        ('総務費', '総務管理費', '庁舎管理・DX推進事業', 650000, 22, 580000, 560000, 16),
        ('総務費', '総務管理費', 'ふるさと納税推進事業', 450000, 25, 420000, 415000, 18),
        ('総務費', '総務管理費', '財政調整基金積立金', 150000, 27, 150000, 150000, 20),
        ('総務費', '徴税費', '賦課徴収・税務システム事業', 480000, 30, 480000, 472000, 22),
        ('総務費', '戸籍住民基本台帳費', '戸籍・住民基本台帳管理事業', 320000, 34, 320000, 315000, 24),
        ('民生費', '社会福祉費', '障害者総合支援給付事業', 1850000, 40, 1780000, 1810000, 30),
        ('民生費', '社会福祉費', '国民健康保険特別会計繰出金', 750000, 43, 740000, 735000, 32),
        ('民生費', '高齢福祉費', '介護保険特別会計繰出金', 1400000, 47, 1360000, 1340000, 36),
        ('民生費', '高齢福祉費', '後期高齢者医療負担金・繰出金', 1100000, 49, 1050000, 1045000, 38),
        ('民生費', '児童福祉費', '子ども・子育て支援事業', 2100000, 54, 1950000, 1920000, 42),
        ('民生費', '児童福祉費', '児童手当給付事業', 1200000, 56, 1180000, 1175000, 44),
        ('民生費', '生活保護費', '生活保護扶助費', 1200000, 60, 1140000, 1130000, 48),
        ('衛生費', '保健衛生費', '予防接種・健康診査事業', 950000, 66, 920000, 890000, 54),
        ('衛生費', '保健衛生費', '脱炭素・再生可能エネルギー推進事業', 850000, 69, 820000, 510000, 56),
        ('衛生費', '清掃費', 'ごみ収集運搬・清掃工場運営事業', 1600000, 74, 1560000, 1540000, 60),
        ('労働費', '労働費', '勤労者支援・就労促進事業', 80000, 79, 80000, 76000, 64),
        ('農林水産業費', '農業費', '農業振興・農地保全事業', 540000, 82, 520000, 505000, 68),
        ('農林水産業費', '林業費', '森林環境整備事業', 180000, 86, 180000, 174000, 70),
        ('商工費', '商工費', '中小企業制度融資事業', 750000, 90, 730000, 720000, 74),
        ('商工費', '商工費', '商店街活性化・観光振興事業', 600000, 93, 570000, 545000, 76),
        ('土木費', '道路橋梁費', '道路維持補修・橋梁長寿命化事業', 1450000, 98, 1380000, 1320000, 82),
        ('土木費', '都市計画費', '公共下水道事業会計繰出金', 950000, 102, 920000, 910000, 85),
        ('土木費', '都市計画費', '地域公共交通・公園整備事業', 620000, 105, 580000, 560000, 88),
        ('土木費', '住宅費', '市営住宅管理・改修事業', 280000, 109, 270000, 265000, 90),
        ('消防費', '消防費', '常備消防・消防団運営事業', 720000, 114, 710000, 705000, 94),
        ('消防費', '消防費', '防災設備・避難所整備事業', 230000, 116, 220000, 212000, 96),
        ('教育費', '教育総務費', '中央小学校長寿命化改修事業', 1450000, 120, 850000, 830000, 100),
        ('教育費', '教育総務費', '教育ICT・GIGAスクール推進事業', 650000, 123, 620000, 610000, 102),
        ('教育費', '小学校費', '小学校運営・給食事業', 1150000, 127, 1130000, 1110000, 106),
        ('教育費', '中学校費', '中学校運営・部活動支援事業', 780000, 131, 770000, 755000, 110),
        ('教育費', '社会教育費', '図書館・公民館運営事業', 770000, 135, 780000, 760000, 114),
        ('災害復旧費', '災害復旧費', '公共施設災害復旧事業', 10000, 140, 10000, 4000, 118),
        ('公債費', '公債費', '市債元金償還金', 2100000, 142, 2140000, 2140000, 120),
        ('公債費', '公債費', '市債利子償還金', 150000, 143, 160000, 158000, 121),
        ('予備費', '予備費', '予備費', 100000, 145, 95000, None, None),
    ]

    projects = []
    for i, (kan, kou, name, amount, page, r7b, r7k, r7p) in enumerate(sorted(raw_projects, key=lambda x: -x[3]), 1):
        projects.append({
            'id': f'P{i:03d}',
            'kan': kan,
            'kou': kou,
            'name': name,
            'amount': amount,
            'page': page,
            'prev_budget': r7b,
            'prev_kessan': r7k,
            'prev_page': r7p,
            'isSample': True,
        })
    assert sum(p['amount'] for p in projects) == 30000000

    # exp_kou を projects から集計（款の順序を保持）
    kou_order = []
    kou_sum = {}
    for kan, kou, _, amount, *_ in raw_projects:
        key = (kan, kou)
        if key not in kou_sum:
            kou_order.append(key)
            kou_sum[key] = 0
        kou_sum[key] += amount
    exp_kou = [{'kan': k, 'kou': ko, 'amount': kou_sum[(k, ko)]} for k, ko in kou_order]

    population = [{'date': '2026-04-01', 'population': 50000, 'basis': '住民基本台帳（架空サンプルデータ）', 'code': '992011', 'isSample': True}]

    hojo = [
        {'name': '住宅用太陽光・蓄電池導入補助金', 'proj': '脱炭素・再生可能エネルギー推進事業', 'amount': 420000, 'page': 69, 'isSample': True},
        {'name': '認定こども園等施設整備補助金', 'proj': '子ども・子育て支援事業', 'amount': 280000, 'page': 54, 'isSample': True},
        {'name': '保育士確保・処遇改善補助金', 'proj': '子ども・子育て支援事業', 'amount': 115000, 'page': 55, 'isSample': True},
        {'name': '商店街空き店舗活用事業補助金', 'proj': '商店街活性化・観光振興事業', 'amount': 48000, 'page': 93, 'isSample': True},
        {'name': '新規就農者定着支援交付金', 'proj': '農業振興・農地保全事業', 'amount': 36000, 'page': 83, 'isSample': True},
        {'name': '移住定住・結婚新生活支援金', 'proj': 'ふるさと納税推進事業', 'amount': 32000, 'page': 26, 'isSample': True},
        {'name': '自主防災組織活動補助金', 'proj': '防災設備・避難所整備事業', 'amount': 18000, 'page': 116, 'isSample': True},
        {'name': '不妊治療・妊産婦健診助成金', 'proj': '予防接種・健康診査事業', 'amount': 24000, 'page': 67, 'isSample': True},
        {'name': '高齢者住宅改修費助成金', 'proj': '介護保険特別会計繰出金', 'amount': 15000, 'page': 48, 'isSample': True},
        {'name': '市民活動・自治会集会施設補助金', 'proj': '庁舎管理・DX推進事業', 'amount': 22000, 'page': 23, 'isSample': True},
    ]

    # gikai サンプル（上位事業の一部）
    proj_id = {p['name']: p['id'] for p in projects}
    gikai = {
        '_meta': {'code': '992011', 'isSample': True},
        proj_id['中央小学校長寿命化改修事業']: {
            'q': '中央小学校長寿命化改修',
            'n': 14,
            'hits': [
                {'when': '令和8年3月定例会 3月5日', 'who': '教育部長', 'cid': None, 'sid': None, 'mid': None},
                {'when': '令和7年12月定例会 12月4日', 'who': 'サンプル議員A', 'cid': None, 'sid': None, 'mid': None},
            ],
        },
        proj_id['脱炭素・再生可能エネルギー推進事業']: {
            'q': '脱炭素・再生可能エネルギー推進',
            'n': 9,
            'hits': [
                {'when': '令和8年3月定例会 3月4日', 'who': '環境課長', 'cid': None, 'sid': None, 'mid': None},
            ],
        },
        proj_id['子ども・子育て支援事業']: {
            'q': '子ども・子育て支援',
            'n': 22,
            'hits': [
                {'when': '令和8年3月定例会 3月3日', 'who': '福祉部長', 'cid': None, 'sid': None, 'mid': None},
            ],
        },
    }

    for name, rows in [
        ('rev_kan', [{**r, 'isSample': True} for r in rev_kan]),
        ('rev_kou', [{**r, 'isSample': True} for r in rev_kou]),
        ('rev_kikin', [{**r, 'isSample': True} for r in rev_kikin]),
        ('exp_kan', [{**r, 'isSample': True} for r in exp_kan]),
        ('exp_kou', [{**r, 'isSample': True} for r in exp_kou]),
        ('projects', projects),
        ('population', population),
    ]:
        write_json(DATA / f'{name}.json', rows)
        write_csv(DATA / f'{name}.csv', rows)

    write_json(DATA / 'hojo.json', hojo)
    write_json(DATA / 'gikai.json', gikai)


def build_compare_and_choki():
    years = ['R2', 'R3', 'R4', 'R5', 'R6']
    self_code = '992011'
    names = {
        '992011': 'サンプル市',
        '992029': 'あおば市',
        '992037': 'みどり市',
        '993017': 'さくら町',
        '993025': 'わかば町',
        '982011': 'ひかり市',
        '972011': 'みなと市',
        '962011': 'やまびこ市',
    }
    kinrin = ['992029', '992037', '993017', '993025']
    ruiji = ['982011', '972011', '962011']

    # サンプル市の R2〜R6（財調残高の増減 = tsumitate + josho - torikuzushi が厳密一致）
    # R2末: 3,200,000
    # R3: +100,000 + 400,000 - 0 = +500,000 -> 3,700,000
    # R4: +50,000 + 450,000 - 200,000 = +300,000 -> 4,000,000
    # R5: +80,000 + 420,000 - 300,000 = +200,000 -> 4,200,000
    # R6: +100,000 + 400,000 - 100,000 = +400,000 -> 4,600,000
    self_series = {
        'R2': {'pop': 51200, 'zaiseiryoku': 0.64, 'keijo': 89.2, 'jisshitsu_kosai': 7.5, 'shorai_futan': 18.0, 'zaicho_ratio': 22.9, 'saishutsu_pc': 560000, 'chihozei_pc': 148000, 'furusato_pc': 8200, 'chihosai_pc': 430000, 'minsei_pc': 168000, 'kyoiku_pc': 64000, 'kensetsu_pc': 72000, 'shokuin_pk': 7.40, 'ssk': 14000000, 'kikin_total': 7200000, 'kikin_zaicho': 3200000, 'kikin_gensai': 1200000, 'kikin_tokutei': 2800000, 'chihosai': 22016000, 'tannendo': 120000, 'tsumitate': 150000, 'kuriage': 0, 'torikuzushi': 0, 'jisshitsu_tannendo': 270000},
        'R3': {'pop': 50900, 'zaiseiryoku': 0.65, 'keijo': 87.8, 'jisshitsu_kosai': 7.3, 'shorai_futan': 12.5, 'zaicho_ratio': 25.9, 'saishutsu_pc': 520000, 'chihozei_pc': 150000, 'furusato_pc': 9100, 'chihosai_pc': 422000, 'minsei_pc': 175000, 'kyoiku_pc': 61000, 'kensetsu_pc': 65000, 'shokuin_pk': 7.45, 'ssk': 14300000, 'kikin_total': 7850000, 'kikin_zaicho': 3700000, 'kikin_gensai': 1250000, 'kikin_tokutei': 2900000, 'chihosai': 21480000, 'tannendo': 90000, 'tsumitate': 100000, 'kuriage': 50000, 'torikuzushi': 0, 'jisshitsu_tannendo': 240000},
        'R4': {'pop': 50600, 'zaiseiryoku': 0.65, 'keijo': 90.4, 'jisshitsu_kosai': 7.1, 'shorai_futan': 6.0, 'zaicho_ratio': 27.6, 'saishutsu_pc': 510000, 'chihozei_pc': 152000, 'furusato_pc': 9800, 'chihosai_pc': 410000, 'minsei_pc': 179000, 'kyoiku_pc': 62000, 'kensetsu_pc': 58000, 'shokuin_pk': 7.50, 'ssk': 14500000, 'kikin_total': 8300000, 'kikin_zaicho': 4000000, 'kikin_gensai': 1200000, 'kikin_tokutei': 3100000, 'chihosai': 20746000, 'tannendo': 40000, 'tsumitate': 50000, 'kuriage': 0, 'torikuzushi': 200000, 'jisshitsu_tannendo': -110000},
        'R5': {'pop': 50300, 'zaiseiryoku': 0.66, 'keijo': 92.1, 'jisshitsu_kosai': 6.9, 'shorai_futan': 0.0, 'zaicho_ratio': 28.4, 'saishutsu_pc': 525000, 'chihozei_pc': 155000, 'furusato_pc': 10500, 'chihosai_pc': 398000, 'minsei_pc': 184000, 'kyoiku_pc': 66000, 'kensetsu_pc': 62000, 'shokuin_pk': 7.55, 'ssk': 14800000, 'kikin_total': 8550000, 'kikin_zaicho': 4200000, 'kikin_gensai': 1150000, 'kikin_tokutei': 3200000, 'chihosai': 20019000, 'tannendo': -30000, 'tsumitate': 80000, 'kuriage': 0, 'torikuzushi': 300000, 'jisshitsu_tannendo': -250000},
        'R6': {'pop': 50000, 'zaiseiryoku': 0.66, 'keijo': 91.5, 'jisshitsu_kosai': 6.8, 'shorai_futan': 0.0, 'zaicho_ratio': 30.7, 'saishutsu_pc': 532000, 'chihozei_pc': 154000, 'furusato_pc': 11000, 'chihosai_pc': 386000, 'minsei_pc': 188000, 'kyoiku_pc': 70000, 'kensetsu_pc': 64000, 'shokuin_pk': 7.60, 'ssk': 15000000, 'kikin_total': 9000000, 'kikin_zaicho': 4600000, 'kikin_gensai': 1100000, 'kikin_tokutei': 3300000, 'chihosai': 19300000, 'tannendo': 60000, 'tsumitate': 100000, 'kuriage': 0, 'torikuzushi': 100000, 'jisshitsu_tannendo': 60000},
    }

    def make_other(pop0, z, kei, kosai, futan, zrat, spc, tpc):
        s = {}
        for i, y in enumerate(years):
            pop = round(pop0 * (1 - 0.005 * i))
            ssk = round(pop * 290)
            kz = round(ssk * (zrat + i * 0.4) / 100)
            kg = round(ssk * 0.08)
            kt = round(ssk * 0.18)
            s[y] = {
                'pop': pop, 'zaiseiryoku': round(z + (i - 2) * 0.005, 2), 'keijo': round(kei + i * 0.5, 1),
                'jisshitsu_kosai': round(kosai - i * 0.1, 1), 'shorai_futan': max(0.0, round(futan - i * 2.0, 1)),
                'zaicho_ratio': round(kz / ssk * 100, 1), 'saishutsu_pc': spc + i * 6000, 'chihozei_pc': tpc + i * 1500,
                'furusato_pc': 6000 + i * 800, 'chihosai_pc': 410000 - i * 8000, 'minsei_pc': 170000 + i * 4000,
                'kyoiku_pc': 60000 + i * 2000, 'kensetsu_pc': 65000 - i * 1000, 'shokuin_pk': round(7.8 + i * 0.05, 2),
                'ssk': ssk, 'kikin_total': kz + kg + kt, 'kikin_zaicho': kz, 'kikin_gensai': kg, 'kikin_tokutei': kt,
                'chihosai': round(pop * (410 - i * 8)), 'tannendo': 20000, 'tsumitate': 50000, 'kuriage': 0,
                'torikuzushi': 30000, 'jisshitsu_tannendo': 40000,
            }
        return s

    series = {
        '992011': self_series,
        '992029': make_other(82000, 0.72, 90.0, 6.4, 15.0, 18.0, 510000, 162000),
        '992037': make_other(42000, 0.58, 91.5, 8.2, 22.0, 24.0, 560000, 142000),
        '993017': make_other(18000, 0.52, 85.0, 7.0, 10.0, 32.0, 620000, 138000),
        '993025': make_other(12000, 0.44, 86.5, 9.1, 8.0, 28.0, 690000, 128000),
        '982011': make_other(54000, 0.63, 90.8, 7.6, 14.0, 22.0, 540000, 149000),
        '972011': make_other(47000, 0.67, 88.5, 6.8, 10.0, 26.0, 530000, 156000),
        '962011': make_other(52000, 0.61, 92.2, 8.0, 20.0, 20.0, 555000, 146000),
    }

    median = {
        y: {
            'zaiseiryoku': 0.56, 'keijo': 91.8, 'jisshitsu_kosai': 8.2, 'shorai_futan': 16.5,
            'zaicho_ratio': 21.5, 'saishutsu_pc': 575000, 'chihozei_pc': 141000, 'furusato_pc': 12000,
            'chihosai_pc': 445000, 'minsei_pc': 185000, 'kyoiku_pc': 64000, 'kensetsu_pc': 68000, 'shokuin_pk': 8.40,
        }
        for y in years
    }

    rank = {
        y: {
            'zaiseiryoku': {'rank': 18, 'n': 110, 'ties': 2},
            'keijo': {'rank': 48, 'n': 110, 'ties': 1},
            'jisshitsu_kosai': {'rank': 31, 'n': 110, 'ties': 2},
            'shorai_futan': {'rank': 1 if self_series[y]['shorai_futan'] == 0 else 28, 'n': 110, 'ties': 35 if self_series[y]['shorai_futan'] == 0 else 1},
            'zaicho_ratio': {'rank': 22, 'n': 110, 'ties': 1},
        }
        for y in years
    }

    profile = {
        '992011': {'area': 125.4, 'ind1': 7.5, 'ind2': 28.5, 'ind3': 64.0, 'aging': 30.2},
        '992029': {'area': 210.2, 'ind1': 5.2, 'ind2': 30.1, 'ind3': 64.7, 'aging': 28.8},
        '992037': {'area': 142.8, 'ind1': 9.8, 'ind2': 27.4, 'ind3': 62.8, 'aging': 32.1},
        '993017': {'area': 68.5, 'ind1': 11.0, 'ind2': 26.0, 'ind3': 63.0, 'aging': 31.5},
        '993025': {'area': 54.0, 'ind1': 14.5, 'ind2': 25.5, 'ind3': 60.0, 'aging': 34.8},
        '982011': {'area': 138.0, 'ind1': 8.2, 'ind2': 29.0, 'ind3': 62.8, 'aging': 29.9},
        '972011': {'area': 118.6, 'ind1': 6.9, 'ind2': 29.8, 'ind3': 63.3, 'aging': 29.1},
        '962011': {'area': 152.3, 'ind1': 8.8, 'ind2': 28.0, 'ind3': 63.2, 'aging': 31.0},
    }

    raw_keys = {'ssk', 'kikin_total', 'kikin_zaicho', 'kikin_gensai', 'kikin_tokutei', 'chihosai', 'tannendo', 'tsumitate', 'kuriage', 'torikuzushi', 'jisshitsu_tannendo'}
    ken = {
        c: {'name': names[c], **{k: v for k, v in series[c]['R6'].items() if k not in raw_keys}}
        for c in ['992011', '992029', '992037']
    }
    # 県内市サンプルを3市追加して6市にする
    for code, nm, pop, z, kei in [
        ('992045', 'さくらぎ市', 120000, 0.78, 88.9),
        ('992053', 'かわべ市', 35000, 0.54, 93.2),
        ('992061', 'たかね市', 28000, 0.49, 92.6),
    ]:
        s = make_other(pop, z, kei, 7.5, 18.0, 21.0, 540000, 145000)['R6']
        ken[code] = {'name': nm, **{k: v for k, v in s.items() if k not in raw_keys}}

    cmp_out = {
        'isSample': True,
        'years': years,
        'names': names,
        'self': self_code,
        'kinrin': kinrin,
        'ruiji': ruiji,
        'group': '都市Ⅰ－２',
        'group_total': 118,
        'group_selected': 110,
        'series': series,
        'median': median,
        'rank': rank,
        'profile': profile,
        'ken': ken,
    }
    write_json(DATA / 'compare.json', cmp_out)

    keys = list(self_series['R6'])
    lines = [','.join(['団体コード', '団体名', '年度'] + keys)]
    for c, nm in names.items():
        for y in years:
            lines.append(','.join([c, nm, y] + [str(series[c][y][k]) for k in keys]))
    (DATA / 'compare.csv').write_text('\ufeff' + '\r\n'.join(lines) + '\r\n', encoding='utf-8')

    # 長期推移（H25〜R6）
    choki = {
        '_meta': {'code': self_code, 'isSample': True},
        'H25': {'keijo': 84.5, 'jinkenhi': 21.2, 'kosaihi': 15.8, 'zaiseiryoku': 0.62, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 9.2, 'shorai_futan': 42.0, 'ssk': 13100000, 'saishutsu': 24500000, 'kikin_zaicho': 1800000, 'kikin_total': 4800000, 'chihosai': 24800000},
        'H26': {'keijo': 85.1, 'jinkenhi': 21.5, 'kosaihi': 15.6, 'zaiseiryoku': 0.62, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 8.9, 'shorai_futan': 38.5, 'ssk': 13250000, 'saishutsu': 24800000, 'kikin_zaicho': 2000000, 'kikin_total': 5100000, 'chihosai': 24500000},
        'H27': {'keijo': 86.0, 'jinkenhi': 21.8, 'kosaihi': 15.4, 'zaiseiryoku': 0.63, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 8.6, 'shorai_futan': 35.0, 'ssk': 13400000, 'saishutsu': 25200000, 'kikin_zaicho': 2250000, 'kikin_total': 5500000, 'chihosai': 24100000},
        'H28': {'keijo': 86.8, 'jinkenhi': 22.0, 'kosaihi': 15.1, 'zaiseiryoku': 0.63, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 8.4, 'shorai_futan': 31.2, 'ssk': 13500000, 'saishutsu': 25600000, 'kikin_zaicho': 2500000, 'kikin_total': 5900000, 'chihosai': 23700000},
        'H29': {'keijo': 87.5, 'jinkenhi': 22.1, 'kosaihi': 14.9, 'zaiseiryoku': 0.63, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 8.1, 'shorai_futan': 28.0, 'ssk': 13650000, 'saishutsu': 25900000, 'kikin_zaicho': 2700000, 'kikin_total': 6200000, 'chihosai': 23200000},
        'H30': {'keijo': 88.2, 'jinkenhi': 22.4, 'kosaihi': 14.7, 'zaiseiryoku': 0.64, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 7.9, 'shorai_futan': 25.0, 'ssk': 13800000, 'saishutsu': 26300000, 'kikin_zaicho': 2850000, 'kikin_total': 6500000, 'chihosai': 22800000},
        'R1':  {'keijo': 88.8, 'jinkenhi': 22.6, 'kosaihi': 14.5, 'zaiseiryoku': 0.64, 'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': 7.7, 'shorai_futan': 21.5, 'ssk': 13900000, 'saishutsu': 26800000, 'kikin_zaicho': 3000000, 'kikin_total': 6900000, 'chihosai': 22400000},
    }
    for y, jink, kos in [('R2', 23.4, 14.3), ('R3', 23.6, 14.2), ('R4', 24.0, 14.1), ('R5', 24.4, 14.0), ('R6', 24.6, 13.9)]:
        v = self_series[y]
        choki[y] = {
            'keijo': v['keijo'], 'jinkenhi': jink, 'kosaihi': kos, 'zaiseiryoku': v['zaiseiryoku'],
            'akaji': 0, 'renketsu': 0, 'jisshitsu_kosai': v['jisshitsu_kosai'], 'shorai_futan': v['shorai_futan'],
            'ssk': v['ssk'], 'saishutsu': round(v['saishutsu_pc'] * v['pop'] / 1000),
            'kikin_zaicho': v['kikin_zaicho'], 'kikin_total': v['kikin_total'], 'chihosai': v['chihosai'],
        }
    write_json(DATA / 'choki.json', choki)

    # 検算用の参照ファイル（架空サンプル市の決算カード・決算剰余金積立）
    card = {
        '_meta': {'code': self_code, 'isSample': True},
        **{
            y: {
                '財政力指数': v['zaiseiryoku'], '経常収支比率': v['keijo'], '実質公債費比率': v['jisshitsu_kosai'],
                '標準財政規模': v['ssk'], '財調': v['kikin_zaicho'], '減債': v['kikin_gensai'],
                '特定目的': v['kikin_tokutei'], '地方債現在高': v['chihosai'],
                '単年度収支': v['tannendo'], '実質単年度収支': v['jisshitsu_tannendo'],
            }
            for y, v in self_series.items()
        },
    }
    write_json(REF / 'kessan_card.json', card)

    josho = {
        '_code': self_code,
        '_isSample': True,
        '_about': '架空「サンプル市」の決算剰余金のうち財政調整基金に積み立てた額（千円）。実運用では議会会議録や決算資料の値に差し替えてください。',
        'R2': {'amount': 350000, 'kessan': 'R1', 'src': 'サンプル市 決算資料'},
        'R3': {'amount': 400000, 'kessan': 'R2', 'src': 'サンプル市 決算資料'},
        'R4': {'amount': 450000, 'kessan': 'R3', 'src': 'サンプル市 決算資料'},
        'R5': {'amount': 420000, 'kessan': 'R4', 'src': 'サンプル市 決算資料'},
        'R6': {'amount': 400000, 'kessan': 'R5', 'src': 'サンプル市 決算資料'},
    }
    write_json(REF / 'josho_tsumitate.json', josho)


def make_placeholder_og(path):
    """外部ライブラリなしで 1280x670 のシンプルなグラデーション OGP プレースホルダー PNG を生成する。"""
    w, h = 1280, 670
    rows = []
    for y in range(h):
        t = y / (h - 1)
        r = int(47 * (1 - t) + 142 * t)
        g = int(111 * (1 - t) + 202 * t)
        b = int(143 * (1 - t) + 230 * t)
        row = b'\x00' + bytes([r, g, b]) * w
        rows.append(row)
    raw = zlib.compress(b''.join(rows), level=6)

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
        + chunk(b'IDAT', raw)
        + chunk(b'IEND', b'')
    )
    path.write_bytes(png)


def main():
    force = '--force' in sys.argv[1:]
    cfg_path = ROOT / 'site.config.json'
    if cfg_path.exists() and not force:
        cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
        if not cfg.get('isSample', False):
            raise SystemExit(
                'site.config.json の isSample が false です。実データを誤って上書きしないため中止しました。'
                '（本当にサンプルで上書きする場合のみ --force を付けて実行してください）'
            )
    build_budget_data()
    build_compare_and_choki()
    make_placeholder_og(ROOT / 'og.png')
    print('架空「サンプル市」のサンプルデータとプレースホルダー og.png を生成しました。')


if __name__ == '__main__':
    main()
