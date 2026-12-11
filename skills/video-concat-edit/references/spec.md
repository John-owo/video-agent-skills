# build.py 規格 JSON

路徑可寫相對於 `root` 的路徑或絕對路徑；所有檔案都必須在 `D:\video-agent` 底下。時間單位為秒。

```json
{
  "note": "v2：使用者說「十和田湖放前面，然後接奧入瀨」",
  "root": "D:/video-agent/aomori-2026",
  "name": "reels-v2",
  "output": "exports/aomori-reels-v2.mp4",
  "video": {"width": 1080, "height": 1920, "fps": 30},
  "total": 45.5,
  "crf": 18,

  "music": {"file": "source/music/starry-dream-slowed.mp3", "in": 31.49, "gain": 1.0, "fadeIn": 0.3, "fadeOut": 1.8},
  "grid": {"bpm": 64.6, "origin": 31.776, "snap": 0.15},

  "grades": {
    "autumn": {"temperature": 6000, "saturation": -8, "contrast": -6, "fade": 8, "highlights": -8},
    "snow":   {"temperature": 7300, "saturation": -16, "contrast": -4, "fade": 12, "highlights": -12},
    "night":  {"saturation": -4, "fade": 6, "shadows": 6}
  },
  "look": {"effectId": "concat.window-seat", "opacity": 0.55},
  "scrim": true,
  "fadeInFirst": 0.4,
  "fadeOutLast": 2.4,

  "shots": [
    {"id": "V086", "file": "source/phone-camera/VID_20261123_154900.mp4", "in": 210.0, "beats": 4, "grade": "autumn"},
    {"id": "V080", "file": "source/phone-camera/VID_20261120_101500.mp4", "in": 1.8, "beats": 4, "grade": "snow",
     "transition": ["dissolve", 0.5]},
    {"id": "V079", "file": "source/phone-camera/VID_20261120_100900.mp4", "in": 1.0, "beats": 4, "grade": "snow",
     "stabilize": true},
    {"id": "C8562", "file": "source/camera-trip/DSC_8562.MOV", "in": 3.22, "grade": "night", "transition": ["dissolve", 0.8]}
  ],

  "titles": [
    {"text": "The next station is…", "start": 0.35, "end": "@V080-0.25", "y": -0.02, "lane": 0,
     "style": {"fontSize": 0.016, "italic": true, "opacity": 0.95}},
    {"text": "Lake Towada", "start": "@V080+0.15", "end": "@C8562", "y": 0.205, "lane": 0,
     "style": {"fontSize": 0.0135, "italic": true, "opacity": 0.92}},
    {"text": "十和田湖", "start": "@V080+0.15", "end": "@C8562", "y": 0.245, "lane": 1,
     "style": {"fontFamily": "Noto Serif JP", "fontSize": 0.034, "fontWeight": 500}},
    {"text": "AOMORI", "start": "@V080+0.15", "end": "@C8562", "y": 0.288, "lane": 2,
     "style": {"fontSize": 0.0095, "tracking": 0.006, "opacity": 0.85}}
  ],

  "voice": [
    {"file": "cache/audio/next-station_comp.wav", "at": 0.55, "in": 0.0, "out": 1.23, "gain": 1.7},
    {"file": "cache/audio/next-station_comp.wav", "at": "@V080+0.02", "in": 1.23, "out": 2.56, "gain": 1.7}
  ],
  "duck": 0.35
}
```

## 欄位

| 欄位 | 說明 |
| --- | --- |
| `name` | 專案資料夾名，每一版一個（`reels-v1`、`reels-v2`）。已存在就拒絕執行。 |
| `total` | 成片長度。最後一顆鏡頭自動填滿到這裡。 |
| `music.in` | 從配樂檔的第幾秒開始用。`gain` 是音量倍率。 |
| `grid.bpm`、`grid.origin` | 拍格。`origin` 是**配樂檔裡**第 0 拍的時間；第 n 顆鏡頭起點 = `origin + 前面鏡頭 beats 總和 × 60/bpm − music.in`。第一顆鏡頭固定從 0 開始，所以 `origin` 可以比 `music.in` 早或晚一點，用來讓第二顆鏡頭落在指定的強拍上。 |
| `grid.snap` | 每個剪點吸附到這麼多秒內最近的強起音；0 表示關閉。 |
| 沒有 `grid` | 每顆鏡頭改寫 `"dur": 秒數`，依序相接；`total` 可省略（等於各 `dur` 的總和）。長影片用這個模式。 |
| `shots[].id` | 用素材 ID（`V080`），同一個檔案可以用在多顆鏡頭，id 加後綴區分（`V080b`）。字卡與人聲用 `@id` 對位。 |
| `shots[].file` 是圖檔 | jpg、png、webp、tiff、heic 等：當成靜態鏡頭，長度由 `beats` 或 `dur` 決定，不能有 `in`。 |
| `shots[].zoom` | `[起, 訖]` 的縮放倍率，相對於裁滿畫面後的大小，例：`[1.0, 1.08]` 慢推近、`[1.08, 1.0]` 拉遠。主要給照片用，影片也可以。 |
| `shots[].panX`、`panY` | `[起, 訖]` 的位移（畫面比例），例：`[-0.02, 0.02]` 緩慢橫移。搭配大於 1 的 `zoom`，否則會露出邊。 |
| `shots[].in` | 素材入點（秒）。 |
| `shots[].beats` | 這顆鏡頭佔幾拍。最後一顆不必寫。 |
| `shots[].grade` | `grades` 裡的名字，內容是 `concat.adjust` 的參數。 |
| `shots[].stabilize` | `true`（smoothness 0.5、maxZoom 1.15）或自訂 `{"smoothness":…, "maxZoom":…}`。預設不開，見 SKILL.md。 |
| `shots[].transition` | 進入這顆鏡頭的轉場 `[id, 秒數]` 或 `[id, 秒數, {參數}]`，例：`["dissolve", 0.5]`、`["whip-pan", 0.4]`。不寫就是硬切。全部轉場見 `effects.md`。 |
| `shots[].framing` | 預設 `fill`（裁滿畫面）。 |
| `shots[].keepAudio`、`volume` | 預設靜音；`true` 保留現場音，`volume` 是音量倍率。 |
| `shots[].effects` | 這顆鏡頭的特效鏈 `[{"id", "params", "keys"}]`，接在 `grade` 之後依序套用。id 與參數見 `effects.md`。 |
| `shots[].speed` | 播放速度，0.0625–16。鏡頭在時間軸上的長度不變，用掉的素材是 `dur × speed`。 |
| `shots[].motion` | 進出場與循環動態 `{"in": {"kind", "seconds"}, "out": {…}, "loop": {"kind", "seconds", "amount"}}`。 |
| `shots[].background` | 畫面沒蓋滿時的底，例：`{"kind": "blur", "amount": 0.7}`，搭配 `"framing": "fit"`。 |
| `shots[].audioEffects` | 保留現場音時的聲音效果 `[{"id", "params"}]`。 |
| `shots[].patch` | 其他 `clip_update` 欄位原樣傳入（`flipH`、`opacity`、`blend`、`crop`、`masks`）。 |
| `layers` | 特效層清單 `[{"effectId", "start", "end", "opacity", "params"}]`，蓋在整支片或某一段上。`look` 是只有一層時的簡寫。 |
| `overlays` | 疊在畫面上的圖或影片 `[{"file", "start", "end", "in", "scale", "offsetX", "offsetY", "opacity", "blend", "motion", "effects"}]`。 |
| `titles[].motion`、`words` | 字卡的動態（不寫就是淡入淡出），以及局部字的樣式 `[{"start", "end", "patch": {"color", "fontScale", "fontWeight"}}]`。 |
| `music.effects`、`voice[].effects` | 配樂與人聲的聲音效果。 |
| `look` | 蓋在整支片上的風格層，讓手機與相機畫面色調一致。 |
| `scrim` | `true` 或 `{"height": 0.5, "offsetY": 0.25, "color": "#000000a6"}`：字卡下方的黑色漸層。加 `"spans": [[起, 訖], …]`（秒）只在這些時段出現，讓淺色底的鏡頭不被壓暗。 |
| `fadeInFirst` | 第一顆鏡頭淡入秒數；主體只在開頭出現時設 0。 |
| `fadeOutLast` | 最後幾秒畫面淡出到黑（opacity 關鍵影格）。 |
| `titles[].start`／`end` | 秒數，或 `"@鏡頭id"`、`"@鏡頭id+0.15"`、`"@end-1.0"`。 |
| `titles[].y` | 垂直位置，畫面高度的比例；0 在正中，正值往下。 |
| `titles[].lane` | 同時間顯示的字卡要用不同 lane。 |
| `titles[].style` | 預設 Georgia、白色、帶陰影。`fontSize` 是畫面高度的比例：小字約 0.010–0.016、主標約 0.034。 |
| `voice[].at`／`in`／`out` | 放在時間軸哪裡，以及取音檔的哪一段。 |
| `duck` | 人聲期間配樂音量倍率。 |

## 已驗證範圍

2026-12-03 用 3 顆影片鏡頭、拍格、兩行字卡、scrim、look、配樂、人聲壓低、結尾淡出實際建出並匯出，抽格確認畫面正確。同日另以 1920×1080、不用拍格的 `dur` 模式建出 10 秒測試片：一顆保留現場音的影片鏡頭、兩張照片（`zoom` 推近與拉遠、`panX`、`dissolve`）、中文章節標題、結尾淡出，抽格確認正確。**配樂與現場音同時存在時的混音、`panY`、長度超過一分鐘的專案沒有實測。**
