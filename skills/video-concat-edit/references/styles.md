# 風格方向

這是一份可以挑、可以混的方向清單，不是規定。每支片的風格由題材、平台、配樂和使用者的喜好決定；使用者有給參考片或明確偏好時，以那個為準。沒有頭緒時從這裡挑兩三個方向，各做幾秒樣片或幾張靜態影格給使用者選，再做整支。

表中的 id 都在 `effects.md`，數值是起點，套上後抽格看再調。

| 方向 | 感覺 | 節奏與剪接 | 字卡 | 色調與特效 | 轉場 |
| --- | --- | --- | --- | --- | --- |
| 克制電影感 | 安靜、有質感、留白 | 慢歌每鏡 1–2 拍，大景 3–4 拍，鏡頭運動慢 | 小字襯線體、白色、置中或中下，淡入淡出 | `window-seat`、`film`、`teal-orange`（低強度），輕微 `fade` 與暗角 | 多數硬切，換段落用 `dissolve`、`fade-white` |
| 活力快剪 | 熱鬧、有衝勁 | 每鏡半拍到 1 拍，重拍上剪，穿插 `speed` 0.5 的慢動作再回正常速 | 粗體大字、高彩度或黃白配色，`pop`、`drop` 進場，重點字用 `words` 放大變色 | `vivid`、`contrast-pop`，重拍加 `beat-shake` 或 `impact` | `whip-pan`、`zoom-transition`、`push` |
| 復古底片 | 懷舊、溫暖、顆粒感 | 中等節奏，可留一點鏡頭晃動 | 打字機體或手寫體、米白色，可加日期戳 | `super-8`、`retro-70s`、`vintage`、`instant-print`，加 `film-grain`、`halation`、`falling-dust` | `film-burn`、`light-leak-transition`、`dissolve` |
| VHS／千禧年 | 家用錄影帶、Y2K | 跳剪、定格、倒帶感 | 等寬字或點陣字，螢光色，左上角時間碼 | `vhs`、`chromatic-aberration`、`point-and-shoot`，可加 `pixelate` 片段 | `glitch-transition`、`rgb-split-wipe`、硬切 |
| 賽博霓虹 | 夜景、科技、冷豔 | 中快節奏，配電子樂的重拍 | 細體無襯線或等寬字，青色與洋紅 | `cyberpunk`、`neon`、`city-lights`、`after-hours`，加 `glow`、`bloom-pulse` | `glitch-warp`、`zoom-blur-transition` |
| 黑白紀實 | 嚴肅、人文、時間感 | 慢，鏡頭長一點，讓畫面說話 | 小字無襯線或襯線，純白，位置固定 | `noir`、`silver`、`high-contrast-mono`，輕微顆粒 | 硬切、`fade-black` |
| 清新日常 | 明亮、輕鬆、生活感 | 中等節奏，跟著人物動作剪 | 圓體或手寫體，白色或粉彩，`rise`、`float` | `fresh`、`soft-light`、`linen`、`golden-hour`、`clean` | `dissolve`、`slide`、硬切 |
| 夢幻柔焦 | 朦朧、浪漫、回憶 | 慢，多用慢動作與疊化 | 細體襯線、淡色、字距拉開 | `dreamy`、`pink-fuzz`、`mint-haze`，加 `glow`、`corona`，可用 `gaussian-blur` 關鍵影格由糊到清 | `blur-dissolve`、`light-leak-flash` |
| 風景明信片 | 色彩飽滿、開闊 | 中慢，大景為主，空拍或橫移 | 地名大字加小字說明，白色、粗細對比 | `landscape-pop`、`cloudless-sky`、`autumn`、`winter-cool`、`tropical` 依季節選 | `dissolve`、`linear-wipe`、`push` |
| 極簡資訊 | 乾淨、理性、說明用 | 依旁白或資訊量剪，不追拍點 | 無襯線體、深色字配淺底或反過來，位置對齊格線 | `clean`、`natural` 或不調色；不加特效 | 硬切、`fade-black`、`slide` |
| 美食特寫 | 溫暖、可口、近距離 | 中等，特寫與動作（倒、切、夾）為主，可用慢動作 | 手寫體或圓體，暖白色 | `delicious`、`warm`、`golden-hour`，輕微 `vignette` | 硬切、`zoom-transition` |
| 人物特寫 | 柔和、膚色好看 | 跟著表情與動作，鏡頭略長 | 細體，放在人物視線的另一側 | `natural`、`luminous`、`blush`、`rosy`，避免強對比濾鏡 | `dissolve`、硬切 |

## 怎麼選

- 先看素材：夜景多就往賽博霓虹或黑白，逆光暖色多就往復古底片或夢幻，雜亂晃動的手持素材適合快剪而不是慢節奏。
- 再看配樂：鼓點清楚的適合快剪與重拍特效；鋼琴、弦樂、環境音樂適合克制或夢幻。
- 同一支片可以分段換方向（例如回憶段用復古、現在段用清新），用轉場或字卡交代切換。
- 特效是為內容服務的：每加一種，抽格確認畫面主體還看得清楚、字卡還讀得出來。
- 使用者說「太花」「太素」「太像範本」時，調的是強度與數量，不一定要整個換方向：先把特效層的 `opacity` 或參數減半（或加倍）再給他看。

## 把方向寫進規格

- 整支片的基調：`look`（一個濾鏡蓋全片）或 `layers`（多層、可分段）。
- 個別鏡頭：`effects`、`speed`、`motion`、`transition`。
- 字卡：`style`（字型、字級、顏色）、`motion`（進出場與循環）、`words`（重點字）。
- 節奏：`grid` 的 `bpm` 與每顆鏡頭的 `beats`。
