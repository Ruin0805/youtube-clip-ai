# Clip AI Starter

iPhoneのSafariから操作することを想定した、Clip AIの最初のWebアプリ雛形です。

## 現在できること
- YouTube URLの形式チェック
- YouTube oEmbedを使った公開動画タイトル・投稿者・サムネイル確認
- スマホ画面に対応した簡易UI

## まだできないこと
- YouTube動画そのもののダウンロード
- AIによる見どころ抽出
- Shorts動画のレンダリング
- YouTubeへの自動投稿
- 再生データの分析

YouTube URLだけから動画ファイルを取得する機能は実装していません。許可があっても、取得方法がYouTubeの利用規約やAPI条件に適合するとは限らないためです。動画制作者から元動画ファイルを受け取るか、利用可能な公式データ経路を使う設計にしてください。

## ローカル起動
Python 3.11以降を用意し、以下を実行します。

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

ブラウザで `http://127.0.0.1:8000` を開きます。

## クラウド公開
Render、Railway、Fly.io等のPython対応ホスティングにデプロイできます。
起動コマンド:
```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

公開前に認証、アップロード容量制限、ジョブキュー、利用規約、APIキーの安全な保管を追加してください。

## 次に実装する機能
1. 投稿者から受け取った元動画ファイルのアップロード
2. 音声文字起こし
3. AIによる候補区間抽出（開始・終了時刻と根拠）
4. FFmpegによる縦型動画・字幕生成
5. ユーザー確認後のYouTube Data API投稿
6. YouTube Analytics APIによる成果分析
