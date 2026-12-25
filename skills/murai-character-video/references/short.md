# 村井動画で縦ショート

指定資料・出典・日付を確認する。既定は約40秒（38〜42秒を目安）、9:16、1080×1920、30fps、H.264/AAC。Windows のメイリオ太字、Python 3.10以上、Pillow、NumPy、FFmpeg、公式VOICEVOXを使う。

1. スキル直下から python scripts/bootstrap.py --short --target 新規フォルダ --title 題名 --source-url 出典URL で初期化。以下は生成先で作業。
2. config.json の sourceLabel と cover（テーマ、主数字、強調、問いの4文字列）を置換。script.json は仮の例をすべて置換し、6場面・8文程度を目安に、冒頭の問い、比較、具体例、結論へ絞る。lines の text が字幕、読み補正は speak、必要なら cut に改行位置の文字数。字幕は最大2行、数字・単位・固有名詞を分断しない。
3. title は見出し、headline は強調、kicker は年度など、note は補足。gesture は0指差し、1案内、2考える、3親指。図表は graph を true にし、比較なら bars にラベルと非負数値の組を2つ、unit に単位。人数なら count に1〜35、独自図は chart に public 相対画像パス。label と value は左下の要点。挿絵を使う文に artFile を指定し、資料に合う透過画像を public に用意する。
4. 正面と腕が一体の4ポーズ、母音と音量で動く12段階の口、まばたきを使う。通常は中央寄りの高さ680px、図表時は右下の高さ340px、下端1430px。切替は12フレーム。字幕と出典を下部に置き、冒頭6フレームに縦サムネを表示。音声は玄野武宏ノーマル、速度1.05。BGMは同梱曲を発話中に下げる。

```text
python -X utf8 short.py thumb
python -X utf8 generate-narration.py
python -X utf8 build-timeline.py --lead-frames 7 --tail-frames 7 --gap-frames 5
python -X utf8 tools/build-speech-envelope.py
python -X utf8 short.py check
python -X utf8 short.py ffmpeg
```

実尺が目標から外れた場合は台本を調整して音声から再生成。音声を途中で切らない。out/preview.jpg と完成MP4で口元の拡大、字幕、手とグラフ、音声同期、出典、サムネの切替を検査。out/short.mp4、public/thumbnail.jpg、out/video.srt、台本、投稿文、編集用ZIPを渡す。投稿文はタグ、出典、時刻、VOICEVOX:玄野武宏、合成音声・生成素材の使用を記載。投稿依頼時のみ youtube.md を参照。
