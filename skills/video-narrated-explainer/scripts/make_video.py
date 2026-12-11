r"""旁白驅動的說明影片組裝：旁白 → TTS → 時間軸 → 動畫字卡與實拍 → 字幕 → 成片。

用法（用 miniconda 的 Python：需要 Pillow、edge-tts；另需 ffmpeg、Chrome、npx）：
    C:\Users\wu970\miniconda3\python.exe make_video.py <影片專案資料夾>            # 完整重出
    C:\Users\wu970\miniconda3\python.exe make_video.py <影片專案資料夾> --no-cards # 角標沒改時跳過重新截圖

專案資料夾內：script/narration.json（旁白）、timeline.json（畫面）、motion/*.html（HyperFrames 動畫字卡）、
cards/*.html（角標與疊字，ov- 開頭的輸出透明底 PNG）、footage/（實拍，檔名以鏡頭編號開頭）、
voiceover/（真人旁白，選用，檔名 S1_00.wav 這類）。
輸出在 build/：<output>.mp4、subs.srt、subs.ass、timeline-report.md。
"""
import asyncio
import hashlib
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_args = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = Path(_args[0]).resolve() if _args else Path.cwd()
OUT_NAME = ROOT.name + ".mp4"  # main() 會依 narration.json 的 output 覆寫
B = ROOT / "build"
W, H, FPS, SR = 1920, 1080, 30, 48000
FF = shutil.which("ffmpeg") or sys.exit("找不到 ffmpeg")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FONT = r"C:\Windows\Fonts\msjhbd.ttc"
FADE = 0.3
# 實拍寬銀幕（2.35:1，上下黑邊）與統一調色：降青、略提對比、輕暗角
WIDE_H = 816
GRADE = ("eq=contrast=1.08:brightness=-0.01:saturation=0.88:gamma=0.97,"
         "colorbalance=rs=0.04:bs=-0.04:rm=0.03:gm=-0.01:bm=-0.03:rh=0.02:bh=-0.02,vignette=PI/5")
MOTION = ROOT / "motion"
NPX = shutil.which("npx")
HF_PKG = "hyperframes@0.8.186"


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"失敗：{' '.join(map(str, args[:6]))} …\n{r.stderr[-2000:]}")
    return r


def ff(args, cwd=None):
    return run([FF, "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], cwd=cwd)


# ---------- 字卡 ----------

def render_cards():
    out = B / "cards"
    out.mkdir(parents=True, exist_ok=True)
    for html in sorted((ROOT / "cards").glob("*.html")):
        args = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                f"--window-size={W},{H}", f"--screenshot={out / (html.stem + '.png')}", html.as_uri()]
        if html.stem.startswith("ov-"):
            args.insert(-1, "--default-background-color=00000000")
        run(args)


def placeholder(shot, desc):
    """沒有實拍素材時的佔位畫面。"""
    p = B / "placeholders" / f"{shot}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", (W, H), "#2a3038")
    d = ImageDraw.Draw(im)
    d.rectangle([60, 60, W - 60, H - 60], outline="#5b6470", width=4)
    d.text((W // 2, 420), f"待補實拍　{shot}", font=ImageFont.truetype(FONT, 96), fill="#e8b48a", anchor="mm")
    d.text((W // 2, 560), desc, font=ImageFont.truetype(FONT, 48), fill="#c9d1da", anchor="mm")
    im.save(p)
    return p


# ---------- 旁白 ----------

async def tts_once(text, voice, rate, out, tries=8):
    """edge-tts 隨機回 NoAudioReceived（YunJhe 約一半機率，與用字無關），重試幾次；成功回傳 True。"""
    import edge_tts
    for k in range(tries):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(str(out))
            if out.stat().st_size > 0:
                return True
        except edge_tts.exceptions.NoAudioReceived:
            pass
        await asyncio.sleep(1 + k)
    return False


async def tts(text, voice, rate, path):
    """先寫暫存檔，成功才改名，避免留下空檔被當成快取。
    長句失敗率較高，整句重試仍失敗時改在標點處拆句分別合成再接起來。"""
    tmp = path.with_suffix(".part")
    if await tts_once(text, voice, rate, tmp):
        tmp.replace(path)
        return
    parts = [p for p in re.split(r"(?<=[，、：；])", text) if p.strip()]
    if len(parts) < 2:
        if await tts_once(text, voice, rate, tmp, tries=12):
            tmp.replace(path)
            return
        sys.exit(f"edge-tts 失敗且無法拆句：{text}")
    pieces = []
    for j, p in enumerate(parts):
        f = path.with_name(f"{path.stem}.{j}.part.mp3")
        if not await tts_once(p, voice, rate, f, tries=10):
            sys.exit(f"edge-tts 拆句後仍失敗：{p}")
        pieces.append(f)
    ins = [a for f in pieces for a in ("-i", f)]
    ff([*ins, "-filter_complex", "".join(f"[{j}:a]" for j in range(len(pieces))) + f"concat=n={len(pieces)}:v=0:a=1",
        "-f", "mp3", tmp])
    tmp.replace(path)
    for f in pieces:
        f.unlink()


def spoken(text, narr):
    """TTS 實際唸的文字：套用 narration.json 的 pronounce（如 18650 → 一八六五零），字幕仍用原文。"""
    for k, v in narr.get("pronounce", {}).items():
        text = text.replace(k, v)
    return text


def narration_clips(narr):
    """每句一個 48 kHz 單聲道 wav；有真人錄音就用真人的。回傳 {seg: [(text, wav, 秒數)]}。"""
    (B / "tts").mkdir(parents=True, exist_ok=True)
    (B / "aud").mkdir(parents=True, exist_ok=True)
    clips = {}
    for seg in narr["segments"]:
        clips[seg["id"]] = []
        for i, text in enumerate(seg["lines"]):
            key = f"{seg['id']}_{i:02d}"
            human = sorted((ROOT / "voiceover").glob(key + ".*")) if (ROOT / "voiceover").exists() else []
            if human:
                src = human[0]
            else:
                say = spoken(text, narr)
                h = hashlib.sha1(f"{narr['voice']}|{narr['rate']}|{say}".encode()).hexdigest()[:12]
                src = B / "tts" / f"{h}.mp3"
                if not src.exists():
                    asyncio.run(tts(say, narr["voice"], narr["rate"], src))
            wav = B / "aud" / f"{key}.wav"
            ff(["-i", src, "-ac", "1", "-ar", SR, "-sample_fmt", "s16", wav])
            with wave.open(str(wav)) as w:
                clips[seg["id"]].append((text, wav, w.getnframes() / SR, bool(human)))
    return clips


# ---------- 時間軸 ----------

def layout(narr, tl, clips):
    """算出每句與每個畫面的起訖時間。"""
    t, lines, visuals = 0.0, [], []
    for seg in narr["segments"]:
        sid = seg["id"]
        seg_start = t
        t += tl["lead_s"]
        starts = []
        for i, (text, wav, dur, human) in enumerate(clips[sid]):
            starts.append(t)
            lines.append({"seg": sid, "i": i, "text": text, "wav": wav, "start": t, "end": t + dur, "human": human})
            t += dur + (narr["gap_s"] if i < len(clips[sid]) - 1 else 0)
        t += tl["tail_s"]
        vs = sorted((v for v in tl["segments"][sid] if not (v.get("optional") and not find_footage(v["shot"]))),
                    key=lambda v: v["at_line"])
        for k, v in enumerate(vs):
            if v["at_line"] >= len(starts):
                sys.exit(f"timeline.json：{sid} 只有 {len(starts)} 句旁白，畫面卻指向第 {v['at_line']} 句（0 起算）")
            v = dict(v, seg=sid, first=k == 0, last=k == len(vs) - 1)
            v["start"] = seg_start if k == 0 else starts[v["at_line"]]
            v["seg_lines"] = starts
            visuals.append(v)
        visuals[-1]["seg_end"] = t
    end = dict(tl["end_card"], seg="END", first=True, last=True, start=t, seg_lines=[])
    t += end["duration"]
    visuals.append(end)
    for k, v in enumerate(visuals):
        v["end"] = visuals[k + 1]["start"] if k + 1 < len(visuals) else t
    return lines, visuals, t


MEDIA = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".png", ".jpg", ".jpeg"}


def find_footage(shot):
    """footage/ 裡以鏡頭編號開頭的影片或圖片；同資料夾的紀錄檔、notes 不算素材。"""
    hits = sorted(p for p in (ROOT / "footage").glob(shot + "_*") if p.suffix.lower() in MEDIA)         if (ROOT / "footage").exists() else []
    return hits[0] if hits else None


def render_motion(name, frames, cues):
    """用 HyperFrames 把 motion/<name>.html 算成剛好 frames 格的影片。

    動畫依 CUES（本段每句旁白的開始秒數，相對本畫面開頭）安排出場；
    依 html、css、長度與 CUES 的雜湊快取，沒改就不重算（換圖檔要手動刪 build/motion）。
    """
    src = (MOTION / f"{name}.html").read_text(encoding="utf-8")
    dur = f"{frames / FPS:.4f}".rstrip("0").rstrip(".")
    html = re.sub(r'data-duration="[\d.]+"', f'data-duration="{dur}"', src)
    html = re.sub(r"const CUES = \[[^\]]*\];", f"const CUES = {json.dumps([round(c, 3) for c in cues])};", html, count=1)
    css = "".join(p.read_text(encoding="utf-8") for p in sorted((MOTION / "assets").glob("*.css")))
    key = hashlib.sha1((html + css).encode()).hexdigest()[:12]
    out = B / "motion" / f"{name}-{key}.mp4"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        gen = MOTION / f"_gen-{name}.html"
        gen.write_text(html, encoding="utf-8")
        run([NPX, "--yes", HF_PKG, "render", MOTION, "-c", gen.name, "-o", out, "--quiet"])
    return out


def render_visual(n, v):
    frames = round(v["end"] * FPS) - round(v["start"] * FPS)
    dur = frames / FPS
    out = B / "clips" / f"{n:03d}.mp4"
    inputs, chain = [], []
    src = find_footage(v["shot"]) if "shot" in v else None
    mot = v.get("motion") or (v.get("fallback_motion") if "shot" in v and not src else None)
    if mot:
        clip = render_motion(mot, frames, [s - v["start"] for s in v["seg_lines"]])
        inputs += ["-i", clip]
        chain.append(f"[0:v]fps={FPS},tpad=stop_mode=clone:stop_duration=5,setsar=1[v0]")
        v["source"] = f"{mot}（動畫）"
    elif src:
        inputs += ["-ss", v.get("in", 0), "-i", src]
        if v.get("wide"):
            # crop_y：寬銀幕取景的上緣（縮到 1920 寬之後的座標），預設置中
            y = v.get("crop_y", f"(ih-{WIDE_H})/2")
            fit = f"scale={W}:-2,crop={W}:{WIDE_H}:0:{y},{GRADE},pad={W}:{H}:0:({H}-{WIDE_H})/2:black"
        else:
            fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        chain.append(f"[0:v]{fit},fps={FPS},tpad=stop_mode=clone:stop_duration=120,setsar=1[v0]")
        v["source"] = src.name
    else:
        inputs += ["-loop", 1, "-framerate", FPS, "-i", placeholder(v["shot"], v["desc"])]
        chain.append(f"[0:v]scale={W}:{H},setsar=1[v0]")
        v["source"] = "佔位畫面"
    cur, idx = "v0", 1
    for j, (x, y, w, h) in enumerate(v.get("blur", []) if src else []):
        chain.append(f"[{cur}]split[m{j}][c{j}];[c{j}]crop={w}:{h}:{x}:{y},boxblur=24:3[b{j}];"
                     f"[m{j}][b{j}]overlay={x}:{y}[x{j}]")
        cur = f"x{j}"
    # 字卡與動畫自帶角標；實拍、佔位畫面才疊角標
    use_badge = "shot" in v and not mot
    for ov in ([f"ov-badge-{v['badge']}"] if use_badge and v.get("badge") else []) + ([v["overlay"]] if v.get("overlay") else []):
        inputs += ["-loop", 1, "-framerate", FPS, "-i", B / "cards" / f"{ov}.png"]
        chain.append(f"[{cur}][{idx}:v]overlay=0:0[o{idx}]")
        cur, idx = f"o{idx}", idx + 1
    fades = []
    if v["first"]:
        fades.append(f"fade=t=in:st=0:d={FADE}")
    if v["last"]:
        fades.append(f"fade=t=out:st={dur - FADE:.3f}:d={FADE}")
    chain.append(f"[{cur}]{','.join(fades + ['format=yuv420p'])}[out]")
    ff([*inputs, "-filter_complex", ";".join(chain), "-map", "[out]", "-frames:v", frames, "-r", FPS,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", 18, "-an", out])
    return out


# ---------- 字幕與音軌 ----------

SUB_MAX = 26  # 單行字幕上限（全形字寬為 1，半形約 0.55）；50 px 字約 1,300 px，留在畫面下緣一行內


def sub_text(s):
    return s.rstrip("，。；：、")


def width(s):
    return sum(1 if ord(c) > 0x2E7F else 0.55 for c in s)


def split_long(s):
    """沒有標點可切的長句：在最接近中點、且不切斷英數詞的位置切開。"""
    if width(s) <= SUB_MAX:
        return [s]
    mid, best = width(s) / 2, None
    enum = [i for i in range(1, len(s)) if s[i - 1] == "、"]  # 列舉句優先切在頓號後
    if enum:
        i = min(enum, key=lambda i: abs(width(s[:i]) - mid))
        return split_long(s[:i].strip()) + split_long(s[i:].strip())
    for i in range(1, len(s)):
        if s[i - 1].isascii() and s[i].isascii() and s[i - 1] != " " and s[i] != " ":
            continue  # 不切在英數詞中間
        d = abs(width(s[:i]) - mid)
        if best is None or d < best[0]:
            best = (d, i)
    i = best[1]
    return split_long(s[:i].strip()) + split_long(s[i:].strip())


def sub_chunks(text):
    """一句旁白切成單行字幕：只在標點處切（沒有標點的長句才在詞界切），
    取段數最少的切法；段數相同時取各段長度最平均的，避免留下很短的尾段。"""
    clauses = [q for p in re.split(r"(?<=[，。；：])", text) if p for q in split_long(p)]
    n = len(clauses)
    best = [(0, 0.0, [])] + [None] * n  # best[i]：前 i 個子句的 (段數, 長度平方和, 切點)
    for i in range(1, n + 1):
        for k in range(i):
            w = width("".join(clauses[k:i]))
            if w > SUB_MAX or best[k] is None:
                continue
            cand = (best[k][0] + 1, best[k][1] + w * w, best[k][2] + [k])
            if best[i] is None or cand[0] < best[i][0] or (cand[0] == best[i][0] and cand[1] < best[i][1]):
                best[i] = cand
    cuts = best[n][2] + [n]
    return [sub_text("".join(clauses[a:b])) for a, b in zip(cuts, cuts[1:])]


def sub_events(lines):
    """依每段字數比例，把一句的音檔時間分給各段字幕。"""
    ev = []
    for l in lines:
        chunks = sub_chunks(l["text"])
        total = sum(width(c) for c in chunks)
        t = l["start"]
        for k, c in enumerate(chunks):
            d = (l["end"] - l["start"]) * width(c) / total
            end = t + d if k < len(chunks) - 1 else l["end"] + 0.15
            ev.append((t, end, c))
            t += d
    return ev


def fmt(t, sep):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", sep) if sep == "," else f"{h}:{m:02d}:{s:05.2f}"


def write_subs(lines):
    ev = sub_events(lines)
    with open(B / "subs.srt", "w", encoding="utf-8") as f:
        for k, (a, b, c) in enumerate(ev, 1):
            f.write(f"{k}\n{fmt(a, ',')} --> {fmt(b, ',')}\n{c}\n\n")
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, "
            "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
            "Style: Default,Microsoft JhengHei,50,&H00FFFFFF,&H28181C22,&H28181C22,-1,3,12,0,2,160,160,48\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    with open(B / "subs.ass", "w", encoding="utf-8") as f:
        f.write(head)
        for a, b, c in ev:
            f.write(f"Dialogue: 0,{fmt(a, '.')},{fmt(b, '.')},Default,{c}\n")


def write_audio(lines, total):
    buf = bytearray(int(total * SR) * 2)
    for l in lines:
        with wave.open(str(l["wav"])) as w:
            data = w.readframes(w.getnframes())
        o = int(l["start"] * SR) * 2
        buf[o:o + len(data)] = data[:len(buf) - o]
    with wave.open(str(B / "narration.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(buf))


def report(lines, visuals, total):
    out = ["# 時間軸報告（make_video.py 產生）", "", f"總長 {total:.1f} s", "",
           "| 起 | 訖 | 段 | 畫面 | 來源 |", "|---|---|---|---|---|"]
    for v in visuals:
        name = v.get("shot") or v.get("motion")
        out.append(f"| {v['start']:.1f} | {v['end']:.1f} | {v['seg']} | {name} | {v['source']} |")
    out += ["", "| 起 | 訖 | 旁白 | 聲音 |", "|---|---|---|---|"]
    out += [f"| {l['start']:.1f} | {l['end']:.1f} | {l['text']} | {'真人' if l['human'] else 'TTS'} |" for l in lines]
    (B / "timeline-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def main():
    global OUT_NAME, GRADE
    B.mkdir(exist_ok=True)
    narr = json.loads((ROOT / "script/narration.json").read_text(encoding="utf-8"))
    tl = json.loads((ROOT / "timeline.json").read_text(encoding="utf-8"))
    OUT_NAME = narr.get("output", OUT_NAME)
    GRADE = tl.get("grade", GRADE)
    if "--no-cards" not in sys.argv:
        render_cards()
    clips = narration_clips(narr)
    lines, visuals, total = layout(narr, tl, clips)
    shutil.rmtree(B / "clips", ignore_errors=True)
    (B / "clips").mkdir()
    parts = [render_visual(n, v) for n, v in enumerate(visuals)]
    (B / "clips/list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    ff(["-f", "concat", "-safe", 0, "-i", "list.txt", "-c", "copy", "../video-only.mp4"], cwd=B / "clips")
    write_audio(lines, total)
    write_subs(lines)
    ff(["-i", "video-only.mp4", "-i", "narration.wav", "-vf", "subtitles=subs.ass", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", 19, "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", SR, "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", OUT_NAME], cwd=B)
    report(lines, visuals, total)
    print(f"完成：{B / OUT_NAME}，{total:.1f} s，{len(visuals)} 個畫面，{len(lines)} 句旁白")


if __name__ == "__main__":
    main()
