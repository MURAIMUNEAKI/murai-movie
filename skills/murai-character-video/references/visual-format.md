# 人物と画面の仕様

## 高さの正規化

同じキャンバスへobject-fit:containするだけでは、横に手を広げたexplainポーズが縮む。PNGの透明余白を除く可視bboxを使い、身長で倍率を決める。

同梱Avatarは内部780×690px、画面390×345pxとして表示する。内部の可視身長は650pxで、実表示では325pxになる。

```text
scale = 650 / (bboxBottom - bboxTop)
left  = 450 - mouthXNormalized * sourceWidth * scale
top   = 690 - bboxBottom * scale
```

顔の基準点は口の中心。すべてのポーズで内部x=450へ合わせる。表示枠は右41px・下55px、390×345px。背景のミントのパネルはleft89/right29/bottom0/height272。手のための余白を確保し、素材の縦横比は変えない。

10ポーズ：neutral、explain、think、point、greeting、palm-up、two-hands、thumbs-up、questioning、chest。頭の傾きや表情は各画像に含まれる。neutralとthinkは自然な休止として手を静止。two-handsは継ぎ目を保つため片側を動かす。

## 口と手

`Avatar` は外から `openingOverride`（0〜1、既定0）と `localFrame` を受ける独立コンポーネント。グローバルなtimelineや音声ファイルをimportしない。口元は同一人物の既存画像から、閉口と開口のテクスチャを動画内のCanvasレイヤーとして合成する。元PNGは変更しない。

`tools/build-speech-envelope.py` は16-bit PCM WAVから25ms RMSを計算し、clipごとの音量で正規化する。無音フレームを0、発話を0〜1にし、30fpsの配列を出力する。厳密な音素同期とは表記しない。

手は元位置を消し、手だけを手首中心に回転し、袖口の重なりを戻す。素材を交換する場合はmouth座標、手のpolygon、pivot、bboxを新素材に合わせて再調整する。元の手が残る二重像と、袖の透明な切れ目を代表フレームで視認する。

## 本編レイアウト

背景#F7F4EC、文字#173D48、強調#177A7D、金#E7BA61。上部にシリーズ名・章、左上に大見出し、中央左に図解、人物は右下。字幕はleft88/right398/bottom58、白字を深い青緑の面へ置く。1音声文は40〜60字程度を目安にし、意味を保って2行以内へ折り返す。長すぎる文は音声単位を分ける。

図解は原文の内容に合わせて作る。スターターの3枚カードは既定の例であり、すべての話題をカードへ強制しない。時系列は矢印、数値関係は式、比較は対比として表現すると理解しやすい。音声の意味と画面の強調を合わせる。
