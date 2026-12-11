# 用使用者自己的聲音做旁白（AI 複製語音）

青森長影片（2026-12-04）實際做過一次（VoxCPM2）。使用者要「用我的聲音弄成 AI 聲音」且要免費時，照這份做。

## 選模型

| 模型 | 授權 | 備註 |
| --- | --- | --- |
| VoxCPM2（openbmb/VoxCPM2，voxcpm 2.0.3） | Apache-2.0 | 實際使用。bf16 約 8 GB 權重，生成時佔 5.3–5.7 GiB 顯示記憶體；啟動後第一句 25–45 秒，之後約即時 |
| BreezyVoice | Apache-2.0 | 台灣口音、可用注音指定讀音；備案，沒試 |
| Fish Speech S2-Pro | 研究授權 | 較重，沒試 |

在哪台電腦跑只看顯示記憶體夠不夠，不必固定在哪一台：VoxCPM2 實測佔 5.3–5.7 GiB，6 GB 的卡太緊（青森時筆電的 RTX 4050 6 GB 沒試，直接改到使用者桌機的 RX 9070 XT 16 GB 跑）；8 GB 以上的 NVIDIA（CUDA）或 AMD（ROCm）卡都可以，剪輯那台夠力就直接在那台做，省掉交接。

AMD 卡在 Windows 用 ROCm 版 PyTorch 的實測紀錄：驅動更新後 PyTorch 2.12+rocm7.14 出現 `hipErrorInvalidImage`，換成 2.15.0+rocm10.2.0（AMD `https://stable.repo.amd.com/rocm/whl-next/`，`torch[device-gfx1201]`）才正常。Hugging Face 的 xet 下載卡在 0 bytes 時，改用 curl 下載權重。

## 生成與剪輯不在同一台時

寫一份 handoff 文件（青森：專案 `docs/aomori-2026-voice-handoff.md`）與生成腳本（`tools/aomori-2026/voice_gen.py`），交回時附 `HANDBACK.md`、`manifest.csv`（每段每版、`pick` 欄標選用版）與全部 wav。交回的檔案放 D 槽，不放 OneDrive 專案資料夾。

## 聲音樣本

- 10–30 秒、單人、安靜環境，附**逐字稿**（照實際念法，多念或少念的字也要寫進去）。青森用使用者念兩段旁白共 20.7 秒，轉 mono、峰值 0.7。
- 錄了幾個樣本時讓使用者選：聲音偏低沉的樣本複製出來也偏低。

## 送進模型的文字

- **一律先轉簡體字**（OpenCC t2s）：繁體字輸入會被念成粵語（語音辨識判斷為 `<|yue|>`）。字幕仍用原本的繁體稿。
- 英文縮寫與型號寫成念法：KEYENCE → 基恩斯、KV-1000 → K V 一千、FX3U → F X 3 U、PLC → P L C、GNSS → G、N、S、S（連寫會少念一個 S）、日文品牌依日文念（SASAKI → Sasaki）、多音字換同音字（划不划算 → 華不華算）。
- 在「完整複製」模式（`prompt_wav_path`＋`prompt_text`＋`reference_wav_path`）下，開頭加的風格描述（例：「(台灣口音的普通話…)」）會被念出來，不要加。
- 參數：`cfg_value=2.0`、`inference_timesteps=10`；每段做 2 版以上（種子 1234+k），讓使用者挑最像自己的。

## 驗收

- 用語音辨識（桌機用 SenseVoiceSmall）比對每一版：語言要是普通話、沒有漏句或重複。辨識出的同音字差異不算錯，專有名詞與縮寫要請使用者聽過確認。
- 三聲連讀造成的變調（例：「果」聽起來像「國」）是正常念法，換同音字也改不掉，交給使用者決定。

## 進剪輯

- 每段去頭尾靜音、調到 −22 LUFS，再套壓縮與限制（與暫時語音相同的 `acompressor…alimiter`），做成 `N01_comp.wav`…。青森的腳本：專案 `tools/aomori-2026/voice_prep.py`（讀 `manifest.csv` 的 `pick`）。
- 真人語速通常比 edge-tts 快：青森 15 段從 160 秒變 126 秒，片長從 4:06 變 3:47。畫面長度要由語音長度算出（產生器重跑），不要手動對。
- 換聲音後重量真峰值：峰值常出在旁白疊配樂的地方，旁白 gain 調到 0.9 即可。
