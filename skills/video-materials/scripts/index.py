"""EXIF/metadata index of everything under <root>/source -> <root>/index/media-exif.csv (read-only on source).
usage: py index.py D:/video-agent/<slug>"""
import os, subprocess, sys
R = sys.argv[1].replace(chr(92), '/').rstrip('/')
os.makedirs(R + '/index', exist_ok=True)
TAGS = ['Directory', 'FileName', 'FileSize', 'MIMEType', 'DateTimeOriginal', 'CreateDate', 'GPSLatitude', 'GPSLongitude',
        'ImageWidth', 'ImageHeight', 'Orientation', 'Rotation', 'Duration', 'VideoFrameRate', 'CompressorID', 'BitDepth',
        'ColorPrimaries', 'TransferCharacteristics', 'Model']
# -n: numeric values (Duration in seconds, decimal GPS); cwd=source so Directory is ./<folder>
p = subprocess.run(['exiftool', '-csv', '-r', '-n', '-charset', 'filename=utf8'] + ['-' + t for t in TAGS] + ['.'],
                   cwd=R + '/source', capture_output=True)
open(R + '/index/media-exif.csv', 'wb').write(p.stdout)
open(R + '/index/exif-errors.txt', 'wb').write(p.stderr)
print('rows', max(0, p.stdout.count(b'\n') - 1), '| stderr:', p.stderr.decode('utf-8', 'replace').strip()[-300:])
