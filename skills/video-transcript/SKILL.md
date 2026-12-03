---
name: video-transcript
description: 語音辨識與以逐字稿為基礎的剪輯：把影片或錄音轉成帶時間的逐字稿、自動產生並燒錄繁體中文字幕、依對話內容剪訪談／vlog／口播（保留要的句子、去掉廢話與空白）。本機 faster-whisper，用 GPU。Use when the user says「自動上字幕」「幫這支影片加字幕」「轉逐字稿」「聽打」「剪訪談」「剪 vlog」「把廢話剪掉」「去掉停頓」「只留講到 X 的部分」, or any edit of footage where what is said decides the cut.
---

# video-transcript：逐字稿、自動字幕、依對話剪接

腳本在本檔旁的 `scripts/`，用 `py` 執行。辨識在本機跑（faster-whisper `large-v3-turbo`，有 NVIDIA GPU 時約為音訊長度的十分之一），音訊不會上傳。模型放在 `D:\video-agent\_tools\whisper-models`，第一次用某個模型時會下載（約 1.6 GB）。

## 1. 轉逐字稿

```bash
py scripts/transcribe.py VIDEO.mp4 --prompt "專有名詞、人名，用頓號分開"
```

輸出在 `VIDEO.transcript\`：

- `transcript.txt`：每段一行 `[編號] 起-訖 文字`。**先讀這份。**
- `transcript.json`：含每個字的時間，後續剪接與字幕都用它。
- `subs.srt`、`subs.ass`：單行字幕，在標點與停頓處斷行。

選項：`--lang en` 或 `--lang auto`；直式影片加 `--max-width 14`（橫式預設 26 個全形字）；`--cpu` 強制不用 GPU。

## 2. 校對（一定要做）

辨識會聽錯專有名詞、數字、同音字。句子與時間通常是對的，但例如「LoRa」會聽成「羅爾」、「封包」聽成「風包」、「下傳」聽成「下船」。

- `--prompt` 放進正確的專有名詞可以減少錯誤，但不會全對。
- 逐行讀 `transcript.txt`，對照你知道的內容（稿子、畫面上的字、專案文件）找出錯字，用 `--fix` 重跑：

  ```bash
  py scripts/transcribe.py VIDEO.mp4 --prompt "…" --fix "羅爾=LoRa,風包=封包,下船=下傳"
  ```

- OpenCC 會把「平台、基地台」轉成「平臺、基地臺」，不要的話一併放進 `--fix`。
- 你聽不到聲音：無從判斷的地方（人名、聽不清楚的段落）列給使用者確認，不要自己猜一個寫上去。
- 也可以直接改 `transcript.json` 的 `text`，再用 `--from-json` 重出字幕（見下）。

## 3. 上字幕

```bash
py scripts/burn.py VIDEO.mp4 VIDEO.transcript/subs.ass OUT.mp4
```

樣式是微軟正黑體、白字、半透明深色底、單行置底，字級依畫面短邊自動算。原片已經有燒進去的字幕時不要再疊一層。只要字幕檔、不燒錄（上傳 YouTube 用）就交 `subs.srt`。

要放進 Concat 專案而不是燒錄時，照 `subs.srt` 的時間用 `captions_add` 或 `title_add` 加（`video-concat-edit` 的 `cc.py`）。

## 4. 依對話剪接

1. 讀 `transcript.txt`，依使用者的要求決定保留哪些段落（編號）。口播常見的取捨：重講的句子留最後一次、離題與口頭禪整段拿掉、開場寒暄縮短。
2. 把保留清單與理由給使用者看過再剪；內容取捨是使用者的決定。
3. 先乾跑看剪接表，再輸出：

   ```bash
   py scripts/cut.py VIDEO.mp4 VIDEO.transcript/transcript.json OUT.mp4 --keep "0-4,7,9-13" --dry
   py scripts/cut.py VIDEO.mp4 VIDEO.transcript/transcript.json OUT.mp4 --keep "0-4,7,9-13"
   ```

   或用 `--drop "5,6,8"` 表示其餘都留。相鄰保留段之間的停頓短於 `--max-gap`（預設 0.6 秒）會保留，較長的空白會被剪掉；每段前後留 `--pad`（預設 0.12 秒）並加 10 毫秒音訊淡入淡出避免爆音。
4. 剪完的片重出字幕（時間已換算到新時間軸，不必重新辨識）：

   ```bash
   py scripts/transcribe.py OUT.mp4 --from-json OUT.transcript/transcript.json
   py scripts/burn.py OUT.mp4 OUT.transcript/subs.ass OUT-subbed.mp4
   ```

畫面是硬切，同一個鏡位連續剪會有跳接。處理方式：在跳接處蓋 b-roll、交替放大 105–110% 做成刻意的推近，或把 `OUT.cutlist.json` 的時間拿去 `video-concat-edit` 建專案後加轉場。段落要重排順序時，分次輸出再接，或直接在 Concat 專案裡排。

## 驗收

- 跑 `video-qc` 的 `qc.py`。
- 抽幾個剪接點前後各一格，確認沒有剪在嘴型一半或手勢中間。
- 字幕抽格看斷行與錯字。
- 回報時說明：辨識文字校對到什麼程度、哪些詞是你改的、哪些地方請使用者確認；實際聽感未驗證。

## 限制

- 多人同時講話、背景音樂很大聲、台語或中英夾雜時錯誤會變多；`--lang auto` 對夾雜語言不一定比較好。
- 不分辨說話者。需要標示誰在講時，請使用者指出，或依畫面判斷後手動標。
- 字的時間誤差約 0.1 秒，`--pad` 設太小會切到字尾。
