"""Build from TEST v21. The private ROM is supplied locally."""
from pathlib import Path
import hashlib,struct,runpy,json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
work=root.parent
src=next((work/'eco_flight_v21').glob('*.bin'))
old=src.read_bytes()
assert hashlib.sha256(old).hexdigest()=='39ca6d55c1143ec88b9be63b643082db59b2d684b416b2e07dddd819132d710f'
rom=bytearray(old)
w=lambda p:struct.unpack_from('>H',rom,p)[0]
u=lambda p:struct.unpack_from('>I',rom,p)[0]
def put(p,fmt,*v):struct.pack_into('>'+fmt,rom,p,*v)
def free(p,data):
    assert rom[p:p+len(data)]==b'\xff'*len(data)
    rom[p:p+len(data)]=data

# Keep low priority and roof priority, remove the fixed facing flag.
assert u(0x2b0580)==0x2f2940
for p in (0x2f2980,0x2f298c):
    assert w(p)&0x400
    put(p,'H',w(p)&~0x400)
# Narrow the requested banks before native release/allocation. The last
# pixel of the western platform is at 2591, Ice Station ends at 2567.
# Leave a 128 px prefetch margin before the platform returns to view.
site=0x402e6
assert rom[site:site+10].hex()=='227c00ff12e482a90050'
code=rom[site:site+10]+bytes.fromhex(
    '0c79000900ff139e 662c' # campaign 10 only
    '0c79040000ff1386 6422' # western corridor only
    '0c790aa000ff1384 6508' # camera y >= 2720
    '0281fffddfff 4e75'    # clear bits 13 and 17
    '0c79020000ff1386 6406' # western half of corridor
    '0281fffeffff 4e75')   # exchange grid for Ice Station and platform
free(0x390000,code)
put(site,'HIHH',0x4eb9,0x390000,0x4e71,0x4e71)

# Pad (8,6) has a reversed copy of the snow edge at (8,3).
assert w(0x10fa2c)==0x3831
put(0x10fa2c,'H',0x2032)
# Both towers reuse this tile at the foot of the wall. Keep the second
# occurrence intact, including the irregular bottom of the shadow.
unpack=runpy.run_path(str(work/'eco_flight_v9/water.py'))['unpack_tiles']
def corrected(tile):
    data=bytearray(tile)
    for i in range(4):data[4*i]=data[4*i+1]
    return data
k=0x7b7a6
raw=unpack(old,u(k+42),w(k+34))
assert len(raw)==116*32 and w(0x1130c6)==66
raw.extend(corrected(raw[66*32:67*32]))
free(0x391000,raw)
put(k+34,'HHII',len(raw),2,len(raw),0x391000)
put(0x1130c6,'H',116)
p=0x2c031a
assert w(p)==0xe05f
inuse={w(u(g+22)+2*i)&2047 for g in (0x2c0000,0x2c0400) for i in range(w(g)*w(g+2))}
idx=min(set(range(160))-inuse)
put(p,'H',0xe000|idx)
pos=0x2c1000+32*idx
rom[pos:pos+32]=corrected(rom[0x2c1000+95*32:0x2c1000+96*32])
exec(compile((root/'animation.py').read_text(),'animation.py','exec'))
exec(compile((root/'cards.py').read_text(),'cards.py','exec'))
runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v22.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps(dict(sha256=hashlib.sha256(rom).hexdigest(),tower_slot=idx),indent=2))
