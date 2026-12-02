"""Use one CRAM row on each of the two maritime pause cards."""
from pathlib import Path
import struct
import runpy
import hashlib
import json

import numpy as np

root = Path(__file__).resolve().parent
work = root.parent
rom = bytearray(next((work/'eco_flight_v18').glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest() == '0a13be8807b9397ac64e48c0d3ed8d3936831a9bbe6263b1996740b866df7e82'
# Read the palette definitions used to construct the cards. Work directly
# from the indexed DOS card data so each source color maps only once.
res = runpy.run_path(str(work/'dos/eco_threat_reference.py'))
dos = work/'dos/unpacked/jungle'
definitions = (work/'eco_flight_v16/cards.py').read_text()
exec(definitions.split('for i in (0,3,4,5):')[0])

for card in (3, 5):
    offset = 32 + struct.unpack_from('<I', icons, 60 + 16*(card+1))[0]
    source = np.frombuffer(icons[offset:offset+6336], np.uint8).reshape(72,88)
    row = 1
    distance = ((palette[:,None,:].astype(float)-colors[row,1:])**2).sum(2)
    r,g,b = palette.T.astype(float)
    rr,gg,bb = colors[row,1:].T
    red = (r > 1.6*g) & (r > 1.6*b) & (r > 12)
    distance[red] += ((rr<105)|(gg>.39*rr)|(bb>.39*rr))*250000
    pixels = (1 + distance.argmin(1))[source].astype(np.uint8)
    base = 0x2e0000 + card*0x1000
    data = bytearray()
    for piece in range(9):
        y,x = divmod(piece,3)
        attr = base+204+8*piece
        value = struct.unpack_from('>H',rom,attr)[0]
        struct.pack_into('>H',rom,attr,(value&0x1fff)|(row<<13))
        for tx in range(32*x,min(32*x+32,88),8):
            for ty in range(24*y,24*y+24,8):
                packed = pixels[ty:ty+8,tx:tx+8].ravel()
                data.extend((16*packed[::2]+packed[1::2]).tobytes())
    assert len(data)==3168
    rom[base+320:base+320+len(data)] = data

runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v19.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps({'sha256':hashlib.sha256(rom).hexdigest(),'cards':{'4':1,'6':1}},indent=2))
