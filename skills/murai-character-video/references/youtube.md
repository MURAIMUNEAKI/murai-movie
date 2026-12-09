# 利用者自身のYouTubeへの投稿

投稿先は埋め込まれていない。各利用者のGoogle Cloud Desktop OAuthクライアントをローカルに配置し、本人がブラウザーでログインする。作者のチャンネルには接続しない。依頼された操作・公開範囲だけを実行する。

依存はスキル直下の `requirements-youtube.txt`、実装は `scripts/youtube_upload.py`。リポジトリのREADMEにOAuth設定とmanifest例がある。

1. ローカル専用ディレクトリに本人の `client_secrets.json` を置く。token・checkpoint・resumable session URLは秘密として扱い、公開成果物に含めない。
2. `channels --local-dir <専用フォルダ>` で本人が認証し、返されたチャンネル名とIDを確認する。
3. `validate --manifest <manifest.json>` で実ファイルと本文を確認。madeForKidsは内容に合わせて明示する。
4. `upload --manifest <manifest.json> --local-dir <同じフォルダ> --expected-channel-id <確認した自分のID>` で送信。既定はprivate。publicは `--privacy public --allow-public` の両方が必要。対象限定は `--keys`。
5. 同一のmanifest・公開範囲・checkpointで再実行すれば完了済みkeyを送らず再開する。入力変更やsession失効は停止し、Studioを確認する。checkpoint削除で重複防止を回避しない。

本編に焼き込んだ字幕は既定で表示する。**YouTubeでオン／オフできる追加字幕は既定off**。重なりとAPI割当の消費を避けるため、manifestにcaptionsがあっても `--with-captions` を付けた場合だけ送る。SRT生成自体は任意素材として残す。追加字幕が必要なら `channels --with-captions --reauthorize` で本人が字幕管理権限を確認し、投稿にも `--with-captions` を指定する。

HTTP 308は再開可能アップロードの進捗として扱い、リダイレクトしない。この実装はrequestsを使用し、httplib2の一時的な不具合を一般環境へ強制しない。TLS検証は常に有効。Windows等の組織CA環境ではtruststoreでOSの信頼ストアを使い、個人証明書を同梱しない。

投稿後は動画の所有チャンネルと公開範囲を照合する。処理完了や表示はStudioでも確認する。APIの割当、公開制限、カスタムサムネイル利用条件は各アカウント・プロジェクトで異なる。
