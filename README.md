# 村井動画　横型解説と縦ショート

WebページやPDFをもとに、正面の村井キャラクターが図表で解説します。動画とサムネイル、字幕、台本、投稿文を作成します。

| 依頼例 | 形式 | 人物の高さ（通常 → 図表） |
|---|---|---|
| 村井動画でこの資料を解説して | 横型 1920×1080 | 760 → 380px |
| 村井動画で縦ショート | 縦型 1080×1920、約40秒 | 680 → 340px |

肩から指先まで一体の4ポーズを使い、図表を見せるときは人物を右下に移動します。口は音量と推定した音素に合わせて12段階で開閉します。冒頭0.2秒にサムネイルを表示し、解説中はBGMを抑えます。

## 導入

Code → Download ZIP で展開し、[スキル一式](skills/murai-character-video) を ~/.codex/skills/ にコピーしてCodexを再読み込みします。既存版は退避してから置き換えてください。

- 共通　Python 3.10以上と[公式VOICEVOX](https://voicevox.hiroshiba.jp/)を使用。玄野武宏（ノーマル、速度1.05）を選択し、概要欄に VOICEVOX:玄野武宏 を記載します。声のモデルと本人の録音は同梱していません。
- 横型　Node.js とRemotion。[制作手順](skills/murai-character-video/references/colorful.md)と[サムネイル](skills/murai-character-video/references/news-thumbnail.md)を参照してください。
- 縦型　Windows、メイリオ太字、Pillow、NumPy、FFmpeg。[約40秒のショート制作手順](skills/murai-character-video/references/short.md)を参照してください。

## 新規案件

リポジトリ直下で、作りたい形式のコマンドを実行します。コピー先は新規または空のフォルダを指定します。

```text
python skills/murai-character-video/scripts/bootstrap.py --target work/lesson-01 --title "横型解説"
python skills/murai-character-video/scripts/bootstrap.py --short --target work/short-01 --title "縦ショート"
```

生成先の config.json と script.json を資料に合わせて編集し、形式ごとの手順で音声・字幕・映像を生成します。従来版のみ --style classic を指定します。[素材の説明](ASSET_NOTICE.md)もご覧ください。

## 投稿

投稿は明示的に依頼されたときだけ行います。既定は非公開、追加字幕は任意です。動画の制作だけならYouTube認証は不要です。

## 5. 本人のYouTube OAuthを設定

**作者の認証や投稿先は使いません。各利用者が以下を自分で設定します。** リポジトリのルートで依存を入れます。

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
```

macOS／Linuxの仮想環境有効化は `source .venv/bin/activate` です。

1. 自分のGoogle Cloudプロジェクトを作り、YouTube Data API v3を有効化。
2. Google Auth Platform／OAuth同意画面を設定。テスト運用なら本人をテストユーザーに追加。組織やGoogleの審査・ポリシーに従います。
3. OAuthクライアントを **デスクトップアプリ** として作り、JSONを取得。Webアプリやサービスアカウントの鍵は使用しません。
4. ローカル専用 `.local/` フォルダを作り、本人のJSONを `.local/client_secrets.json` に配置。
5. 次で本人がブラウザーへログインし、アクセス権限と、表示された**チャンネル名・ID**を確認します。

```powershell
python scripts/youtube_upload.py channels
```

通常は動画アップロードとチャンネル確認の権限を要求します。別チャンネルだった場合は投稿せず、`channels --reauthorize` で本人が選び直してください。追加字幕が必要な場合のみ `channels --with-captions --reauthorize` を使用し、字幕管理の `youtube.force-ssl` 権限も本人が確認します。既存tokenの権限不足を黙って拡張せず、明示の再認証を求めます。

token、checkpoint、チャンネル情報、動画ID、再開session URLは `.local/` に保存されます。**秘密情報なので、GitHub・配布ZIP・共有フォルダへ入れないでください。** `.gitignore` で除外しますが、強制追加や別保存先に注意。`--local-dir` を使う場合も公開対象外にします。

## 6. manifestに任意数の動画を指定

`examples/upload-manifest.example.json` を参考に、例えば `work/upload-manifest.json` を作ります。**パスの基準はmanifestの置き場所**です。サンプルはダミーで、実ファイルを用意するまで検査で止まります。

```json
{
  "videos": [
    {
      "key": "lesson-01",
      "video": "lesson-01/out/video.mp4",
      "thumbnail": "lesson-01/public/thumbnail.jpg",
      "captions": "lesson-01/out/video.srt",
      "title": "指定資料の解説 第1回",
      "description": "説明・出典URL・チャプターを記入。合成音声・AI画像による解説です。",
      "tags": ["解説", "学習"],
      "madeForKids": false,
      "containsSyntheticMedia": true
    }
  ]
}
```

`videos` に必要な数だけ並べ、`key` は一意の英数字・ハイフン・アンダースコアにします。サムネとSRTは省略可。`captions` があっても、**`--with-captions` の明示なしには追加字幕を送りません**。動画に焼き込んだ字幕は変わりません。

別ファイルの本文は `titleFile`／`descriptionFile`、タグのJSON配列は `tagsFile` に指定できます。直接値とFile版は併用しません。`madeForKids` は必須で、本人が対象視聴者を判断してtrue／falseを指定します。任意の `containsSyntheticMedia` はYouTubeの合成・改変コンテンツの基準を確認して設定し、省略時は自動申告しません。既定カテゴリ27（教育）、言語jaは `categoryId`／`language`／`captionName` で変更できます。

まず、通信も認証も行わないローカル検査を実行します。

```powershell
python scripts/youtube_upload.py validate --manifest work/upload-manifest.json
```

## 7. 非公開投稿と途中再開

`YOUR_CHANNEL_ID` を、本人ログインで表示された実際のIDに置き換えます。未指定や不一致なら送信を開始しません。

```powershell
python scripts/youtube_upload.py upload --manifest work/upload-manifest.json --expected-channel-id YOUR_CHANNEL_ID
```

新規動画を**非公開（private）**で投稿し、通知はfalseにします。選んだ回だけなら `--keys lesson-01 lesson-03` を付けます。manifestに公開範囲を隠して指定することはできません。

中断したら、**同じmanifest、公開範囲、`.local/`**で同じコマンドを再実行。受信済みバイトを問い合わせて再開し、完了済みkeyはスキップします。サムネや任意字幕だけ失敗した場合もその段階から続けます。

入力ファイル、本文、公開範囲が変わったら再投稿せず停止します。checkpointを消して回避すると二重投稿のおそれがあります。先にStudioで実在動画を確認し、修正ならその動画を編集してください。同じcheckpointを使う投稿処理は同時に一つだけ動かします。session失効も自動新規投稿をせず停止します。

追加字幕が必要なときだけ、本人が字幕権限を確認した後、検査と投稿の双方に `--with-captions` を付けてください。追加字幕の一覧取得や挿入はAPI割当を消費します。[公式の割当コスト](https://developers.google.com/youtube/data/determine_quota_cost) を確認してください。割当の日次リセットは太平洋時間0時です（日本時間は標準時17時・夏時間16時）。

## 8. 公開を明示する場合

非公開動画を後から公開するなら、**YouTube Studioでその動画を選んで**変更してください。本スクリプトは既存動画やチャンネル全体を一括公開しません。

新規投稿から公開する場合だけ、明示の2フラグが必要です。対象はmanifestと `--keys` で選んだ動画に限ります。

```powershell
python scripts/youtube_upload.py upload --manifest work/upload-manifest.json --expected-channel-id YOUR_CHANNEL_ID --keys lesson-01 --privacy public --allow-public
```

限定公開は `--privacy unlisted`。未確認APIプロジェクト等で公開投稿が制限されることがあります。送信後は所有チャンネルと実際の公開範囲をAPI照合し、不一致なら停止して自動再公開しません。YouTube側の処理完了・Studioの表示も確認してください。

## トラブル対応

| 状況 | 対応 |
|---|---|
| 既定音声がない | 公式VOICEVOXで玄野武宏とエンジンの起動を確認。本人の声として表示しません。 |
| npmやブラウザー導入が失敗 | Node.js対応版、ネット制限、Remotionの案内を確認。 |
| チャンネル不一致 | アップロードは開始しません。名前・IDを確認し、本人が `channels --reauthorize` で選び直します。 |
| OAuth権限・テストユーザー | 自分のCloudプロジェクトの同意画面、テストユーザー、必要scopeを確認。他人のclientは共有しません。 |
| quota／uploadLimit | API割当やチャンネルの上限を確認。checkpointを残し、解除後に同じコマンドで再開。 |
| サムネが拒否 | サイズ・容量・形式と、チャンネルのカスタムサムネイル利用条件を確認。 |
| HTTP 308 | 再開可能アップロードの途中経過です。リダイレクトせずRangeを処理します。httplib2には依存していません。 |
| TLS証明書エラー | Python投稿ではtruststoreでOS信頼ストアを使用。組織CAは管理者の標準手順でOSへ導入。Remotionの初回ブラウザー取得で同じ問題が出るNode.js 24等では `node --use-system-ca node_modules/@remotion/cli/remotion-cli.js browser ensure` を使えます。SSL検証無効化や個人CA同梱は禁止。 |
| lockが残った | 投稿処理が動いていないことを確認してから `.lock` だけ除去。checkpoint本体は保持。 |
| JSON・パスの問題 | UTF-8で保存し、manifestの場所から相対パスを確認。まずvalidateを実行。 |

API操作の成功や即時表示を保証するものではありません。回線、認証、割当、YouTubeの処理状況によって停止する場合は、実際の状態を確認して再開してください。

## テストと構成

```powershell
python -m unittest discover -s tests -v
```

テストは実認証・通信・外部投稿を行いません。bootstrap新規作成と上書き拒否、チャンネル不一致、private既定、明示の公開フラグ、追加字幕既定off、HTTP308、送信完了直後からの再開、完了keyスキップ、変更入力の拒否、同時起動防止を確認します。実際の認証や投稿は利用者本人の環境で検証してください。

初版の配布前には、新規bootstrap→npm ci→型検査→サンプル音声・字幕・口パク生成→15.7秒のMP4書き出しを実行確認しています。動画は1920×1080／30fps／H.264・AACで、代表フレームも視認しました。個人のOAuthを使う実アップロードはこの検証に含めていません。

- `skills/murai-character-video/`：導入するスキル。画像、Remotionスターター、制作と投稿の補助スクリプトを同梱。
- `scripts/youtube_upload.py`：リポジトリからの投稿入口。実装はスキル側と共通。
- `examples/`：個人のID・tokenを含まないダミーmanifest。
- `tests/`：実投稿なしのテスト。
- `.local/`／`work/`／`out/`：各自の作業領域。Git対象外。

コードは [MIT License](LICENSE)。素材・第三者資料については [ASSET_NOTICE.md](ASSET_NOTICE.md) を確認してください。

参考：[YouTube認証](https://developers.google.com/youtube/v3/guides/authentication)、[再開可能アップロード](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol)、[videos.insert](https://developers.google.com/youtube/v3/docs/videos/insert)、[truststore](https://truststore.readthedocs.io/)、[Remotion](https://www.remotion.dev/docs/)。
