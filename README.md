# murai-movie — 村井キャラの解説動画を作り、自分のYouTubeへ投稿

指定したWebページ・PDF・文章から、日本語の図解・音声・字幕付き動画と投稿素材を作るCodexスキルです。**各利用者がGitHubをダウンロードして制作し、本人のYouTubeチャンネルへ投稿します。作者のチャンネルへ送る機能や共通の認証情報はありません。**

題材、章数、動画の長さ、出典、タイトルは自由に指定できます。特定サイトや18章シリーズには固定していません。調査・台本化・画像生成には対応するCodex／ChatGPTの機能が必要です。URLを貼るだけで内容確認や本人認証をせず自動公開するプログラムではありません。

## 内容と機能

- 原文の要点と重要な例外を、場面ごとの台本・図解・ナレーション・2行以内の字幕へ整理。
- Remotionで1920×1080／30fps／H.264・AACの動画を生成。濃紺と明るい青灰を使い分け、ミントと金で要点を強調。比較・工程・記載例・内訳・チェックなどの説明画面がナレーションに合わせて動きます。
- 同梱10ポーズを切り替え、人物の可視高を325pxに統一して右下へ配置。口は音声の強弱で開閉、手は手首から動きます。人物名のラベルは表示しません。
- VOICEVOXの青山龍星（ノーマル）で男性音声を合成。音声実尺から尺・字幕SRT・タイムスタンプ・口パクデータを生成。
- 承認参照と同じ濃紺×金、右の人物、左の白／金の大見出しでYouTubeサムネイルを制作。
- 各動画のタイトル、概要欄、タグ、台本、出典、字幕、サムネイルを整理。
- 本人OAuthとチャンネルID照合で、manifestの任意数の動画とサムネイルを投稿。既定は非公開、checkpointで再開と重複防止。
- **動画に焼き込んだ字幕は既定ON、YouTubeのオン／オフ式の追加字幕は既定OFF**。字幕の重なりとAPI割当の消費を避けます。SRTは生成し、希望する場合だけ追加字幕として送れます。

口の動きは音量に同期する方式で、発音別の厳密なリップシンクではありません。本人の録音音声や声のクローンではなく、同梱画像もAI生成の解説用素材です。人物が内容を実際に発言・確認・保証したという意味ではありません。[素材について](ASSET_NOTICE.md) も確認してください。

## 必要環境・利用条件

- Codex等のエージェント環境。資料調査や画像生成を依頼する場合は、その機能が利用できること。
- Node.js：Remotion対応版（例：22.13以降の22系、24系）。Python 3.10以上。
- 既定の音声生成には、[公式VOICEVOX](https://voicevox.hiroshiba.jp/product/aoyama_ryusei/) の起動が必要です。ローカルエンジンの127.0.0.1:50021を利用します。
- 投稿には本人のGoogleアカウント／YouTubeチャンネル、本人が管理するGoogle Cloudプロジェクトが必要。動画制作のみならYouTube認証は不要です。

Codex・画像生成・外部TTS等の料金、Remotionの商用利用条件、Google APIの割当や投稿制限は各サービスで確認してください。MITライセンスは、それらの料金や条件を免除するものではありません。

## 1. ダウンロードとスキル導入

GitHubの **Code → Download ZIP** で展開するか、次を実行します。

```powershell
git clone https://github.com/MURAIMUNEAKI/murai-movie.git
cd murai-movie
```

`skills/murai-character-video` を自分のCodexのスキルフォルダ（一般的には `~/.codex/skills/`）へコピーし、Codexを再読み込みします。既に同名スキルがある場合は、内容を確認してバックアップしてから更新してください。スキルはスターター・画像・補助スクリプトを含み、他案件のフォルダや認証には依存しません。

依頼例：

> $murai-character-video この資料を章ごとの解説動画にしてください。10ポーズの人物サイズをそろえて音声・動画内字幕を付け、濃紺と金のサムネイル、YouTube用タイトル・概要欄・タグも用意してください。まずローカルに作成してください。

## 2. 新規プロジェクトを作る

リポジトリのルートで実行します。環境によって `python` を `python3` に読み替えてください。

```powershell
python skills/murai-character-video/scripts/bootstrap.py --target work/lesson-01 --title "指定資料の解説" --source-url "https://example.com/source"
cd work/lesson-01
npm ci
```

コピー先は新規または空のフォルダのみ。既存ファイルは上書きせず停止します。`work/` はGit対象外なので各案件の情報を配布ソースと分離できます。複数章を並列制作するときは、`lesson-02` など章ごとにフォルダを分けます。

`config.json` のシリーズ名・回番号・出典と、`script.json` の見出し・図解・説明文を資料に合わせて編集します。比較・フロー・記載例などは `kind`、ナレーションと同期する項目は `cue` で指定できます。読み補正は `speak` を使います。形式は [制作手順](skills/murai-character-video/references/production.md) にあります。

## 3. 音声・字幕・本編を生成

プロジェクトフォルダ内で実行します。

```powershell
python -X utf8 generate-narration.py
python -X utf8 build-timeline.py --episode video
python -X utf8 tools/build-speech-envelope.py
npm run typecheck
npx remotion still src/index.ts AvatarSmoke out/avatar-smoke.png --frame=20
npm run render
```

完成動画は `out/video.mp4`、任意の外部字幕素材は `out/video.srt`。台本、`chapters.txt`、`captions.json` も出力します。`npm run dev` でStudioを開けます。既定音声がない場合は `public/narration/<scene-id>-<line-index>.wav` を別のTTSで用意してから、タイムライン以降を実行してください。

原文の例外、統計の時点、架空例と実在データ、難読語を確認します。本編を再生し、音声・文字切れ・字幕と人物の重なり・ポーズ間の人物サイズを確認してから投稿してください。

## 4. サムネイルと投稿文

`public/references/approved-thumbnail.png` は**デザイン参照**です。画像生成で人物・背景・配色を維持し、題材に合わせて章番号、白1行＋金1行の大見出し、下の短い補足を変更します。参照の「第1章」や元テーマの文字をそのまま別資料に使わないでください。

詳しい [サムネイル生成プロンプト](skills/murai-character-video/references/thumbnail-prompts.md) に従い、日本語・章番号・余白を視認します。投稿用は1280×720、PNGまたはJPEG、2MB未満で `out/thumbnail.png` 等へ保存します。

タイトル、概要欄、タグも内容から作成します。青山龍星を使った動画の概要欄には `VOICEVOX:青山龍星` を記載します。概要欄には出典URL・年度・チャプター、必要に応じて合成音声／AI画像と架空例の説明を入れます。権利のある資料と素材を使い、誤解を招く本人発言・保証の表示をしないでください。

企業・個人事業主、企業などと契約した個人が青山龍星の音声を使用した作品を公開する場合、収益の有無にかかわらず、投稿名義主は事前にななはぴの許可を得てください。[VirVox Projectの利用規約](https://virvoxproject.wixsite.com/official/voicevoxの利用規約)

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
      "thumbnail": "lesson-01/out/thumbnail.png",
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
| 既定音声がない | Windowsの音声設定を確認するか、別TTSで命名規則に沿うWAVを用意。本人の声として表示しません。 |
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
