---
name: video-concat-edit
description: 用 Concat（concat.exe --mcp headless）把選好的素材剪成影片：分析配樂拍點、寫剪輯規格 JSON、用腳本建出可在 Concat GUI 開啟的專案並匯出 mp4；含字卡、調色、轉場、防手震、人聲與配樂壓低。Use when the user says「剪一支 Reels」「剪影片」「幫我剪」「換配樂」「重排鏡頭」「加字卡」「做防手震」「出下一版」, or asks to change an existing cut under D:\video-agent.
---

# video-concat-edit：用 Concat 剪片

每一版成片都由一份**規格 JSON**加 `scripts/build.py` 產生。改片就是改規格、換版號、重建，舊版專案與成片保留，使用者可以回頭比較。

- 素材與選片表來自 `video-materials`（`index\selection.csv`、`cache\contact\items.csv`、`cache\vidscan\`）。
- 建完一定接著跑 `video-qc`，量過、看過才交給使用者。
- 以旁白與字幕為主的說明片不走這裡，用 `video-narrated-explainer`。需要素材沒拍到的畫面（片頭、圖表、原理示意）時用 `video-animation` 生成，算好的 mp4 放 `source\generated\` 當一般鏡頭。
- Python 用 `py`（需要 numpy）。規格檔存在專案 git 內的 `tools/<影片代號>/<版名>.json`；影片檔全部放在工作根目錄，不進版控。

## 開始前

1. 讀專案的工作紀錄與 `docs/<影片代號>-*.md`，確認上一版停在哪、使用者上次說了什麼。
2. 需求不清楚的只問會改變成片的事：比例與長度、平台、風格參考、配樂由誰提供、能不能出現人臉。風格沒指定時偏精緻、克制，以構圖與節奏為主。
3. 使用者給了參考影片就實際去看（逐格），把結構寫進 `docs/<影片代號>-<片名>-spec.md`：開場怎麼做、每鏡多長、字卡樣式、轉場。不要憑印象描述一個流行格式；沒查證的說法要標明是推測。

## 流程

### 1. 配樂與拍點

```bash
py scripts/beats.py MUSIC.mp3 beats.txt          # BPM 候選、第一拍、強起音、每 2 秒 RMS
py scripts/onsets_window.py MUSIC.mp3 160 215    # 某一段內的起音（時間, 強度）與每 0.5 秒 RMS
```

- 從 RMS 找出要用的段落：通常取到曲子自然收尾，讓結尾不必硬切。
- 找段落裡最強的下拍，把最重要的鏡頭（揭曉、標題）對在那一拍上；`grid.origin` 由它往回推。
- 速度會飄的曲子（獨奏鋼琴）不要只靠固定 BPM：`grid.snap` 會把每個剪點吸附到 0.15 秒內最近的強起音。
- 配樂與音效複製到 `source\music\`、`source\sfx\`。有版權的音樂要記下使用者說的用途（例：只發在某個平台）。

### 2. 選鏡頭

- 影片為主。照片做推拉與轉場的效果不如影片：可用片段不夠就把片子剪短，不要用照片撐長度。使用者要照片回顧或幻燈片時才以照片為主：鏡頭的 `file` 直接放圖檔，加 `zoom`（慢推近或拉遠，相鄰兩張交替方向）與 `dissolve` 轉場。
- **第一顆鏡頭要最有記憶點**，風景好的往前放；讓人看不懂的說明性畫面刪掉或集中在中段。
- 每顆鏡頭都要有入點秒數。入點從 `cache\vidscan\strips\<ID>.jpg`（每秒一格）挑，避開晃動、告示牌掃過、有人入鏡的那幾秒。
- 慢歌每鏡 1–2 拍（約 1.2–2 秒）是可用的起點，風景大景給 3–4 拍。

### 3. 寫規格、先乾跑

規格欄位見 `references/spec.md`，內有一份完整範例。

```bash
py scripts/build.py tools/<代號>/reels-v1.json --dry
```

`--dry` 不碰 Concat，只印每顆鏡頭的起點、長度、入點、來源長度，並檢查素材夠不夠長、配樂夠不夠長。表看起來對了再正式建。

### 4. 建專案並匯出

```bash
py scripts/build.py tools/<代號>/reels-v1.json
```

產生 `projects\<name>\`（Concat 專案）、`projects\<name>-build.json`（實際時間表，給 `video-qc` 用）、以及 `output` 指定的 mp4。專案資料夾已存在時腳本會拒絕執行：換版號，不要刪舊版。

### 5. 驗收與修改

跑 `video-qc`。使用者回饋後，複製規格為下一版（`reels-v2.json`）、改 `name` 與 `output`、重建。規格檔最上方用 `"note"` 欄位記下這一版是依使用者哪句話改的。

規格表達不了的需求（逐字字幕、遮罩、變速），用 `scripts/cc.py` 自己寫腳本，仍然照「另開一版、不改舊版」的方式做。`py scripts/cc.py` 列出所有工具，`py scripts/cc.py clip_update` 印出單一工具的參數格式；猜參數之前先查。

## Concat 的行為（v0.2.12）

- **只用 headless 模式**，並設 `CONCAT_MCP_ROOTS=<工作根目錄>`（`cc.py` 會設，預設 `D:\video-agent`）。沒設時寫入範圍是家目錄；window 模式沒有辦法改寫入範圍。
- **只能讀寫 `D:\video-agent` 底下**：別處的素材要先複製到 `source\`。路徑只用英數字。
- 時間單位是秒；**關鍵影格的 `at` 是片段內 0–1 的比例**，不是秒。
- 字卡的 `fontSize`、`offsetY` 與 shape 的寬高都是相對畫面高度的比例；`offsetY` 0 在正中、正值往下。
- **片段的 `fadeOut` 只淡出聲音**，畫面不會變暗。畫面淡出要用 opacity 關鍵影格（`build.py` 的 `fadeOutLast`）。
- 第一顆鏡頭的 `fadeIn` 會蓋掉開頭幾格：主體只出現在前半秒的鏡頭不要加（`fadeInFirst` 設 0）。
- 放片段的順序：先加在時間軸遠處、修剪兩端、再移到定位，然後讀回確認起點與長度。直接在定位修剪會推擠相鄰片段。
- 同時間出現的多行字卡要放在不同軌（規格的 `lane`）。
- 內建 CJK 字型是簡體字形，系統字型優先。日文與繁中字卡指定字型（例：日文 `Noto Serif JP`、英文 `Georgia`）並抽格確認字形。
- 白字壓在雪地、天空上會看不清楚：開 `scrim`（下半部黑色漸層），或把字卡移到畫面較暗的區域。
- MCP 只能輸出 mp4，可調 `crf`（範例用 18、H.264），沒有位元率選項；不能匯入 LUT；自動字幕只在 GUI。
- 不讀 RAW（NEF／DNG）。相機直拍影片若沒有旋轉標記，先用 ffmpeg `transpose` 轉成中間檔。
- headless 的 `preview_frame` 用 CPU 合成，轉場與特效可能和輸出不同：以匯出後的影片抽格為準。

## 長影片（橫式、有現場音、分章節）

不寫 `grid`，每顆鏡頭給 `dur`（秒），`video` 設 `1920x1080`；`total` 可以不寫。要保留現場音的鏡頭加 `"keepAudio": true`，並用 `volume` 把各段調到相近的音量，建完用 `video-qc` 量：手機原始音訊的峰值常超過 −1 dBFS。章節標題用 `titles`，以 `@鏡頭id` 對位。

長片先分章節各建一個專案、各自驗收，最後再接起來；一次建完整支，出錯時要重來的範圍太大。以講話內容為主的片（訪談、vlog、口播）先用 `video-transcript` 依逐字稿剪好，再進這裡加片頭、字卡與配樂。

## 防手震：預設關，量過才開

Concat 的穩定只對原本就算穩的鏡頭有小幅幫助（smoothness 0.5、maxZoom 1.15 約減少 10–15% 抖動）；提高到 0.9 或用 tripod 模式沒有改善。對步行視差、大雪、水波**無效或更糟**：穩定器會去追飄雪，大雪中的固定景物開了穩定之後反而在畫面中漂移。

使用者要求防手震時：

1. 所有鏡頭先設 `"stabilize": true` 建一版，再跑 `py scripts/build.py SPEC.json --nostab` 建同時間軸的未穩定對照。
2. 用 `video-qc` 的 `jitter.py` 逐鏡比較兩支輸出的同一段。
3. 沒改善或變差的鏡頭把 `stabilize` 關掉，重建，並把每鏡數據記進文件。
4. Concat 穩不下來的鏡頭，再試 ffmpeg vidstab：`py scripts/stabilize.py 原檔 <工作根目錄>/<代號>/cache/stab/<ID>.mp4 --ss <入點> --t <長度>`。它會輸出穩定版與同段未穩定對照並印出兩者的抖動；有改善才把穩定版當成該鏡頭的 `file`（入點改 0）。它對一般手持晃動可以明顯改善（抖動可降到一半左右），對飄雪與水面波浪的鏡頭會變差。
5. 兩種都救不回來的鏡頭，換入點（`vidscan` 的最穩 3 秒）或換鏡頭，並直接告訴使用者這顆穩不下來。步行造成的視差沒有軟體能消除。

## 聲音

- 目標整合響度約 −16 到 −14 LUFS，真峰值不超過 −1 dBFS。配樂本身太大或太小就調 `music.gain`（例：峰值過高的現場錄音 0.75、很小聲的鋼琴曲 2.0），調完重量。
- 人聲、旁白先用 ffmpeg 壓縮加限幅做成 `cache\audio\*_comp.wav` 再放進去：
  `-af "acompressor=threshold=-24dB:ratio=4:attack=5:release=80:makeup=8,alimiter=limit=0.5:level=false,aresample=48000"`
  規格的 `voice` 會在人聲段把配樂壓到 `duck`（0.35）。人聲要對字卡時，先量出每個字在音檔裡的起點，拆成幾段各自對位。
- 你聽不到聲音，只能量測。交付時明講「聽感未驗證」。

## 交付

回報：成片路徑、長度、解析度、響度與峰值；專案資料夾；重建指令；素材依賴；已知限制與**未驗證項目**（GUI 開啟專案、手機上觀看、實際聽感，除非真的驗過）。同樣內容寫進專案的工作紀錄，並更新 `docs/<影片代號>-<片名>-spec.md`。使用者說定版之前不要 commit。
