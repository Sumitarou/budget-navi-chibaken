# まるっと予算ナビ 汎用ベーステンプレート

山田ゆうじ氏が公開している [まるっと予算ナビ@小諸（thunder-19900512/komoro-budget）](https://github.com/thunder-19900512/komoro-budget) を、**どの自治体でも fork して立ち上げられるように汎用化したベーステンプレート**です（都道府県・政令指定都市・一般市・特別区・町村のすべてに対応）。

自治体の一般会計当初予算が「どこから入り、何に使われるか」をサンキー図・事業一覧・補助金一覧・住民税シミュレーター・近隣／類似自治体との決算比較・基金と財政指標で可視化できます。**単一 HTML の静的サイト**のため、データベースやサーバーは不要で、GitHub Pages などでそのまま無料公開できます。

このリポジトリ自体は稼働サービスではなく、架空の「サンプル市」（予算 300 億円・人口 5 万人）のサンプルデータが入っています。実際の自治体版を作る場合は、このテンプレートを fork して自地域向けに設定してください。

## 公開例

このテンプレートから作ったサイトです（いずれも非公式）。

| 地域 | 区分 | サイト | リポジトリ |
|---|---|---|---|
| 福岡県 | 都道府県 | [サイトを見る](https://bakumon-mirai.github.io/budget-navi-fukuoka-pref/) | [budget-navi-fukuoka-pref](https://github.com/bakumon-mirai/budget-navi-fukuoka-pref) |
| 福岡市 | 政令指定都市 | [サイトを見る](https://bakumon-mirai.github.io/budget-navi-fukuoka-city/) | [budget-navi-fukuoka-city](https://github.com/bakumon-mirai/budget-navi-fukuoka-city) |

設定（`site.config.json`）やデータ（`data/`）の書き方で迷ったときの見本としても使えます。

---

## はじめての方へ

Git やプログラミングに慣れていなくても始められるように、2 つの進め方を用意しています。

### A. AI エージェントに任せる（おすすめ）

Claude Code・Codex CLI・Gemini CLI・Antigravity などの AI コーディングエージェントを使える場合は、次の 3 つで始められます。

**1. 新しいフォルダを作る**

デスクトップなど分かりやすい場所で右クリックし、新しいフォルダを作って `yosan-navi` という名前を付けます（Windows は「新規作成」→「フォルダー」、Mac は「新規フォルダ」）。AI が作るファイルの置き場所になるので、**中には何も入れなくて大丈夫**です。

**2. AI エージェントで、そのフォルダを開く**

- **アプリ画面で使う場合**：「フォルダーを開く」「フォルダを選択」などのメニューから、いま作った `yosan-navi` を選びます。
- **文字を打つ画面（ターミナル）で使う場合**：`cd ` と打ったあと（最後に半角スペース）、`yosan-navi` フォルダを画面にドラッグして Enter を押します。続けて `claude`・`codex`・`gemini` など、使うエージェントの名前を打って Enter を押します。

**3. 次の文を貼り付けて送る**

`○○市` は自分の地域に書き換えてください。

```text
○○市のまるっと予算ナビを作りたいです。
次の指示書を要約せずに全文読んで、その手順に従って進めてください。
https://raw.githubusercontent.com/bakumon-mirai/local-budget-navi/main/docs/ai-setup-guide.md
```

> [!TIP]
> フォルダの作り方や開き方が分からなければ、1 と 2 を飛ばして 3 の文をそのまま送っても構いません。今の場所で進めてよいかを AI が確かめ、必要なら新しいフォルダを用意します。

最初の準備の依頼はこの 1 回だけです（途中で数回、確認の質問があります）。エージェントは次の順に確認を取りながら進めます。

1. **その自治体の予算書・決算資料・人口データの公開状況を調べ、どこまで作れるかを判定する**（読み取りのみ。まだ fork は作らない）
2. **同じ自治体の予算可視化サイトがすでに無いかを確かめ、あなたの着手の承認をもらう**（運営者名・立場の開示・非公式の明記・出典の記載を確認）
3. 着手が決まったら、ツールの確認 → GitHub ログイン → fork → 手元へのコピー → ローカルでのサンプル表示確認（自地域の設定とデータ作成は 2 回目以降に進めます）

2 回目以降は、最初に作ったフォルダの中にできる `budget-navi-<地域>` フォルダを、同じ方法でエージェントから開いてください。`AGENTS.md`（`CLAUDE.md`・`GEMINI.md`）の作業ルールが自動で読み込まれます。

指示書（[docs/ai-setup-guide.md](docs/ai-setup-guide.md)）は人間が読んで手作業で進めることもできます。

### B. 自分で進める

必要なものは次のとおりです（Node.js や Docker は不要です。Windows の場合は **Git Bash** または **WSL2** 上で以下のコマンドを実行してください）。

| 必要なもの | 入手先・確認方法 |
|---|---|
| GitHub アカウント | https://github.com/signup |
| Git | `git --version` |
| Python 3（3.10 以上推奨） | `python3 --version`（Ubuntu / WSL2 は `sudo apt install python3-venv` も必要。Windows で `python3` が無い場合は `python` に読み替え） |
| GitHub CLI（`gh`） | https://cli.github.com/ （入れたら `gh auth login`） |
| poppler（`pdfinfo` / `pdftotext`） | 予算書 PDF の読み取り用。Mac は `brew install poppler`、Linux / WSL2 は `sudo apt install poppler-utils` |
| Python パッケージ（データ作成時） | `python3 -m venv .venv && source .venv/bin/activate && pip install openpyxl pdfplumber`（Windows Git Bash は `source .venv/Scripts/activate`） |

#### 0. 事前に公開資料と重複を確認する

fork する前に、[.claude/skills/budget-survey/SKILL.md](.claude/skills/budget-survey/SKILL.md) の手順を参考に、対象自治体の予算書 PDF・決算資料・人口データの公開状況と、同じ自治体の予算可視化サイトがすでに公開されていないかを確認してください。

#### 1. リポジトリを fork して手元に置く

> [!IMPORTANT]
> **`git clone` だけでなく、GitHub 上で fork してから clone してください。**
> 元のプロジェクトとのつながりが保たれ、改善の取り込みがしやすくなります。
> ※ GitHub では 1 アカウントにつき同じ系統（`thunder-19900512/komoro-budget` の fork ネットワーク）の fork は 1 つしか作れません。すでに本家や別地域の fork がある場合は、別の GitHub Organization（無料作成可）に `--org <Org名>` を付けて fork するか、`git clone` → `git remote rename origin template` → `gh repo create --public --source=. --remote=origin --push` で新規リポジトリとして作成してください（`LICENSE`・`NOTICE` はそのまま残します）。

```bash
# 既存の同一系統 fork がないか事前確認（何も出なければそのまま fork 可）
for r in $(gh repo list <あなたのアカウント> --fork --limit 200 --json name --jq '.[].name'); do
  echo "$r <- $(gh api repos/<あなたのアカウント>/$r --jq '.source.full_name')"
done | grep 'thunder-19900512/komoro-budget$'

# fork する
gh repo fork bakumon-mirai/local-budget-navi --fork-name budget-navi-<地域> --default-branch-only --clone=false

# 手元に clone する
git clone https://github.com/<あなたのアカウント>/budget-navi-<地域>.git
cd budget-navi-<地域>

# fork 直後の設定（PR や Issue が配布元に向くのを防ぐ）
gh repo set-default <あなたのアカウント>/budget-navi-<地域>
gh repo edit <あなたのアカウント>/budget-navi-<地域> --enable-issues
git remote add template https://github.com/bakumon-mirai/local-budget-navi.git
```

#### 2. サンプルデータでローカル表示を確認する

```bash
# ローカルで確認（ブラウザで http://localhost:8000 を開く）
python3 -m http.server 8000
```

`index.html` はデータを埋め込んであるため、ダブルクリックで直接ブラウザに開くこともできます。

#### 3. 自地域向けにカスタマイズする

詳しい手順は [docs/fork-guide.md](docs/fork-guide.md) を参照してください。基本の流れは次のとおりです。

1. `site.config.json` に自治体名・年度・総額・配色・税率・比較対象コード・出典・運営者情報を書く
2. 予算書 PDF から `data/*.json` を作成し、使わない機能のサンプルファイル（JSON と CSV）を削除する
3. `python3 tools/build_compare.py`（近隣・類似比較）と `python3 tools/build_choki.py`（長期推移）で、総務省データから比較データを自動生成する
4. `og.png` を自地域向けに差し替える（`tools/og_maker.html` で作れます）
5. `python3 tools/build_site.py` で `index.html` と `data/*.csv` に反映する
6. `python3 tools/check.py` で検算し、続けて `python3 tools/check.py --release` で全項目が `OK` になることを確認する
7. GitHub Pages を有効にして公開する

---

## ファイル構成

| パス | 内容 |
|---|---|
| `site.config.json` | **地域設定の集約ファイル**（自治体名・年度・配色・機能 ON/OFF・税率・比較コード・出典・運営者情報） |
| `index.html` | ページ本体（`tools/build_site.py` が設定とデータを埋め込む単一 HTML・外部 JS ライブラリ依存なし） |
| `data/*.json`, `data/*.csv` | ページで使うデータ（金額単位：千円。CSV は Excel でそのまま開けます） |
| `tools/build_site.py` | `site.config.json` と `data/*.json` を `index.html` / `data/*.csv` へ一括同期 |
| `tools/check.py` | 予算総額・款項・事業一覧・繰入金・決算比較の自動検算（不一致があれば終了コード 1） |
| `tools/test_check.py` | 検算スクリプトの回帰テスト（サンプルデータのときだけ実行。GitHub Actions でも動く） |
| `tools/og_maker.html` | SNS シェア用画像 `og.png` をブラウザで作るページ |
| `tools/build_compare.py` | 総務省「市町村別決算状況調」xlsx から近隣・類似・県内比較データを自動生成 |
| `tools/build_choki.py` | 総務省データから長期推移（平成 25〜令和 6 年度）を自動生成 |
| `tools/generate_sample_data.py` | 架空「サンプル市」のサンプルデータとプレースホルダー `og.png` を生成 |
| `tools/ref/` | 検算用の参照データ（決算カード `kessan_card.json`、決算剰余金積立 `josho_tsumitate.json`） |
| `docs/ai-setup-guide.md` | AI エージェント向けセットアップ指示書 |
| `docs/fork-guide.md` | 別地域向け fork 手順書・データスキーマ・チェックリスト |
| `docs/hikaku.md` | 「似た市と比べる」の比較先の選び方ガイド |
| `.claude/skills/budget-survey/SKILL.md` | 自治体の予算公開資料を調べる調査スキル |

---

## ライセンス・クレジット

- 本テンプレートは [thunder-19900512/komoro-budget](https://github.com/thunder-19900512/komoro-budget)（Copyright (c) 2026 Yuji Yamada・MIT License）を fork して汎用化したものです（名称について特別な利用規則はなく、各地域版は有志がそれぞれの責任・名称で公開する形です。fork 先では「まるっと予算ナビ＠○○市」としても、「○○市 予算ビュー」など独自のサイト名にしても自由に公開できます。なお、本テンプレートおよび各地域版は原著作者や特定政党の公認プロジェクトではありません）。
- 本家の MIT License 対象範囲（`index.html`・`tools/`）および本テンプレートで新規追加したファイル（`site.config.json`・`docs/`・`.claude/`・`.github/`・追加ツール・架空サンプルデータ）の詳細は [NOTICE](NOTICE) と [LICENSE](LICENSE) を参照してください（GitHub のライセンス自動判定を正常に動作させるため、本家 `LICENSE` 末尾の適用範囲の注記は原文のまま [NOTICE](NOTICE) へ移しています）。
- **Git 履歴上のデータに関する注意**：本テンプレートは原著作者への帰属と変更履歴の追跡性を保つため、GitHub の fork 関係を維持しています。そのため fork 元のコミット履歴に含まれる小諸市の公開資料由来データ（旧 `data/`・旧 `og.png`）は MIT License の対象外です。また、自地域版を公開する際は、各自治体および総務省の公開資料の利用条件を確認し、出典を明記してください。

### このテンプレートを fork して公開するときのライセンス上の注意

- **[LICENSE](LICENSE) の原著作者の著作権表示（`Copyright (c) 2026 Yuji Yamada`）および MIT License 本文と、[NOTICE](NOTICE) は削除しないでください。** 自身の改変分の著作権表記を `LICENSE` に追記したり、自地域の変更点を `NOTICE` に追記することは問題ありません。
- 自治体の予算書・総務省の統計データから作成した `data/` については、出典元の利用規約（著作権・二次利用条件・出典記載方法）に従ってください。
