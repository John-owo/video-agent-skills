---
name: video-animation
description: 需要「生成」動畫或動態圖像時先讀這份選工具：片頭、動態字卡、圖表與流程圖動畫、原理示意、數學推導，輸出 mp4。Use when the user says「做動畫」「做片頭」「動態字卡」「原理動畫」, or an edit needs a generated shot no footage covers. Routes to hyperframes, gsap-*, remotion-best-practices, notebook-film, manimce-best-practices and blender-3d.
---

# video-animation：動畫生成的工具選擇

這份只負責選工具與交代怎麼接回剪輯流程；每個工具的寫法在各自的 skill 裡，選定後載入它。

## 選哪一個

| 需求 | 用 | 原因 |
| --- | --- | --- |
| 說明片裡的動畫字卡、標題、圖表、流程圖、疊在實拍上的元素 | `hyperframes`（元件先查 `hyperframes-registry`，時間軸與緩動查 `gsap-timeline`、`gsap-core`、`gsap-performance`） | HTML＋GSAP，一個檔一張字卡，改字改版面最快；`video-narrated-explainer` 的流程已經接好。Apache-2.0，沒有授權費。 |
| 整支都是動畫、手繪筆記本風、有旁白的短片 | `notebook-film` | 公民課期中動畫（永續公民實踐，2026-10）就是它做的：Remotion＋SVG 描邊手寫字＋水彩濾鏡＋edge-tts，範本可直接建置。 |
| 自己寫 Remotion 場景、改 `notebook-film` 的元件、地圖路線動畫、資料驅動的批次影片 | `remotion-best-practices` | Remotion 官方指引。React 元件化，適合結構複雜、要重複套資料的片。 |
| 數學、幾何、座標圖、演算法、訊號與電路原理的推導式動畫 | `manimce-best-practices` | Manim 擅長精確的圖形變換與公式；其他工具做這類內容很費工。 |
| 需要真實光影的 3D 鏡頭：立體標題、金屬與玻璃材質、倒影、景深、產品模型展示 | `blender-3d` | Blender Cycles 光線追蹤。一格約十秒，只用在幾秒鐘的重點鏡頭。 |
| 只是要素材之間的轉場、字幕、調色 | 不用生成動畫 | `video-concat-edit` 的轉場與字卡就夠。 |

拿不定主意時用 HyperFrames：本機已驗證能跑、不必裝東西、改起來最快。

## 使用前要知道的事

- **HyperFrames**：SatLoRa 專案固定用 `npx --yes hyperframes@0.8.186`，並已關閉遙測（`hyperframes telemetry disable`）。`hyperframes-registry` 開頭會要求先問使用者是否送出使用紀錄，照它寫的問。
  registry 實測可用（2026-12-03，0.8.186）：`init <名稱> --non-interactive --example blank` → `catalog --query "<英文>" --json` → `add <元件> --json` → 在 `index.html` 用 `data-composition-src` 掛上 → `check` → `render . -o out.mp4 --quiet`。執行前設 `HYPERFRAMES_NO_TELEMETRY=1` 與 `HYPERFRAMES_SKIP_SKILLS=1`：後者不設的話 `init` 會連上 GitHub 檢查並更新本機的 skills。block 有自己的長度（例：`data-chart` 15 秒），掛載的 `data-duration` 比它短就只播前段，要完整播就給足長度或改它的時間軸。
  青森長影片的 10 段說明動畫（2026-12-04）實測要點：
  - 多段同風格的動畫用一支 Python 產生器寫出每段的 `index.html` 再逐段算圖（範例：專案的 `tools/aomori-2026/anim/flat_build.py`，共用 CSS、GSAP 小工具與素材準備），改風格只改一處。
  - 字型：`@font-face` 用 `url("assets/fonts/…")` 指到複製進專案的字型檔；本機已安裝的字用 `local("Noto Sans TC")`。已下載的 OFL 字型在 `D:\video-agent\_fonts\`：源泉圓體 2 TW（Heavy 做描邊大標、Bold／Medium 做標籤）、jf 粉圓（手寫感說明）。
  - 實拍影片放進畫面：先用 ffmpeg 裁好長度、變速、尺寸（`setpts`、`crop`、`-an`），再用 `<video class="clip" muted playsinline data-start data-duration>` 放進框裡；不要讓 HyperFrames 去 seek 原始 4K 檔。
  - 同一屬性第二次補間要加 `immediateRender: false`，否則暫停的時間軸一建好就套用終值；SVG 群組旋轉用 `svgOrigin: "x y"`。
  - `snapshot` 預設在有 `GEMINI_API_KEY` 時把畫面送給 Gemini 分析：一律加 `--describe false`。抽特定時間：`snapshot . --at 8.8 --no-end --describe false -o <資料夾>`。
  - 單張靜態樣張（還沒進 HyperFrames 時）可用 Edge 無頭截圖：`msedge.exe --headless=new --disable-gpu --hide-scrollbars --user-data-dir=<暫存資料夾> --window-size=1920,1080 --screenshot=D:/…/x.png file:///D:/…/x.html`（不加 `--user-data-dir` 會因設定檔被占用而不寫檔；路徑用正斜線）。
- **Remotion**：個人與 3 人以下的組織免費，4 人以上的公司要買授權；用在公司或商業案子前先告訴使用者。本機路徑過長會讓算圖報 `spawn ENOENT`，解法記在 `notebook-film`（把 headless shell 複製到短路徑並設定 `setBrowserExecutable`）。算圖加 `Config.setChromiumOpenGlRenderer('angle')` 用 GPU，實測同一段 60 格從 37–39 秒降到 14–15 秒。
  從零建立實測可用（2026-12-03，4.0.548）：`npx create-video@latest --yes --blank --no-tailwind <名稱>` → 寫 `src/Composition.tsx` → `npx tsc --noEmit` → `npx remotion render <CompositionId> out/x.mp4`；專案放在不太深的路徑時沒有遇到 `spawn ENOENT`。範本預設輸出 `yuvj420p`（全範圍色彩），和其他流程的 `yuv420p` 不同：要剪進別的片時把 `remotion.config.ts` 的 `Config.setVideoImageFormat("jpeg")` 改成 `"png"`，或進片前用 ffmpeg 轉成 `yuv420p`。中文字用 `fontFamily: '"Microsoft JhengHei"'` 可直接顯示。
- **Manim**：已安裝 0.22.1（2026-12-03，裝在 `py` 的 Python 3.12）。用 `py -m manim` 執行，前面加 `PYTHONIOENCODING=utf-8`，否則進度訊息在 cp950 主控台會出錯：
  `PYTHONIOENCODING=utf-8 py -m manim render -qh --fps 30 -r 1920,1080 -o out.mp4 scene.py SceneName`，成片在 `media/videos/<檔名>/1080p30/`。
  中文字要指定字型：`Text("…", font="Noto Sans TC")`（襯線用 `Noto Serif TC`，可加 `weight=SEMIBOLD`）。微軟正黑體可顯示中文，但「戶」會顯示成日文字形「戸」，使用者也嫌字體醜。公式用 `MathTex`、`Tex`：MiKTeX 25.12 已安裝（2026-12-03，`%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64`，已開啟缺套件自動安裝），實測上下標、分式、`\left( \right)`、`\log` 排版正確。MiKTeX 的路徑已加進使用者 PATH，但在安裝前就開著的終端機看不到：Manim 報找不到 `latex` 時，先在指令前加 `export PATH="/c/Users/wu970/AppData/Local/Programs/MiKTeX/miktex/bin/x64:$PATH"`。第一次用到新的 LaTeX 套件時會自動下載，那次算圖會比較久。`MathTex` 裡不要放中文，中文說明用 `Text`。
  淺色底要自己設 `self.camera.background_color`，預設是黑底。黑底動畫要疊在實拍上時用 ffmpeg 的 screen 混合，且必須先轉 RGB（`format=gbrp`）再 `blend=all_mode=screen`，在 YUV 下混合整個畫面會變洋紅色。
- 這些 skill 除了 `notebook-film` 都是外部來源，各資料夾的 `SOURCE.txt` 記有來源與版本。它們的說明裡若要你安裝套件、申請 API key、送出使用紀錄，先問使用者。

## 風格

動畫的風格不是固定的。`references/styles.md` 列了十幾個方向（編輯排版、粗體動感、動態字、資料圖表、手繪筆記、技術藍圖、數學推導、扁平插畫說明、紙張拼貼、寫實 3D、故障螢幕、極簡圖形、介面示範等）和各自適合的工具，可以混用；使用者有參考或品牌規範時以那個為準。沒有頭緒時挑兩三個方向各做一張靜態影格或幾秒樣片給使用者選。

使用者給參考影片時：先把瀏覽器靜音再逐段抽格看，用自己的話寫出顏色、線條、字型、版面與動態特徵；兩支參考風格不同時，同一段內容各做一張靜態樣張，再把使用者選的做成約 9 秒動態樣片，確認後才改全部。青森專案這樣做，使用者選了扁平插畫並要求「配上真實圖片」：照片放進粗框、影片放進畫裡的螢幕或直式相框。說明片的動畫不要只有插畫，盡量帶到使用者實際拍到的畫面。

不論哪種方向都成立的事：

- 動畫要表達內容本身的變化（流程在走、數值在變、東西在組裝），不是替靜態圖加縮放平移。
- 有旁白時，語音先做，畫面長度與元素出場時間對齊語音。
- 動畫長度撐滿它在片中的時間，不要提早停住。
- 會燒字幕的片，畫面下方留出字幕區（1080p 約 200 px）。
- 先給使用者看靜態影格或幾秒樣片確認風格，再做完整支。

## 接回剪輯流程

- 輸出規格跟主片一致：解析度、幀率（1080p 用 30 fps）、`yuv420p`。要疊在實拍上的元素輸出透明底（PNG 序列或 ProRes 4444／WebM alpha），或直接在 HyperFrames 裡把實拍當底。
- 進 `video-narrated-explainer`：動畫是 HyperFrames 字卡時放 `motion/`，由 `make_video.py` 依旁白長度算圖；其他工具算好的 mp4 當實拍素材放 `footage/<鏡頭編號>_說明.mp4`。
- 進 `video-concat-edit`：算好的 mp4 複製到 `D:\video-agent\<影片代號>\source\generated\`，在規格 JSON 裡當一般鏡頭使用。淺色底的動畫要改深色字幕、讓字幕底漸層跳過（見該 skill 的 `scrim.spans`）；動畫自己已有地名說明時，不要再疊地點標籤。
- 交付前跑 `video-qc`，抽格看動畫的起點、終點與中段。沒有聲音的動畫片段加 `--silent`。
