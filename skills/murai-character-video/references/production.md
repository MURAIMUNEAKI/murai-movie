# 制作手順と台本形式

## スターター

Python、Node.jsとRemotionを使う。日本語音声の既定はVOICEVOXの玄野武宏（ノーマル、速度1.0）。[公式VOICEVOX](https://voicevox.hiroshiba.jp/) を起動して、127.0.0.1:50021のエンジンに接続する。新規フォルダへコピーしたあと、次をプロジェクト内で実行する。

```powershell
npm install
# script.jsonとconfig.jsonを、依頼された題材・出典に合わせて編集
python -X utf8 generate-narration.py
python -X utf8 build-timeline.py --episode video
python -X utf8 tools/build-speech-envelope.py
npm run typecheck
npx remotion still src/index.ts AvatarSmoke out/avatar-smoke.png --frame=20
npx remotion render src/index.ts Explainer out/video.mp4 --codec=h264 --pixel-format=yuv420p --crf=18 --audio-codec=aac --concurrency=4
```

環境の実際の制限に応じて並列数を調整する。複数章の台本・資料調査・素材制作を並列化する場合は、担当範囲と出力先を分ける。共有のtimelineや一時ファイルを同時に上書きしない。章数、動画長、投稿先はユーザーの指定を優先する。

音声生成は `speak` があればそちらを読み、1文ずつモノラルPCM WAVを保存する。音源とクレジットは `public/narration/voice-settings.json` に記録し、YouTube概要欄に `VOICEVOX:玄野武宏` を入れる。以前のWindows音声生成スクリプト（`generate-narration.ps1`）は、既存作品の音声を再生成する場合などに明示して使う。

公開前にクレジットと禁止事項を確認する。特定の政治団体の宣伝や過度な賛美、誹謗中傷に使用しない。[VirVox Projectの利用規約](https://virvoxproject.wixsite.com/official/voicevoxの利用規約)

## 入力

`config.json` はseriesLabel、episodeLabel、title、sourceUrl、sourceLabelを持つ。人物の配置は維持し、題材固有の文字列をここへ入れる。説明画面は各場面の `kind` で選ぶ。

`script.json` は場面配列。以下は形式例であり、そのまま完成台本にしない。

```json
[
  {
    "id": "scene-01",
    "title": "短い見出し\n必要なら2行",
    "kicker": "節の位置",
    "kind": "cards",
    "pose": "greeting",
    "visual": {
      "items": [
        {"label": "要点1", "detail": "短い説明"},
        {"label": "要点2", "detail": "短い説明"},
        {"label": "要点3", "detail": "短い説明"}
      ],
      "note": "数値の年度や架空例など必要な注記"
    },
    "lines": [{"text": "表示用の説明文。", "speak": "必要な場合だけ読みを調整。"}]
  }
]
```

`kind` と任意の `items[].cue`・`items[].amount` は [説明画面の選び方](visual-format.md#説明画面の選び方) を参照。

idは英数字・ハイフン・アンダースコア。speak省略時はtextで音声を作る。法律用語や人名の難読はspeakで調整し、字幕の正式表記は保つ。原文各節をカバーし、重要な例外を落とさず、時点のある数字を断定的な永久事実にしない。

## 生成物と検査

- WAV：public/narration。音声尺でtimelineを生成し、字幕を後から独立に短くしない。
- タイミング：src/timeline.json。場面fromと場面内line.startは30fpsの整数フレーム。
- 口開度：src/speech-envelope.json。全体フレームを添字にし、場面切替で0に戻さない。
- 字幕：out/video.srt、out/captions.json。表示2行以内・順序・重複なしを検査する。題材のサービス名・略語・ファイル名・操作ラベルを、元画面や公式表記と照合し、合成音声用のカナが字幕に混ざっていないかを確認する。
- 投稿素材：台本、サムネ、タイトル、概要欄、タグ、チャプター、出典、検査結果を章ごとに整理する。

MP4はffprobeなどで1920×1080/30fps/H.264/AAC、想定尺と音声トラックを確認する。音声が聞こえるか、代表場面の字幕・図解・人物を視認する。全サムネの番号とコピーを確認する。動画の内容を実際に確認してから完了を報告する。

たとえば台本の表示用 `text` は「NotebookLMで資料を整理し、index.htmlを保存します。」とし、発音を調整するときだけ `speak` に「ノートブックエルエムで資料を整理し、インデックスドットエイチティーエムエルを保存します。」と書く。字幕だけの訂正なら、現在の `speak` とWAVを使い、表示文字と字幕の折り返しを更新する。

公開や投稿を頼まれていない制作では、ローカル成果物の作成までに留める。投稿を依頼された場合も指定の公開範囲を守り、変更後の実際の状態を確認する。
