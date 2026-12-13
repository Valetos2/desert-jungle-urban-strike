"""python tower_palette.py Campaign08_tower.png TEST_v20.bin private.html
Use the original indexed PNG from the v17 export. Never commit the result.
"""
import base64
import hashlib
import json
import struct
import sys
from pathlib import Path
from PIL import Image

png, rom, output = map(Path, sys.argv[1:])
data = rom.read_bytes()
if hashlib.sha256(data).hexdigest() != '630bd65377d2ed8c03f89c390e1818d0a0809f999a764ffd29f67867119b0c51':
    raise ValueError('Expected test v20')
im = Image.open(png)
assert im.mode == 'P' and im.size == (128, 160) and im.info['transparency'] == 0
assert set(im.tobytes()) == {0,17,18,19,20,21,22,30,31}
pal = im.getpalette()
profile = dict(name='Jungle Strike · Башня 08 → 10', label='Eco Threat · TEST v20',
               w=im.width, h=im.height, clear=[0],
               pixels=base64.b64encode(im.tobytes()).decode(),
               colors=[pal[i:i+3] for i in range(0,len(pal),3)],
               words=struct.unpack_from('>64H', data, 0x210400),
               bans={'1F':'анимация волн','3E':'резерв, цвет в игре требует проверки',
                     '3F':'резерв, цвет в игре требует проверки'},
               initial={17:14,18:2,19:11,20:12,21:13,22:15,30:10,31:8})
template = Path(__file__).with_name('palette.html').read_text(encoding='utf8')
output.write_text(template.replace('/*PROFILE*/null',json.dumps(profile)),encoding='utf8')
