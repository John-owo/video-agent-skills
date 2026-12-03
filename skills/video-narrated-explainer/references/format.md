# 檔案格式

## script/narration.json

```json
{
  "output": "my-video.mp4",
  "voice": "zh-TW-YunJheNeural",
  "rate": "-5%",
  "gap_s": 0.35,
  "pronounce": { "18650": "一八六五零" },
  "segments": [
    { "id": "S1", "title": "開場", "lines": ["第一句。", "第二句，可以有逗號。"] }
  ]
}
```

| 欄位 | 說明 |
| --- | --- |
| `output` | 成片檔名（在 `build/`）。不寫就用資料夾名。 |
| `voice`、`rate` | edge-tts 的聲音與語速。 |
| `gap_s` | 同一段內句與句之間的停頓。 |
| `pronounce` | 只影響 TTS 念法的替換表；字幕仍顯示原文。 |
| `segments[].id` | 段落代號，`timeline.json` 用它對應畫面；真人旁白檔名也用它（`S1_00.wav` 是 S1 的第 0 句）。 |
| `segments[].lines` | 每個元素是一句旁白，也是一句字幕來源。一句太長會自動在標點處切成多段單行字幕。 |

## timeline.json

```json
{
  "lead_s": 0.5,
  "tail_s": 0.8,
  "grade": "eq=contrast=1.08:saturation=0.88,vignette=PI/5",
  "segments": {
    "S1": [
      { "at_line": 0, "shot": "S1-01", "badge": "live", "overlay": "ov-title", "desc": "產品 45 度環繞", "in": 0.2, "wide": true },
      { "at_line": 2, "motion": "features" }
    ]
  },
  "end_card": { "motion": "end", "duration": 3 }
}
```

| 欄位 | 說明 |
| --- | --- |
| `lead_s`、`tail_s` | 每段開頭與結尾的留白秒數。 |
| `grade` | 選用。覆寫寬銀幕實拍的調色濾鏡（ffmpeg 濾鏡字串）。 |
| `at_line` | 這個畫面從該段第幾句旁白（0 起算）開始，顯示到下一個畫面開始或段落結束。每段第一個畫面一律從段落開頭開始。 |
| `shot` | 鏡頭編號。在 `footage/` 找檔名以 `<編號>_` 開頭的影片或圖片。 |
| `desc` | 鏡頭說明；沒素材時顯示在佔位圖上。有 `shot` 就要寫。 |
| `motion` | 動畫字卡名（`motion/<名>.html`）。 |
| `fallback_motion` | 這個鏡頭沒有實拍時改用的動畫。 |
| `optional` | 選拍鏡頭：沒交素材就整個略過，不放佔位圖。 |
| `in` | 素材起點秒數。素材不夠長時最後一格會定住。 |
| `wide` | 裁成 2.35:1（上下黑邊）並套調色。`crop_y` 是取景上緣（縮到 1920 寬後的座標），預設置中。 |
| `blur` | 要模糊的區域清單 `[[x, y, w, h], ...]`，成片 1920×1080 座標。 |
| `badge` | 疊上 `cards/ov-badge-<名>.html` 的角標（例：「實拍」「螢幕錄影」）。只疊在實拍與佔位圖上。 |
| `overlay` | 疊上 `cards/<名>.html`（例：片名）。 |
| `end_card` | 片尾：`motion` 與固定 `duration`。 |

## motion/*.html（HyperFrames 動畫字卡）

範本 `template/motion/points.html` 是最小可用的例子。必須保留：

- `<div id="root" data-composition-id="main" data-duration="…" data-width="1920" data-height="1080">`：腳本會覆寫 `data-duration`。
- `const CUES = [...];` 這一行：腳本會整行換成本段每句旁白相對這個畫面開頭的秒數。在這個畫面開始之前就念完的句子是負數。
- `const tl = gsap.timeline({ paused: true });` 與 `window.__timelines["main"] = tl;`。
- `const D = parseFloat(document.getElementById("root").dataset.duration);` 取得實際長度，慢推近之類的全程動畫用它當 duration。

元素出場時間用 CUES 算，例如某張卡在第 2 句念到一半時出現：`CUES[1] + (CUES[2] - CUES[1]) * 0.5`。最後一句沒有下一個 CUE，用 `D` 當終點。

單獨預覽或檢查字卡：在 `motion/` 內執行 `npx --yes hyperframes@0.8.186 preview` 或 `check`。

## cards/*.html

用 Chrome headless 截成 1920×1080 PNG。檔名 `ov-` 開頭的以透明底輸出，疊在實拍上；`body` 加 `class="clear"`。

## footage/ 與 voiceover/

- `footage/S3-01_任意說明.mp4`：以鏡頭編號加底線開頭。同資料夾的 `notes.txt` 等非媒體檔會被忽略。
- `voiceover/S1_00.wav`：有檔就取代該句 TTS，時間軸依它的實際長度重排。
