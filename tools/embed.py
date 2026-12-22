"""site.config.json の読み込みと、index.html への JSON 埋め込み共通処理。"""
import json
import pathlib
import re
import sys

# W4: Windows（Git Bash / パイプ実行）の cp932 による UnicodeEncodeError を防ぐ
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        try:
            _stream.reconfigure(encoding='utf-8')
        except Exception:
            pass

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_config():
    """リポジトリルートの site.config.json を読み込む。JSON 構文エラー時は行番号付きで日本語案内する。"""
    p = ROOT / 'site.config.json'
    if not p.exists():
        raise SystemExit(f'設定ファイルが見つかりません: {p}')
    try:
        cfg = json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise SystemExit(
            f'site.config.json の JSON 構文エラー（{e.lineno}行目 {e.colno}列目付近）: {e.msg}\n'
            'カンマの抜け・余分な末尾カンマ・引用符の閉じ忘れを確認してください。'
        )
    if not isinstance(cfg, dict):
        raise SystemExit('site.config.json は JSON オブジェクト（{...}）で記述してください。')
    missing = [k for k in ('site', 'municipality', 'theme') if not isinstance(cfg.get(k), dict)]
    if missing:
        raise SystemExit(f'site.config.json に必須ブロックが不足しています: {", ".join(missing)}')
    return cfg


def valid_muni_code(code):
    """JIS X 0402 の 6 桁団体コード（末尾チェックディジット）を検証する。"""
    s = str(code or '')
    if not re.fullmatch(r'\d{6}', s):
        return False
    tot = sum(int(s[i]) * w for i, w in enumerate((6, 5, 4, 3, 2)))
    return int(s[5]) == (11 - tot % 11) % 10


def safe_json(obj):
    """<script> 内に安全に埋め込める JSON 文字列を返す（</script>・<!-- 対策）。"""
    return json.dumps(obj, ensure_ascii=False).replace('</', '<\\/').replace('<!--', '<\\!--')


def embed(tag_id, var, obj):
    """index.html 内の <script id="{tag_id}"> に window.{var} = ... を埋め込む。"""
    p = ROOT / 'index.html'
    html = p.read_text(encoding='utf-8')
    block = f'<script id="{tag_id}">window.{var} = {safe_json(obj)};</script>'
    if f'<script id="{tag_id}">' in html:
        html = re.sub(rf'<script id="{tag_id}">.*?</script>', lambda m: block, html, flags=re.S)
    else:
        html = html.replace('<script id="cmp-data">', block + '\n<script id="cmp-data">', 1)
    p.write_text(html, encoding='utf-8')
