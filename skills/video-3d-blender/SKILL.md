---
name: video-3d-blender
description: 用 Blender 以程式產生有真實光影的 3D 動畫鏡頭：立體標題、金屬與玻璃材質、反射與倒影、景深、鏡頭環繞、產品或電路板模型展示，輸出 mp4 剪進其他影片。Use when the user says「3D 動畫」「立體字片頭」「光影效果」「產品旋轉展示」「把模型做成動畫」「用 Blender」「更有質感的片頭」, or when a shot needs real lighting, reflections or depth of field that HyperFrames, Remotion and Manim cannot give.
---

# video-3d-blender：3D 光影鏡頭

Blender 5.3 裝在 `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`，以背景模式執行 Python 腳本，不開視窗。算圖用 Cycles（光線追蹤）加 GPU。

2D 的字卡、圖表、流程圖不要用這個：HyperFrames 幾秒就算完，Blender 一格要十秒。只在需要真實光影、材質或立體鏡頭運動時用，通常是片頭、片尾、產品展示這種幾秒鐘的重點鏡頭。

## 做法

1. 複製 `scripts/title_scene.py` 成這顆鏡頭自己的腳本，改「scene」那一段（物件、材質、燈、鏡頭）；「render」那一段保留。
2. **先算一張靜態影格看樣子**（約 20 秒）：

   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P shot.py -- --out D:\video-agent\<代號>\source\generated\shot.mp4 --still 30
   ```

   打開輸出的 png 實際看：構圖有沒有裁到、字讀不讀得出來、亮度與顏色。給使用者看過風格再算整段。
3. 算整段（去掉 `--still`）。影格先存成 PNG 序列（`<out>_frames\`），再由 ffmpeg 編成 mp4。中途失敗時已算好的影格還在。
4. 跑 `video-qc` 的 `qc.py --silent`，抽格看起點、中段、終點。

範本的參數：`--text`、`--sub`、`--text-size`、`--seconds`、`--fps`、`--size 1920x1080`（直式用 `1080x1920`，同時要調鏡頭距離）、`--samples`、`--accent <十六進位色>`、`--font`。

## 算圖時間

參考值：RTX 4050 Laptop（6 GB，OptiX）、1920×1080、48 取樣加降噪，約 8.7 秒一格，所以 5 秒 30 fps 的鏡頭約 22 分鐘。

- 超過 2 分鐘的算圖用背景執行，不要讓工作階段卡住等。
- 要省時間：降 `--samples`（降噪開著時 32 通常夠）、先用 `--size 1280x720` 看動態、縮短秒數、或改 24 fps。
- 6 GB 顯示記憶體放不下很重的場景（高解析貼圖、大量幾何）；爆記憶體時 Cycles 會退回 CPU 或失敗。

### 在另一台電腦或 AMD 顯示卡上算

範本的裝置選擇順序是 OptiX → CUDA → HIP → oneAPI，所以在 AMD 顯示卡的電腦上會自動用 HIP。要在另一台比較快的電腦上算：在那台裝同版 Blender 與 ffmpeg，把腳本和用到的字型、模型複製過去執行，成片再搬回 `<工作根目錄>\<代號>\source\generated\`。AMD 的光追加速（HIP-RT）在 Blender 偏好設定裡另外開。

## 寫場景時的重點

- **中文字要載入字型檔**：`bpy.data.fonts.load(r"C:\Windows\Fonts\msjhbd.ttc")`，否則是方塊。
- **字的大小先用靜態影格確認**：六個中文字在字級 0.6 時剛好完整入鏡，字級 1.0 會左右被裁。字數不同就要調 `--text-size` 或鏡頭距離。
- 燈用面光源（主光、補光、背後的輪廓光），不要只靠環境光；地面粗糙度低一點就有倒影。
- 鏡頭與物件的移動用線性插值做等速運動，看起來像刻意的運鏡；預設的緩入緩出會像投影片。
- Blender 4.4 之後動畫曲線改放在 action 的 layers／strips／channelbags 裡，`action.fcurves` 可能不存在；範本已處理兩種寫法。
- 色彩轉換用 AgX，輸出 `yuv420p`，和其他流程一致。
- 要放產品模型：KiCad 可匯出電路板的 STEP／VRML／glTF，Blender 用 `bpy.ops.import_scene.gltf` 或 `bpy.ops.wm.obj_import` 匯入後打燈、做轉盤動畫。匯入後先確認比例與材質。
