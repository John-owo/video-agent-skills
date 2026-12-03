---
name: video-materials
description: 影片剪輯前的素材整理：從手機（MTP）或資料夾找出某段期間的照片與影片、複製到 D:\video-agent\<影片代號>\source、建 EXIF 索引、做接觸表、分級初選、產生可點選的選片頁、量測每段影片的晃動。Use when the user says「整理素材」「找出我那時候拍的」「素材初選」「選片」「把手機的影片抓下來」「看看有哪些能用」, or before any edit with video-concat-edit when no index/selection.csv exists yet.
---

# video-materials：素材蒐集、索引與初選

產出是 `D:\video-agent\<影片代號>\index\selection.csv`：每項素材一個固定 ID、一行描述、一個分級。之後的剪輯（`video-concat-edit`）只認這份表與這些 ID。

腳本在本檔旁的 `scripts/`。Python 一律用 `py` 執行（需要 numpy；Git Bash 的 `python` 沒有 numpy）。另需 `ffmpeg`、`ffprobe`、`exiftool`，本機都已安裝。

## 資料夾

```
D:\video-agent\<影片代號>\
  source\<來源>\     複製進來的原檔，永不修改（phone-camera、camera-trip、music、sfx…）
  index\             media-exif.csv、selection.csv
  cache\contact\     縮圖、每日接觸表、items.csv、review_g*.csv
  cache\vidscan\     晃動數據與每秒影格帶
  previews\          selection.html
```

影片代號與路徑只用英數字與連字號。素材、快取、預覽都放工作根目錄（範例用 `D:\video-agent`），不放進雲端同步的專案資料夾；文件與紀錄寫在專案的 git 內（`docs/<影片代號>-materials.md` 與工作紀錄），開工前先讀那裡的規則與紀錄頂部。

## 流程

### 1. 找素材（手機走 MTP，唯讀）

手機沒有磁碟代號，用 `Shell.Application` 列舉：

```powershell
powershell -File scripts\mtp_list.ps1                       # 不給裝置名：列出可用裝置
powershell -File scripts\mtp_list.ps1 -Device "<裝置名稱>" -SubPath "內部共用儲存空間\DCIM" -Depth 2
powershell -File scripts\mtp_files.ps1 -Device "<裝置名稱>" -SubPath "內部共用儲存空間\DCIM\Camera" -OutCsv D:\video-agent\<代號>\phone-files.csv
```

- 依檔名時間（`IMG_yyyymmdd_hhmmss`）篩出期間。期間邊界不確定時，複製頭尾兩天的幾張照片讀 EXIF GPS，確認人在哪裡，再定範圍。
- 同期間的其他資料夾（`Pictures\LINE`、`Pictures\AdobeLightroom`、截圖、`.trashed-` 回收桶檔）先列數量給使用者，問要不要納入，不要自行決定。
- **範圍與數量、總大小先給使用者確認，再複製。**
- 相機影片常在別處（例如照片庫裡依日期分的資料夾）。使用者提到「相機拍的」時去找；找到的壓縮檔先看內容日期，可能是別趟的素材。

### 2. 複製到 source（手機端不動）

把要的檔名寫成一行一個的清單檔，然後：

```powershell
powershell -File scripts\mtp_copy.ps1 -Device "<裝置名稱>" -SubPath "內部共用儲存空間\DCIM\Camera" -ListFile list.txt -Dest D:\video-agent\<代號>\source\phone-camera
```

複製後逐一比對檔名與大小，影片再用 `ffprobe` 確認可讀。已在 D 槽的素材可以不複製、直接引用，但 **Concat 只讀 `D:\video-agent` 底下的檔案**，要進剪輯的仍需複製一份到 `source\`，並在文件記下來源路徑。

### 3. 索引與接觸表

```bash
py scripts/index.py   D:/video-agent/<代號>                 # -> index/media-exif.csv
py scripts/contact.py D:/video-agent/<代號> phone-line=L phone-lightroom=R
```

`contact.py` 依時間排序給 ID：照片 `P001`、影片 `V001`；`資料夾=字母` 讓該來源另成一組（`PL001`）。每張照片一格、每段影片取 10%／50%／90% 三格（`V012a/b/c`），每 12 格一張 `sheet_<日期>_NN.jpg`，ID 印在格子左上。

**ID 一旦發給評分者就不能重編。** 之後要移除素材，從各 CSV 刪該行即可；重跑 `contact.py` 會讓後面的編號位移、與評分對不上。

### 4. 分級

把接觸表按日期分給數個子代理（每組約 100–150 項），各寫一份 `cache\contact\review_g<N>.csv`，欄位固定：

```
id,desc,category,quality,aesthetic,vertical_fit,tier,dup_of,note
```

- `desc`：一句話寫出地點與畫面內容。`category`：風景、街景、交通移動、細節、餐食、團體、學習活動、document_text 等。
- `quality`、`aesthetic`：1–5。`vertical_fit`：裁成 9:16 是否可行（good／ok／poor）。
- `tier`：A 是能當主力的畫面，B 是可用，C 是重複、失焦、過暗或只有資訊價值。`dup_of` 填較好那張的 ID。
- `note` 一定要寫出：**清楚的正臉、裸露、證件或含個資的文件、他人拍攝的圖、方向錯誤、疑似 AI 生成**。

子代理交回後自己檢查：每個 ID 都有評分（`gallery.py` 會印 missing／unknown），並實際打開 A 級的接觸表抽看分級是否合理。A 級以外沒抽查的，在紀錄裡寫未驗證。

### 5. 選片頁

```bash
py scripts/gallery.py D:/video-agent/<代號> "頁面標題"
```

合併成 `index\selection.csv`（多一欄 `pick`：A、B 為 `keep`，C 為 `drop`；列在 `index\tech-rescue.txt` 的 C 級 ID 為 `keep_tech`）並寫出 `previews\selection.html`。使用者在頁面上點選保留或不要、匯出清單。交給使用者前，用本機伺服器實際開一次頁面確認縮圖有顯示。

`keep_tech` 用於「畫面不好看但內容重要」的素材：只進長影片，短影音只從 `keep` 選。

### 6. 影片晃動掃描（要剪影片時再做）

```bash
py scripts/vidscan.py D:/video-agent/<代號>
```

輸出 `cache\vidscan\shake_summary.csv`（每支影片的晃動中位數與最穩的 3 秒起點，最穩的排前面）、`shake.csv`（逐秒）、`strips\<ID>.jpg`（每秒一格、印有秒數）。挑片段時把影格帶與晃動數據一起給子代理，請他們回報「ID、入點秒數、長度、內容、是否有正臉」。

## 一定要做的檢查

- **個資與肖像**：證件翻拍、登機證、有姓名的講義，先告訴使用者，由使用者決定刪除或模糊。正臉、裸露畫面要當事人同意；使用者沒說可以用之前，成片避開清楚正臉。
- **刪除**：使用者要求刪除素材時，移到 Windows 資源回收筒，不要永久刪除，並同步從所有 CSV、接觸表、選片頁移除。手機端一律不動。
- **方向**：相機直拍的影片可能沒有旋轉標記（畫面是橫躺的）。用 `ffmpeg -vf transpose=2`（或 `1`）轉成中間檔放 `cache\`，原檔不動。
- **格式**：Concat 不讀 NEF／DNG，RAW 先轉 JPEG／TIFF。縮圖拼接中斷時，多半是像素格式不一致，統一成 `yuvj420p` 再拼。
- **地點**：從畫面推測的地點要標「推測」，不要寫成事實。

## 收尾

在專案的 `docs/<影片代號>-materials.md` 記下：來源與數量、ID 規則、分級結果、需注意的項目、使用者的選片決定；在專案的工作紀錄頂部記一筆（做了什麼、驗證了什麼、沒驗證什麼、停止點）。
