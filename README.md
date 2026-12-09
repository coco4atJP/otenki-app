# Otenki - 気象庁 天気予報アプリ

データサイエンスプログラミング演習 II 個人課題2の提出物です。
気象庁が公開している JSON (bosai) を利用して、地域ごとの天気予報を表示する
Flet デスクトップ / モバイルアプリケーションです。

## 機能

- 気象庁 API (`area.json`) から地域リスト (58 地方予報区) を取得し、
  ブロックごとの折りたたみリスト (`ExpansionTile` + `ListTile`) として表示
- 選択した地域の短時間予報・週間予報を JSON で取得し表示
  - ヒーローカード: 今日の天気・最高/最低気温・風・波・観測地点
  - 降水確率: 6 時間ごとのバーチャート (今日〜明日)
  - 週間予報: 翌日から 6 日間のカード (天気アイコン・降水確率・気温)
  - 詳細タイル: 観測地点 / 発表官署 / 信頼度
- 天気に応じてアクセントカラーが切り替わる動的テーマ
- ライト / ダークテーマ切替、レスポンシブレイアウト (880px 未満は単一カラム)
- 検索、キャッシュ、再読み込み、エラーリトライ

## 技術要件との対応

| 課題要件 | 実装 |
| --- | --- |
| `http://www.jma.go.jp/bosai/common/const/area.json` から地域リスト (コード) を JSON で取得 | `jma.fetch_area_tree()` (`requests` 使用) |
| 地域リストをビューに表示 | 左レールの `ExpansionTile` / `ListTile` ツリー |
| `https://www.jma.go.jp/bosai/forecast/data/forecast/{地域コード}.json` から天気情報を JSON で取得 | `jma.fetch_forecast()` |
| 選択した地域の天気予報を表示 | メインパネル (ヒーロー / 降水確率 / 週間 / 詳細) |
| `requests` or `httpx` を使う | `requests` を使用 |
| Flet の `ResponsiveRow` / `ExpansionTile` / `ListTile` を使う | 週間カード・詳細タイルが `ResponsiveRow`、地域ツリーが `ExpansionTile` + `ListTile` |

## セットアップ & 実行

```bash
# 依存インストール (uv 推奨)
uv pip install -r requirements.txt
# または
pip install -r requirements.txt

# 実行 (初回は flet-desktop ランタイムが自動インストールされます)
flet run .
```

`python main.py` でも起動できます (Flet 1.x では `ft.run(main)` がエントリポイント)。

## ディレクトリ構成

```
main.py         # アプリシェル・状態管理・イベント処理
jma.py          # 気象庁 JSON クライアント & パーサ (防御的パース)
theme.py        # デザイントークン / 天気別アクセント / アイコン分類
components.py   # 再利用 UI 部品 (ヒーロー, 降水バー, 週間カード, タイル...)
```

## 使用 API (仕様保証なし・予告なく変更される可能性あり)

- 地域リスト: `https://www.jma.go.jp/bosai/common/const/area.json`
- 予報: `https://www.jma.go.jp/bosai/forecast/data/forecast/<地方予報区コード>.json`

出典: 気象庁ウェブサイト (https://www.jma.go.jp/)
