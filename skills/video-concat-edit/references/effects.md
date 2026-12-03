# Concat 特效目錄（v0.2.12）

由 `effects_list` 產生。新版 Concat 可能增減，執行 `py scripts/cc.py effects_list` 之外，也可以在腳本裡呼叫 `c('effects_list')` 取得最新清單與參數範圍。

怎麼用在 `build.py` 的規格裡：

| 要做的事 | 寫法 |
| --- | --- |
| 某顆鏡頭套風格或特效 | `"effects": [{"id": "concat.teal-orange"}, {"id": "concat.film-grain", "params": {"amount": 12}}]`，依序套用，接在 `grade` 之後 |
| 特效參數隨時間變化 | 同上再加 `"keys": {"amount": [{"at": 0, "value": 0}, {"at": 1, "value": 30}]}`（`at` 是鏡頭內 0–1） |
| 整支片或某一段套一層 | `"layers": [{"effectId": "concat.vignette", "start": 0, "end": "@end", "opacity": 0.8}]` |
| 進入某顆鏡頭的轉場 | `"transition": ["whip-pan", 0.4]` 或帶參數 `["glitch-transition", 0.5, {"amount": 0.6}]`；id 可省略 `concat.` |
| 慢動作、快轉 | `"speed": 0.5`（0.0625–16）。鏡頭在時間軸上的長度不變，用掉的素材長度是 `dur × speed` |
| 橫片放進直式畫面 | `"framing": "fit", "background": {"kind": "blur", "amount": 0.7}` |
| 鏡頭或字卡的進出場與循環動態 | `"motion": {"in": {"kind": "pop", "seconds": 0.4}, "out": {"kind": "slide-down", "seconds": 0.3}, "loop": {"kind": "float", "seconds": 2, "amount": 0.5}}` |
| 字卡裡某幾個字變色放大 | `"words": [{"start": 5, "end": 9, "patch": {"color": "#ffd400", "fontScale": 1.3}}]`（字元位置，`end` 不含） |
| 疊圖、子母畫面、漏光或灰塵素材 | `"overlays": [{"file": "…", "start": 0, "end": "@end", "blend": "screen", "opacity": 0.6}]`；黑底素材可加 `"effects": [{"id": "concat.remove-black"}]` |
| 聲音效果 | 鏡頭 `"audioEffects"`、配樂或人聲 `"effects"`：`[{"id": "concat.radio"}]` |
| 其他 `clip_update` 欄位 | `"patch": {"flipH": true, "opacity": 0.8, "crop": {…}}` 原樣傳入 |

動態名稱：進出場 `fade`、`slide-left`、`slide-right`、`slide-up`、`slide-down`、`zoom-in`、`zoom-out`、`pop`、`drop`、`rise`、`spin`、`flip`、`swing`、`squash`；循環 `pulse`、`heartbeat`、`float`、`wiggle`、`sway`、`jitter`、`spin`、`flicker`、`breathe`。

用量的參考：`film-grain` 的 `amount` 到 40 已經非常粗，一般 8–15；轉場長度 0.3–0.6 秒；同一支片的轉場種類控制在兩三種以內，除非風格本身就是混搭。套了風格濾鏡的鏡頭先抽格看膚色與高光再決定強度。

## 手動調色 `concat.adjust`

`grades` 裡的參數就是這個：`temperature` 2000–11000（預設 6500）、`tint` -100–100（預設 0）、`saturation` -100–100（預設 0）、`exposure` -3–3（預設 0）、`brightness` -100–100（預設 0）、`contrast` -100–100（預設 0）、`highlights` -100–100（預設 0）、`shadows` -100–100（預設 0）、`whites` -100–100（預設 0）、`blacks` -100–100（預設 0）、`sharpen` 0–100（預設 0）、`fade` 0–100（預設 0）、`vignette` 0–100（預設 0）、`lift`、`gamma`、`gain`、`luma`、`red`、`green`、`blue`

## 風格濾鏡（looks）

整體色調。可以放在單顆鏡頭的 `effects`，或用 `layers`／`look` 蓋在整段上（`opacity` 控制強度）。

| 類別 | id | 作用 | 參數 |
| --- | --- | --- | --- |
| Black & White | `concat.high-contrast-mono` | Black and white pushed hard: deep blacks, bright whites, nothing in between. | — |
| Black & White | `concat.silver` | A cool, soft black and white with the shadows lifted, like a silver print. | — |
| Cinematic | `concat.after-hours` | Deep blacks, a cool cast over everything but the lamps, colour low, a little grain. Late-night desk and monologue footage. | `depth` 0–100（預設 60）、`grain` 0–100（預設 25） |
| Cinematic | `concat.bleach-bypass` | The silver-retention film process: colour washed out, contrast pushed hard. | — |
| Cinematic | `concat.cool-blue` | Blue in the shadows and midtones, highlights and skin left neutral, contrast up. Cities at dusk. | `chill` 0–100（預設 60）、`contrast` 0–100（預設 30） |
| Cinematic | `concat.cyberpunk` | Magenta into the shadows, cyan into the light, pushed hard and neon-bright. | — |
| Cinematic | `concat.film` | A film curve with a real toe and shoulder, warm halation around the lights, and grain that moves. Print stock, not a filter. | `grain` 0–100（預設 40）、`warmth` 0–100（預設 50） |
| Cinematic | `concat.indie` | Muted and green-teal through the midtones, a gentle film curve, warmth only where a face is. The quiet grade of an indie film. | `amount` 0–100（預設 60） |
| Cinematic | `concat.moody` | Blacks crushed by a film toe, colour drained, bronze through the middle, cool in the shadows, the corners closing in. | `depth` 0–100（預設 60）、`warmth` 0–100（預設 50） |
| Cinematic | `concat.night` | Low light opened up: shadows lifted with the noise softened before it rises, whites held, the blue of the night kept. | `lift` 0–100（預設 60）、`clarity` 0–100（預設 40） |
| Cinematic | `concat.noir` | Desaturated and heavy, with a cold cast into the shadows and the corners dimmed. | — |
| Cinematic | `concat.sci-fi` | A cool, sterile steel-and-teal grade, saturation held back. | — |
| Cinematic | `concat.teal-orange` | Teal in the shadows, orange in the highlights, skin held as skin, a film curve over it. The blockbuster grade, and the most requested look there is. | `amount` 0–100（預設 70）、`contrast` 0–100（預設 25）、`skin` 0–100（預設 80） |
| Cinematic | `concat.wet-street` | Cool, hazy and drained, with the wet reflections lifted and blooming. Street-level walks at the end of the day. | `haze` 0–100（預設 60）、`chill` 0–100（預設 50） |
| Cinematic | `concat.window-seat` | Soft cinema: blacks lifted, the light blooming warm, shadows a touch cool, skin kept. The look of a story told in a window seat. | `haze` 0–100（預設 50）、`warmth` 0–100（預設 50） |
| Color | `concat.contrast-pop` | Deeper shadows, brighter highlights. | `contrast` 1–2（預設 1.25） |
| Color | `concat.cool` | Shifts the picture towards daylight shade. | `temperature` 7000–11000（預設 8500） |
| Color | `concat.vibrance` | Richer colour where it is muted, without blowing out what is already strong. | `amount` 0.1–2（預設 0.7） |
| Color | `concat.warm` | Shifts the picture towards candlelight. | `temperature` 3000–6000（預設 4600） |
| Everyday | `concat.aquamarine` | Water and sky turned aquamarine and brightened, sand and skin left warm and clean. The beach-day look creators reach for first. | `water` 0–100（預設 60）、`brightness` 0–100（預設 40） |
| Everyday | `concat.clean` | Barely there: neutral, a gentle curve, a touch more colour, and the reds calmed so a face reads even. What a talking head wants. | `amount` 0–100（預設 50） |
| Everyday | `concat.cloudless-sky` | Skies deeper and bluer, foliage cooler and calmer, the rest of the picture and every face untouched. Travel footage. | `sky` 0–100（預設 60）、`greens` 0–100（預設 40） |
| Everyday | `concat.fresh` | Daylight footage made to pop: midtones lifted, colour brought up where it is muted, a breath of mint in the brightest whites, skin left alone. | `pop` 0–100（預設 50）、`brightness` 0–100（預設 40） |
| Everyday | `concat.golden-hour` | Late light: a warm balance that keeps its brightness, orange in the highlights, a whisper of magenta in the shadows, blacks lifted a touch. | `glow` 0–100（預設 50）、`warmth` 3500–6500（預設 4600） |
| Everyday | `concat.linen` | Whitewash's warm twin: the same soft matte with cream in the whites and a little gold in the middle. Interiors and morning light. | `matte` 0–100（預設 60）、`warmth` 0–100（預設 50） |
| Everyday | `concat.soft-light` | A matte: blacks lifted, whites eased down, contrast low, and a soft bloom in the light with cream in it. Airy and flattering. | `lift` 0–100（預設 50）、`warmth` 0–100（預設 40） |
| Everyday | `concat.vivid` | Colour that sings and contrast that bites, with a little edge: the look that reads as a better camera. Skin is held back from the boost. | `colour` 0–100（預設 60）、`punch` 0–100（預設 50） |
| Everyday | `concat.walnut` | The café look: warm brown through the middle, greens muted to olive, contrast eased. Cosy, and kind to wood and skin alike. | `warmth` 0–100（預設 60）、`soften` 0–100（預設 40） |
| Everyday | `concat.whitewash` | Bright and matte: whites soft and cool, blacks lifted well off the floor, colour quiet. The clean minimal look of a white room. | `matte` 0–100（預設 60）、`cool` 0–100（預設 40） |
| Film | `concat.classic-chrome` | Muted highlights and deep, open shadows: the restrained look of a classic colour negative. | — |
| Film | `concat.retro-70s` | A heavy warm fade with a yellowed, sun-bleached cast. | — |
| Film | `concat.super-8` | Faded, warm and grainy: an old home movie run through a projector. | — |
| Food | `concat.delicious` | Warm and saturated, the appetising push every food shot wants. | — |
| Portrait | `concat.blush` | Skin warmed toward peach and softened, shadows lifted so lines ease, contrast low. Portraits and talking heads; it is meant to run at half strength. | `glow` 0–100（預設 50）、`softness` 0–100（預設 40） |
| Portrait | `concat.luminous` | Faces brightened and evened: skin lifted, reds calmed, the balance neutral, the rest of the frame left where it was. | `brighten` 0–100（預設 50）、`even` 0–100（預設 50） |
| Portrait | `concat.natural` | A gentle, true-to-life lift: barely-there warmth, skin left alone. | — |
| Portrait | `concat.rosy` | A soft pink lift into the highlights, flattering and warm. | — |
| Retro | `concat.bronze` | Sepia that keeps its contrast and its highlights, so it reads as old film rather than a brown wash. | `tone` 0–100（預設 80）、`contrast` 0–100（預設 30） |
| Retro | `concat.falling-dust` | A warm fade with dust drifting down through it and a light leak in one corner. The CPU shows the fade and a whisper of noise. | `dust` 0–100（預設 60）、`leak` 0–100（預設 50） |
| Retro | `concat.instant-print` | The instant print: a cream matte, warm highlights, cyan creeping into the shadows, a little softness in the corners. | `fade` 0–100（預設 60）、`warmth` 0–100（預設 50） |
| Retro | `concat.mono` | Black and white through a coloured filter: red darkens skies and lightens skin, green does the reverse. A little grain if you want it. | `colour` -100–100（預設 40）、`contrast` 0–100（預設 40）、`grain` 0–100（預設 0） |
| Retro | `concat.point-and-shoot` | The 2000s point-and-shoot: hard flash, whites blown, colour up, a cool cyan cast, over-sharpened with the sensor's noise. | `flash` 0–100（預設 60）、`noise` 0–100（預設 40） |
| Retro | `concat.vhs` | Colour bleeding sideways, scan lines, softness, tape noise and too much saturation, with the slight vertical smear of a worn head. | `bleed` 0–100（預設 60）、`lines` 0–100（預設 50） |
| Retro | `concat.vintage` | A seventies print: matte blacks and whites, colour faded, greens gone to yellow, a soft vignette. | `age` 0–100（預設 60）、`tint` 0–100（預設 50） |
| Scenery | `concat.autumn` | Greens pulled toward amber, the picture dipped in fall light. | — |
| Scenery | `concat.landscape-pop` | Greens and blues pushed richer, the punch a travel shot wants. | — |
| Scenery | `concat.tropical` | Saturated and bright, the water pushed teal. | — |
| Scenery | `concat.winter-cool` | Desaturated and blue, the blacks lifted to a matte wintry haze. | — |
| Stylised | `concat.city-lights` | Night city: the lights and signs made vivid and blooming, blacks kept deep and cool, faces left clean. Made for the strip. | `lights` 0–100（預設 60）、`depth` 0–100（預設 40） |
| Stylised | `concat.mint-haze` | Soft green through the midtones and whites, colour muted, a light matte. The trend look, gentle enough for a face. | `amount` 0–100（預設 60） |
| Stylised | `concat.neon` | Magenta in the shadows, cyan in the highlights, hard contrast, colour turned up, and the lights themselves blooming. Night streets and signage. | `glow` 0–100（預設 60）、`punch` 0–100（預設 50） |
| Stylised | `concat.pink-fuzz` | Low contrast, pink and lavender in the light, and a soft bloom over it all. The dreamy one. | `haze` 0–100（預設 60）、`blush` 0–100（預設 50） |
| Stylised | `concat.retro-cartoon` | Flat bands of colour with inked edges, like a printed comic. | `levels` 2–8（預設 5）、`ink` 0–100（預設 60） |
| Stylised | `concat.spooky` | Drained colour, a green-cyan cast, a hard toe, and a heavy vignette. For the season. | `dread` 0–100（預設 60） |
| Vibe | `concat.dreamy` | A soft, hazy bloom over lifted pastel blacks. | — |
| Vibe | `concat.vaporwave` | Magenta and cyan pushed hard, a saturated retro-synth cast. | — |

## 畫面特效

模糊、扭曲、晃動、發光、去背等。

| 類別 | id | 作用 | 參數 |
| --- | --- | --- | --- |
| Basic | `concat.sharpen` | Crisper edges. | `amount` 0.2–3（預設 1） |
| Blur | `concat.gaussian-blur` | A soft, even blur. | `radius` 1–50（預設 10） |
| Blur | `concat.motion-blur` | A streak along a line, as if the camera panned. | `length` 2–60（預設 18）、`angle` -90–90（預設 0） |
| Blur | `concat.zoom-blur` | A rush towards a point, as if the lens zoomed during the shot. | `amount` 0–100（預設 25）、`x` 0–100（預設 50）、`y` 0–100（預設 50） |
| Color | `concat.color-wheels` | Lift, gamma and gain: the shadows, midtones and highlights each pushed towards a hue and made brighter or darker. | `lift`、`gamma`、`gain` |
| Color | `concat.contrast` | More or less contrast in stops about middle grey, highlights past white kept and black never crushed. | `amount` -100–100（預設 0） |
| Color | `concat.curves` | The picture's levels bent along curves you draw: luma for brightness alone, then red, green and blue. | `luma`、`red`、`green`、`blue` |
| Color | `concat.exposure` | Brighter or darker by stops of light, as the lens would make it, highlights kept. | `stops` -4–4（預設 0） |
| Color | `concat.saturation` | Richer or greyer colour, about each pixel's own brightness. | `amount` -100–100（預設 0） |
| Color | `concat.white-balance` | The picture as if lit warmer or cooler, and turned towards magenta or green, as the eye adapts to the light. | `temperature` 2000–11000（預設 6500）、`tint` -100–100（預設 0） |
| Cutout | `concat.chroma-key` | Keys out a green or blue screen - found by itself, or the colour picked off the picture - even where it is unevenly lit, cleaning its colour off the edges and the spill off the subject. For a black background, use Remove Black. | `color`、`strength` 50–200（預設 100）、`shadows` 0–90（預設 50）、`balance` 0–100（預設 50）、`clip_black` 0–50（預設 10）、`clip_white` 50–100（預設 85）、`grow` -10–10（預設 0）、`feather` 0–8（預設 0）、`spill` 0–100（預設 100）、`restore` 0–100（預設 100）、`view` 0.0/1.0/2.0 |
| Cutout | `concat.luma-key` | Keys out the dark of the picture - fire, smoke or sparks shot on black - or, inverted, the light. | `threshold` 0–100（預設 10）、`softness` 0–50（預設 10）、`invert` |
| Cutout | `concat.remove-black` | Takes out a black background - fire, sparks, smoke, light leaks or a logo shot on black - keeping its glow as see-through light, with no dark fringe, over whatever is beneath and in an export with transparency. | `threshold` 0–50（預設 4）、`strength` 50–400（預設 100） |
| Distort | `concat.chromatic-aberration` | Red and blue pulled apart towards the edges, the colour fringing of a cheap lens. | `shift` |
| Distort | `concat.fisheye` | The bulge of a very wide lens. | `strength` 5–100（預設 50） |
| Distort | `concat.pixelate` | Big square pixels. | `size` |
| Film | `concat.corona` | A cool blue-white corona gathered off the picture's blown highlights by a golden-angle spiral blur - built from nothing, not a port of the stock halation. | `threshold` 20–95（預設 60）、`radius` 4–60（預設 18）、`amount` 0–100（預設 55）、`cool` 0–100（預設 70） |
| Film | `concat.halation` | The red-orange halo film lays around its blown highlights, where light passes through the emulsion, scatters off the backing and comes back. | `threshold` 20–95（預設 55）、`radius` 4–60（預設 22）、`amount` 0–100（預設 45）、`tint` -100–100（預設 0） |
| Light | `concat.bloom-pulse` | A soft bloom over the highlights that breathes in and out. | `amount` 0–100（預設 50）、`speed` 0.5–5（預設 2） |
| Retro | `concat.halftone` | The picture reduced to a grid of black and white dots. | `size` |
| Shake | `concat.beat-shake` | A hit on every beat at the tempo you set, each knocked a different way, from the moment the clip or layer starts. | `bpm` 40–240（預設 120）、`amount` 0–100（預設 50）、`length` 10–100（預設 60）、`punch` 0–100（預設 30）、`blur` 0–100（預設 50） |
| Shake | `concat.impact` | One hard hit when the clip or layer starts: the frame jolts, punches in and rings out. Drop it on the beat. | `amount` 0–100（預設 60）、`length` 0.1–2（預設 0.45）、`punch` 0–100（預設 40）、`direction` 0.0/1.0/2.0、`blur` 0–100（預設 60） |
| Shake | `concat.prism-shake` | Red, green and blue each shake on their own, so every edge fringes with colour as the frame trembles. | `amount` 0–100（預設 50）、`speed` 0–100（預設 50）、`split` 0–100（預設 60） |
| Shake | `concat.shake` | A camera that will not keep still: a handheld drift, a nervous jitter or a quake, with a turn and a smear of its own. | `style` 0.0/1.0/2.0、`amount` 0–100（預設 50）、`speed` 0–100（預設 50）、`rotation` 0–100（預設 40）、`blur` 0–100（預設 40） |
| Stylize | `concat.film-grain` | Dancing grain, the texture of film stock. | `amount` |
| Stylize | `concat.glow` | A soft bloom around the bright parts of the picture. | `amount` 10–100（預設 45） |
| Stylize | `concat.posterize` | Flat bands of colour, like a screen print. | `levels` |
| Stylize | `concat.vignette` | Darkened corners that draw the eye to the middle. | `strength` 10–100（預設 50） |

## 轉場

寫在「後面那顆鏡頭」的 `transition`。

| 類別 | id | 作用 | 參數 |
| --- | --- | --- | --- |
| Basic | `concat.dissolve` | One shot melts evenly into the next. | — |
| Basic | `concat.fade-black` | The outgoing shot fades down to black, then the incoming one fades up out of it. | — |
| Basic | `concat.fade-white` | The outgoing shot fades up to white, then the incoming one fades down out of it. | — |
| Dissolve | `concat.blur-dissolve` | Both shots go soft towards the cut and the swap happens inside the blur, then the next one comes back into focus. | `strength` 0–100（預設 60） |
| Dissolve | `concat.film-burn` | A warm over-exposed flash burns through the cut. | `heat` 0–100（預設 70） |
| Glitch | `concat.glitch-transition` | The picture breaks into torn bands that jump sideways and flicker between the two shots until the next one holds. | `amount` 0–100（預設 70） |
| Glitch | `concat.glitch-warp` | Chromatic slice tear and digital pixel displacement transition. | `amount` 0–100（預設 75） |
| Glitch | `concat.rgb-split-wipe` | Red, green and blue tear apart through the cut, each switching shots at its own moment, and lock back together. | `spread` 0–100（預設 60） |
| Light | `concat.light-leak-flash` | Organic overexposed film burn flash bridging the cut. | `strength` 0–100（預設 80） |
| Light | `concat.light-leak-transition` | A wash of warm light flares across the frame and the next shot is left behind it as it passes. | `warmth` 0–100（預設 70） |
| Slide | `concat.push` | The next shot shoves the last one out of frame, both moving as one, with a streak of motion blur at full speed. | `direction` 0.0/1.0/2.0/3.0 |
| Slide | `concat.slide` | The next shot glides in over the last one and settles, casting a soft shadow on the shot it covers. | `direction` 0.0/1.0/2.0/3.0 |
| Spin | `concat.cube` | The two shots are neighbouring faces of a box that turns a quarter of the way round, with the turning-away face falling into shade. | — |
| Spin | `concat.spin` | The frame whirls round, blurring as it turns, and the next shot spins out of the turn and comes to rest. | `turns` 0.5–2（預設 1） |
| Spin | `concat.swirl` | Both shots twist round the centre like water down a drain, and the next one untwists out of the whirl. | `twist` 0–100（預設 70） |
| Wipe | `concat.clock-wipe` | A hand sweeps once round the face of the frame from twelve, leaving the next shot behind it. | — |
| Wipe | `concat.iris` | A round opening grows from the centre until the next shot fills the frame. | `softness` 0–100（預設 15） |
| Wipe | `concat.linear-wipe` | A straight line crosses the frame and leaves the next shot behind it. | `direction` 0.0/1.0/2.0/3.0、`softness` 0–100（預設 20） |
| Wipe | `concat.shape-wipe` | The next shot shows through a circle, heart or star that grows from the centre until it covers the frame. | `shape` 0.0/1.0/2.0、`softness` 0–100（預設 15） |
| Wipe | `concat.whip-pan` | The camera whips sideways so fast the frame smears, and lands on the next shot. | `speed` 20–100（預設 80） |
| Zoom | `concat.zoom-blur-transition` | The camera lunges into the last shot in a rush of streaks, and the next one rushes back out to meet it. | `strength` 0–100（預設 70） |
| Zoom | `concat.zoom-transition` | One unbroken push of the camera: into the last shot and on out of it into the next, streaked by the speed. | `direction` 0.0/1.0 |

## 聲音效果

用在 `audioEffects`（保留現場音的鏡頭）或配樂、人聲的 `effects`。

| 類別 | id | 作用 | 參數 |
| --- | --- | --- | --- |
| Clean | `concat.denoise` | Takes the hum and hiss out from under the voice. | `strength` 0–100（預設 50） |
| Clean | `concat.enhance-voice` | Clears the room out of a recording: rumble, hiss, sibilance and uneven level. | `amount` 0–100（預設 60） |
| Clean | `concat.loudness` | Brings the whole clip to one loudness, the way broadcast and the platforms expect. | `target` -30–-12（預設 -23） |
| Space | `concat.cathedral` | Stone and height: reflections that take a while to arrive. | `size` 0–100（預設 55） |
| Space | `concat.echo` | One repeat, fading. | `delay` 0.05–1（預設 0.25）、`decay` 0.1–0.9（預設 0.4） |
| Space | `concat.hall` | A concert hall: long, even reflections. | `size` 0–100（預設 50） |
| Space | `concat.plate` | A studio plate: dense, bright and short. | `size` 0–100（預設 40） |
| Space | `concat.room` | The early reflections of a room. | `size` 0–100（預設 40） |
| Space | `concat.stadium` | Vast stadium echoes and reverberations across a massive arena. | `size` 1–10（預設 6） |
| Space | `concat.underwater` | Submerged beneath the surface with heavy low-pass filtering. | `depth` 1–10（預設 5） |
| Tone | `concat.bass` | More low end. | `gain` 0–12（預設 5） |
| Tone | `concat.bright` | Air and presence: a lift above six kilohertz. | `gain` 0–12（預設 5） |
| Tone | `concat.distorted` | Driven hard and clipped. | `drive` 0–100（預設 50） |
| Tone | `concat.lofi` | A small old speaker: no top end, and a grain to the sound. | `bits` 4–12（預設 8） |
| Tone | `concat.radio` | A small speaker on a long wave: narrow band, a little crunch. | `noise` 0–100（預設 30） |
| Tone | `concat.telephone` | The narrow band of a phone line. | `drive` 0–10（預設 3） |
| Tone | `concat.treble` | More sparkle. | `gain` 0–12（預設 4） |
| Tone | `concat.vinyl` | Warm, vintage turntable character with band-limited sound. | `warmth` 0–10（預設 5） |
| Voice | `concat.chipmunk` | Higher and squeakier. | `pitch` 3–12（預設 7） |
| Voice | `concat.deep` | Lower and fuller. | `pitch` -8–-1（預設 -3）、`body` 0–8（預設 3） |
| Voice | `concat.megaphone` | Harsh, mid-focused projection from a handheld megaphone. | `drive` 1–10（預設 5） |
| Voice | `concat.pitch` | Up or down by semitones, the length untouched. | `semitones` -12–12（預設 0） |
| Voice | `concat.robot` | A metallic, modulated voice. | `depth` 1–10（預設 5） |
| Voice | `concat.sweet` | A brighter, lighter, closer voice. Pitch at 0 follows the amount. | `amount` 0–100（預設 65）、`pitch` 0–8（預設 0） |
| Voice | `concat.whisper` | Airy, breathy tone with attenuated low end and enhanced presence. | `air` 1–10（預設 5） |

## Concat 做不到時

- 元件式的動態圖像（故障字、CRT 掃描線、粒子、圖表、下方資訊條）：`hyperframes-registry` 有現成元件，算成 mp4 後當鏡頭或 `overlays` 疊上。
- 真實光影與立體鏡頭：`video-3d-blender`。
- 倒轉、定格、疊影殘像、逐格抽幀這類時間特效：先用 ffmpeg 做成中間檔放 `cache/fx/`，再當一般鏡頭使用。常用濾鏡：`reverse`（倒轉，整段載入記憶體，只用在短片段）、`tpad=stop_mode=clone:stop_duration=1`（結尾定格）、`tmix=frames=6`（殘像）、`fps=8`（低幀率抽格感）、`minterpolate=fps=120` 後再放慢（補幀慢動作，動作複雜時會糊）。
