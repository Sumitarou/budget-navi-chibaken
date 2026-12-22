"""【参考スクリプト】予算書 PDF から抜き出した表を data/*.json にまとめるひな形。

予算書のフォーマットは自治体ごとに異なるため、このスクリプトは
「どのような JSON スキーマを作ればよいか」の参考として置いてあります。
自自治体の予算書から data/*.json を生成したら、
    python3 tools/build_site.py
    python3 tools/check.py
を実行して index.html への反映と検算を行ってください。

各ファイルの必須スキーマは docs/fork-guide.md の「データスキーマ一覧」を参照してください。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    print('このスクリプトは自自治体の予算書 PDF 形式に合わせてカスタマイズして使う参考ひな形です。')
    print('サンプルデータを再生成する場合は python3 tools/generate_sample_data.py を実行してください。')
    print('データ形式の詳細は docs/fork-guide.md を参照してください。')


if __name__ == '__main__':
    main()
