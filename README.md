# video-agent-skills

讓 AI 代理（Claude Code、Codex）在 Windows 上剪片與產生動畫的一組 Agent Skills。每個 skill 是一個資料夾：`SKILL.md` 寫流程與踩過的坑，`scripts/` 是可直接執行的腳本。

**它們是為 Windows 寫的**，路徑與工具版本可能要照你的環境調整，見下方「環境」。

## Skills

| Skill | 做什麼 | 主要腳本 |
| --- | --- | --- |
| [`video-materials`](skills/video-materials/SKILL.md) | 從手機（MTP）或資料夾找素材、複製、EXIF 索引、接觸表、分級初選、選片頁、晃動掃描 | `mtp_*.ps1`、`index.py`、`contact.py`、`gallery.py`、`vidscan.py` |
| [`video-concat-edit`](skills/video-concat-edit/SKILL.md) | 用 [Concat](https://github.com/jub0t/Concat) 的 MCP 剪片：配樂拍點、規格 JSON 建專案、字卡、調色、特效、轉場、變速、疊圖、照片鏡頭、長影片、防手震。附[風格方向](skills/video-concat-edit/references/styles.md)與[特效目錄](skills/video-concat-edit/references/effects.md) | `build.py`、`cc.py`、`beats.py`、`onsets_window.py`、`music_extend.py`、`stabilize.py` |
| [`video-qc`](skills/video-qc/SKILL.md) | 成片驗收：響度、真峰值、黑畫面、凍結、逐鏡抽格、穩定前後抖動比較 | `qc.py`、`jitter.py` |
| [`video-narrated-explainer`](skills/video-narrated-explainer/SKILL.md) | 旁白稿驅動的說明片：TTS（或 AI 複製語音）、單行字幕、HyperFrames 動畫字卡、實拍，一支腳本組裝 | `make_video.py`、`template/` |
| [`video-transcript`](skills/video-transcript/SKILL.md) | 本機語音辨識、繁體字幕、依逐字稿剪訪談或口播 | `transcribe.py`、`cut.py`、`burn.py` |
| [`blender-3d`](https://github.com/John-owo/blender-3d-skill) | 已獨立成[自己的 repo](https://github.com/John-owo/blender-3d-skill)（原名 `video-3d-blender`）：Blender 建模、3D 影片鏡頭、照片投影浮雕、照片建模與 AI 圖轉 3D 的清理 | 見該 repo |
| [`video-animation`](skills/video-animation/SKILL.md) | 動畫工具選用指引：什麼需求用哪個工具、[風格方向](skills/video-animation/references/styles.md)，以及怎麼接回剪輯流程 | — |

風格不寫死：skill 提供的是可挑可混的方向與做法，每支片的樣子由題材與使用者決定。

典型流程：`video-materials` → `video-concat-edit` → `video-qc`；說明片走 `video-narrated-explainer`；講話為主的片先過 `video-transcript`；需要生成畫面時看 `video-animation`。

## 安裝

把 `skills/` 底下要用的資料夾放進代理讀得到的 skills 目錄：

```powershell
git clone https://github.com/John-owo/video-agent-skills
Copy-Item -Recurse video-agent-skills\skills\video-* "$env:USERPROFILE\.claude\skills\"
```

Codex 或其他支援 `SKILL.md` 的代理，放到它的 skills 目錄即可。裝好後開新的工作階段才會載入。

## 搭配的外部 skills（不包含在本 repo）

`video-animation` 會把工作導向下列外部 skill，以及獨立 repo 的 [`blender-3d`](https://github.com/John-owo/blender-3d-skill)。它們各有自己的授權，請從原始來源安裝；安裝前先讀過內容，尤其是帶腳本的。

| Skill | 來源 | 安裝 | 用途 |
| --- | --- | --- | --- |
| `hyperframes`、`hyperframes-cli`、`hyperframes-registry` | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes)（Apache-2.0） | `npx skills add heygen-com/hyperframes` | HTML＋GSAP 動畫字卡、圖表、約 450 個現成元件 |
| `gsap-core`、`gsap-timeline`、`gsap-performance` | [greensock/gsap-skills](https://github.com/greensock/gsap-skills)（MIT） | `npx skills add https://github.com/greensock/gsap-skills` | 時間軸與緩動的寫法 |
| `remotion-best-practices` | [remotion-dev/skills](https://github.com/remotion-dev/skills) | `npx skills add remotion-dev/skills` | React 寫的影片場景。Remotion 本體對 4 人以上的公司需付費授權 |
| `manimce-best-practices` | [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill)（MIT） | `npx skills add adithya-s-k/manim_skill/skills/manimce-best-practices` | 數學、訊號、原理推導動畫 |

注意：HyperFrames 的 CLI 有匿名遙測，`init` 預設會連上 GitHub 檢查並更新本機 skills；不要的話設 `HYPERFRAMES_NO_TELEMETRY=1` 與 `HYPERFRAMES_SKIP_SKILLS=1`。

## 環境

建議環境：Windows 11、Python 3.12（以 `py` 執行）、Node 24、ffmpeg 9（需含 `vidstab`、`subtitles` 濾鏡）、NVIDIA 顯示卡（語音辨識與 Blender 會用到）。

| 用到的 skill | 需要 |
| --- | --- |
| 全部 | `ffmpeg`、`ffprobe`、Python、`numpy` |
| `video-materials` | `exiftool` |
| `video-concat-edit` | Concat 0.2.12（`%LOCALAPPDATA%\Programs\Concat\concat.exe`） |
| `video-narrated-explainer` | `pip install pillow edge-tts`、Chrome、Node（`npx hyperframes@0.8.186`） |
| `video-transcript` | `pip install faster-whisper opencc-python-reimplemented`；用 NVIDIA GPU 另加 `nvidia-cublas-cu12 nvidia-cudnn-cu12` |
| [`blender-3d`](https://github.com/John-owo/blender-3d-skill)（另一個 repo） | Blender 5.3 |
| 動畫（外部） | `pip install manim`、MiKTeX（要排公式時） |

要照自己環境改的地方：

- **工作根目錄**：腳本與說明以 `D:\video-agent\<影片代號>\` 為例（素材、快取、專案、輸出都放這裡，不進版控）。Concat 的寫入範圍由 `CONCAT_MCP_ROOTS` 決定，`cc.py` 預設設成 `D:\video-agent`，可用環境變數覆寫。
- **語音模型位置**：`transcribe.py` 的 `MODELS` 常數（預設 `D:\video-agent\_tools\whisper-models`）。
- **字型**：字幕與範本預設微軟正黑體。
- **Blender 路徑**：`blender-3d` 已搬到[獨立 repo](https://github.com/John-owo/blender-3d-skill)，路徑設定見該 repo 的 README。

## 限制

- 手機 MTP 腳本依賴 Windows 的 Shell 介面，不同手機顯示的資料夾名稱不同。
- 語音辨識會聽錯專有名詞，多人同時講話或背景音樂大聲時錯誤更多，字幕一定要校對。
- 防手震只對部分鏡頭有效：步行造成的晃動沒有軟體能消除。
- Blender 算圖很慢，只適合幾秒鐘的重點鏡頭（細節見 `blender-3d`）。

## 授權

本 repo 的內容以 [MIT](LICENSE) 授權。外部 skill 與各工具依其各自的授權。
