# カラフル版

## 正面版の人物と図表

- 本編は src/Root.tsx の Presenter と public/front を使用。正面・垂直の首、スーツ、手首から肘・肩まで一体の4ポーズを場面ごとに選択。旧 face.png、gestures.png、character や Avatar.tsx を混ぜない。別の描画環境でも tools/build-front.py の avatar と同じ素材・座標を使う。
- 1920×1080で下端 y=940 に固定。通常は中心 x=1505、高さ760。図表は中心 x=1693、高さ380。前後の通常場面側で12フレームかけて移動。図表は右端 x=1462 以内、字幕は y=940 以降。動くグラフや表は script.json の場面に "graph":true を指定し、View 内にその図表を実装。静止図表は "chart":"charts/part02.png" のように public 相対パスを設定すると自動縮小し、見出し込みの図表を表示する。graph 単独は人物配置の指定。図表の自動生成は行わない。
- public/front/body と lips のPNGは生成済み。通常は再生成不要。元の poses.png と speech.png を変更した場合にだけ Pillow・NumPy で python tools/build-front.py を実行し座標を再確認。音声ごとに queries.json、phones.json、speech-envelope.json を更新。閉口＋12段階、o/u は狭い口、前後フレームで平滑化。無音と閉鎖音は閉じる。口内に黒い図形や白い線を重ねない。
- 完成MP4で大きく開いた口と前後をカラー拡大し、二重の唇・歯の白線・ずれを点検。全ポーズの肘、手首、指先と数字、字幕、移動中の余白も確認する。

## 台本と画像

- config.json の sourceLabel を出典の短い名称に、episodeLabel を年度などの短い補足か空文字にする。sourceUrl は投稿用。seriesLabel は不要。
- script.json は配列。場面数は自由。最初は問い、最後は要点。台本と話速に合わせる。約50秒なら7場面のうち2、3、5、6場面に挿絵、他は大見出し中心が目安。
- title は意味の切れ目で改行した2行、各行7文字程度。kicker は節名。visual.items は1〜3個、label は合計18字以内が目安。detail は画面に出ない。lines は1文ずつ、text は正式表記で40字程度まで。読みの補正は speak のみ。SRTは2行まで、本編は全幅1行。
- 任意の variant は0〜6。省略時は順に循環。紫の弾む文字、青緑の矢印、赤の丸枠、青紫の回転、緑の二重枠、橙の斜め帯、紫桃の強調。gesture は 0 指差し、1 案内、2 考える、3 親指。省略すると自動。短い場面では要点が出揃う時間を確保する。
- public/topics.png は正方形・透過・等分2×2。題材別の挿絵4点を太い濃紺輪郭・白い縁・鮮やかな配色の統一感あるイラストに。各区画の内側に余白を取り、文字、枠線、背景なし。画像生成後に四分割の境界を目視する。art は左上0、右上1、左下2、右下3。省略した場面は文字のみ。追加シートは sheet に public 相対パス。artAt は場面冒頭からのフレーム番号で、語りの該当箇所に指定。省略時は場面の35%または65フレームの早い方。指定画像のないまま art を残さない。

例（配列の1要素）

```json
{"id":"part02","title":"支援を使う前に\n何を確認？","kicker":"利用条件","variant":2,"gesture":1,"art":0,"artAt":60,"visual":{"items":[{"label":"対象者"},{"label":"申請期間"}]},"lines":[{"text":"まず、対象者と申請期間を確認しましょう。"}]}
```

## サムネイルと冒頭

[三段ニュースサムネ](news-thumbnail.md) に沿って、タイムライン生成前に案件専用の public/thumbnail.jpg を作る。投稿用にも同ファイルをコピーする。config.json の thumbnail は public 相対パス。introSeconds の既定は 0.2。冒頭なしの指定なら 0 にする。旧案件は既存イントロとの二重挿入を避ける。

## 実行

公式VOICEVOXエンジンの玄野武宏（ノーマル）を使う。利用できない場合は状況を伝え、自動で代替音声にしない。生成先で以下を実行。エンジンのポートが異なる場合は generate-narration.py に --port を追加。WAVと同時に発音情報が保存されるので、台本修正後は順に再実行する。冒頭秒数を変えたらタイムラインと発話データを再生成し、投稿の章時刻は新しい out/chapters.txt に合わせる。

```text
npm ci
python -X utf8 generate-narration.py
python -X utf8 build-timeline.py --episode video
python -X utf8 tools/build-speech-envelope.py
npm run typecheck
npx remotion render src/index.ts Explainer out/video.mp4 --codec=h264 --pixel-format=yuv420p --crf=18 --audio-codec=aac --concurrency=4
python -c "import shutil; shutil.copyfile('public/thumbnail.jpg', 'out/thumbnail.jpg')"
```

- public/music.wav はこの形式のためにSoundで生成した約51秒の曲。短い動画は末尾フェード、長い場合は繰り返すので継ぎ目を確認。無音楽の指定は config.json の bgm を空文字にする。新曲の指定時はSoundを使用。
- 全場面で登場中と表示後を確認。見切れ、人物や字幕への重なり、手首、まばたき、無音時の閉口と発話時の口、音量バランスを検査。先頭0〜5フレームはサムネのみ、6フレーム目（0始まり）で本編へ切り替わることを確認。動画尺とフレーム数を src/timeline.json と照合。出典と読みを照合。サムネに字幕やシリーズ名がないことを確認。
- 編集用ZIPにはsrc、必要なpublic内の素材、script.json、config.json、依存関係とビルドスクリプトを含める。node_modules、旧版の不要な人物画像、秘密情報、ログは含めない。
