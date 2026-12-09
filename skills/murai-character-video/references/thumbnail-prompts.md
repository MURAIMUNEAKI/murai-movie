# 承認済みサムネの再現

参照は `assets/template/public/references/approved-thumbnail.png`。夜の庁舎・深い紺と青緑・金の装飾、右の紺スーツ赤ネクタイの人物、左の白大見出し＋金大見出し、上の金章バッジ、下の補足という構成を維持する。シリーズ名・番号・見出し・補足だけを依頼内容に置き換える。

画像生成ツールで参照を表示し、edit参照として渡す。日本語コピーは短く、白1行＋金1行、各10字以内程度を目安にする。資料の内容を歪める煽りや、根拠のない数字を追加しない。

```text
Use case: text-localization. Japanese YouTube thumbnail, horizontal 16:9.
Edit target: the supplied approved thumbnail. Replace ONLY the text below.
Preserve the exact dark navy/teal civic-building background, gold arcs,
bottom grid and subtle chart, gold lighting, and the illustrated man's face,
hair, navy suit, white shirt, red tie, smile, raised index finger, position,
scale and pose. No redesign, extra figures, or extra diagrams.
Text verbatim:
Top series label: 「{シリーズ名}」
Gold badge: 「{第N章 または指定ラベル}」
Main white ONE-LINE headline: 「{白見出し}」
Main gold ONE-LINE headline: 「{金見出し}」
Bottom white support: 「{短い補足}」
Remove the old text entirely, without remnants or duplicated wording.
Keep the same text zones, gold underline and hierarchy. All Japanese text
must be correct and legible, fully inside frame, clear of the man.
```

生成後は実画像で文字を確認し、誤字は再生成・修正する。出力をYouTube用1280×720へ整え、2MB未満か検査する。元の高解像度PNGとプロンプトを編集素材として保存する。サムネ差替えの依頼は本編の再レンダリングを必須にしない。
