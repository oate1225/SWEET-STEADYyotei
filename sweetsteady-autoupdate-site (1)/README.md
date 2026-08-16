# SWEET STEADY SCHEDULE（自動更新サイト）

SWEET STEADY 公式サイトのSCHEDULEページを毎日自動でチェックし、
カレンダーサイトを自動更新する仕組み一式です。

## 構成

- `index.html` … カレンダー本体。`data.json` を読み込んで表示するだけ
- `data.json` … 予定データ（スクレイパーが自動で書き換える）
- `scripts/scrape.py` … 公式サイトを取得して `data.json` を作り直すスクリプト
- `.github/workflows/update-schedule.yml` … 毎日自動でスクレイパーを実行するGitHub Actions設定
- `manifest.json` / `service-worker.js` / `icon-*.png` … ホーム画面に追加できるPWA対応

## セットアップ手順（初回のみ）

1. **GitHubリポジトリを作る**
   - GitHubで新しいリポジトリを作成（Public推奨。Privateでも動きますがGitHub Pagesが有料プラン限定になる場合があります）
   - このフォルダの中身を丸ごとリポジトリにpush

2. **GitHub Pagesを有効化**
   - リポジトリの `Settings` → `Pages`
   - `Source` を `Deploy from a branch` にして `main` ブランチ / `/(root)` を選択
   - 数分後、`https://ユーザー名.github.io/リポジトリ名/` でサイトが公開されます

3. **GitHub Actionsの権限を確認**
   - `Settings` → `Actions` → `General` → `Workflow permissions`
   - `Read and write permissions` を選択して保存
   - （これがないと、スクレイパーが `data.json` の変更を自動コミットできません）

4. **動作確認**
   - `Actions` タブ → `Update SWEET STEADY schedule` → `Run workflow` で手動実行してみる
   - 成功すると `data.json` が自動でコミットされ、数分後サイトに反映されます
   - 以降は毎日 日本時間0:00（UTC 15:00）に自動実行されます

5. **ホーム画面に追加（任意）**
   - スマホで公開されたURLを開く
   - Safari／Chromeの共有メニューから「ホーム画面に追加」

## 通知機能について（当日9時）

サイト上部の「🔔 当日9時に通知を受け取る」ボタンから通知を有効にできます。

- 予定がある日は、朝9時以降にそのタブを開いていればブラウザ通知でお知らせします
- 今回は**シンプル版**なので、**サイトのタブを開いている間だけ**動作します
  （スマホでホーム画面に追加してPWAとして開いている場合も同様に、開いている間のみ）
- サイトを閉じていても通知したい場合は、OneSignalなどの無料プッシュ通知サービスと
  連携する「本格版」に拡張できます。ご希望があれば追加実装します

## 注意点

- 公式サイトのHTML構造が変わると `scripts/scrape.py` の正規表現が
  一致しなくなり、取得0件になることがあります。その場合は
  `Actions` の実行ログを見て、パターンを調整してください
  （取得0件のときは既存の `data.json` を壊さないよう安全側で失敗するようにしてあります）。
- X（Twitter）の自動監視は含まれていません。公式X APIの利用登録が必要なため、
  今回は公式サイトのSCHEDULEページ・特設ページのみを対象にしています。
- cron の実行時刻はGitHub側の混雑状況により数分〜十数分前後することがあります。
