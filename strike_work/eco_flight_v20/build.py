"""Fix Eco Threat's objective marker and restore small warm palette details."""
from pathlib import Path
import csv
import hashlib
import json
import runpy
import struct
import tempfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent
work = root.parent
dos = work/'dos/unpacked/jungle'
rom = bytearray(next((work/'eco_flight_v19').glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest() == '7d700d65fe6e442e315136e63fe9f1287f6291c7a4e94cf027c2e8337777dc3c'
w = lambda p: struct.unpack_from('>H',rom,p)[0]
u = lambda p: struct.unpack_from('>I',rom,p)[0]
def put(p,fmt,*values):
    struct.pack_into('>'+fmt,rom,p,*values)

# Only area markers use their objective counters directly. Dynamic markers
# can survive a debug skip while their corresponding actor is still alive.
assert rom[0x380000:0x380016] == bytes.fromhex('0c40000266084a7900ff10dc6a064ef90027a1b2201f')
put(0x380000,'HI',0x4ef9,0x384000)
# cmpi #2,d0 / beq area2 / cmpi #3,d0 / bne show / tst area3 /
# bra same / tst area2 / bpl hide / show: jmp old / hide: pop d0, rts
blob = bytes.fromhex('0c400002670e0c40000366104a7900ff10de60064a7900ff10dc6a064ef90027a1b2201f4e75')
rom[0x384000:0x384000+len(blob)] = blob

res=runpy.run_path(str(work/'dos/eco_threat_reference.py'))
src=(work/'eco_flight_v16/cards.py').read_text()
exec(src[:src.index('for i in (0,3,4,5):')])
# Draw transparent accents above the existing nine-piece cards, using
# the pause palette's established red/brown slots. Leave the snow in its
# original rows. The last sprite slot can cover up to 16 by 16 pixels.
exec(compile((root/'accents.py').read_text(),'accents.py','exec'))
exec(compile((root/'convoy.py').read_text(),'convoy.py','exec'))

runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v20.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps({'sha256':hashlib.sha256(rom).hexdigest(),'convoy':convoy},indent=2))
