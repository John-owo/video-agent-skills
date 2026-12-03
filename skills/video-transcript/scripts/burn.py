r"""Burn an .ass/.srt subtitle file into a video (re-encodes the picture, copies the audio).

usage: py burn.py VIDEO SUBS.ass OUT.mp4 [--crf 18]

Runs ffmpeg from the subtitle's folder so Windows drive letters and non-ASCII paths do not break the
`subtitles=` filter. Use the .ass from transcribe.py for the house style; an .srt gets libass defaults.
"""
import os, subprocess, sys
a = sys.argv[1:]
video, subs, out = (os.path.abspath(p) for p in a[:3])
crf = a[a.index('--crf') + 1] if '--crf' in a else '18'
r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f'subtitles={os.path.basename(subs)}',
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-pix_fmt', 'yuv420p', '-c:a', 'copy',
                    '-movflags', '+faststart', out], cwd=os.path.dirname(subs))
sys.exit(r.returncode)
