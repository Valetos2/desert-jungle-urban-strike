"""Rebuild TEST24 from the private v23 BIN and unpacked DOS resources."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,runpy,struct,hashlib
root=Path(__file__).resolve().parent
work=root.parent
prev=work/'eco_flight_v23'
rom=bytearray(next(prev.glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest()=='1319cbcee889f097c4c439545586dc2025ed13404dc294fafd513f1debaec5d6'
w=lambda p:struct.unpack_from('>H',rom,p)[0]
u=lambda p:struct.unpack_from('>I',rom,p)[0]
def put(p,f,*v):struct.pack_into('>'+f,rom,p,*v)
v23=(prev/'build.py').read_text()
exec(v23[v23.index('def pack'):v23.index('# Restore the earth')])
# The pad at #42 is registered by the init routine instead of its sector.
# Include it when filtering the bank requests.
banks=v23[v23.index('# Bound the iceberg'):v23.index("runpy.run_path(str(work/'eco_flight_v4")]
banks=banks.replace('boxes=set()', '''boxes=set()
    if bank==18:
        a=0x2503e8
        assert w(u(a)+4)==72
        t,l,b,r=[8*w(a+i) for i in (4,6,8,10)]
        boxes.add((l-368,r+48,t-272,b+48))''').replace('else 5)','else 6)')
exec(banks)
# The fuel photo's right-hand grass patch was classified as solid metal.
# Copy matching snow pixels from the same background in the armor card.
def restore_snow():
    frame=0x2f40a0
    # Recreate the same background as the original snow conversion.
    helper=(work/'eco_flight_v16/supplies.py').read_text()
    source=(work/'eco_flight_v16/build.py').read_text()
    ctx=dict(w=w,u=u,work=work,rom=rom,np=np,runpy=runpy)
    exec(helper[helper.index('def snow_sample'):helper.index('def native_photos')],ctx)
    exec(source[source.index('def img('):source.index('# The null')],ctx)
    src=(work/'eco_flight_v16/cards.py').read_text()
    exec(src[src.index('rows=np.array'):src.index('for i in (0,3,4,5):')],ctx)
    ctx['snow']=ctx['snow_sample']()
    old=(work/'eco_flight_v22/cards.py').read_text()
    exec(old[old.index('gray=np.array'):old.index('def write_card')],ctx)
    y,x=np.indices((72,88))
    mask=(x>=56)&(x<74)&(y>=23)&(y<38)
    mask|=(x>=60)&(x<74)&(y>=38)&(y<45)
    card(frame,mask,ctx['background'])
restore_snow()
# Reuse the approved v23 offline conversion including its phase and DAC.
def ice():
    src=runpy.run_path(str(work/'dos/color_experiment/preview.py'))
    sprite=src['sprite'];sprite.__globals__['RES']=Path(sys.argv[1])
    preview=(prev/'ice_preview.py').read_text()
    ctx=dict(src=src,sprite=sprite,w=w,rom=rom,np=np)
    exec(preview[preview.index('pal='):preview.index('sheet=')],ctx)
    formula=preview[preview.index('    a,p=sprite'):preview.index('    diff=')]
    tiles=[bytes(32)];lookup={tiles[0]:0}
    for i in range(3):
        ctx['i']=i
        exec('if True:\n'+formula,ctx)
        img=np.where(ctx['a'],ctx['bayer'],0)
        g=0x293000+i*768
        assert img.shape==(8*w(g+2),8*w(g))
        for j in range(w(g)*w(g+2)):
            y,x=divmod(j,w(g));t=pack(img[8*y:8*y+8,8*x:8*x+8])
            if t not in lookup:lookup[t]=len(tiles);tiles.append(t)
            put(g+64+2*j,'H',lookup[t])
    data=b''.join(tiles)
    assert len(data)<0x4000
    put(0x293a22,'HHII',len(data),2,len(data),0x294000)
    rom[0x294000:0x294000+len(data)]=data
    return len(tiles)
count=ice()
# $4333c reads +4 for WRAM. $4315a stores four words per part.
buffers={}
# Preserve donor flags at +14. The bounds actually start at +16.
for i in range(2):put(0x3b0000+i*128+14,'H4h',0x1000,-42,-19,42,19)
put(0x2dd130,'III',0x149fce,0x14947c,0)
for g in [0x3a0000+i*0x4000 for i in range(4)]+[p+128 for p in (0x2a2000,0x2b9000,*[0x2e0000+i*4096 for i in (0,3,4,5,6,7)],*[0x2f4000+i*0x1800 for i in range(4)])]:
    assert w(g+4)==8 and w(g+8)==0
    size=8*(1+w(u(g+14)+18))
    put(g+4,'H',size)
    buffers[hex(g)]=size
# Reserve the wide pad early in the western corridor. Release distant
# grid and cabin banks until the camera approaches their visible bounds.
code=bytes.fromhex(
    '4eb9003b4000 0c79000900ff139e 6646 0c79040000ff1386 643c '
    '0c790a7800ff1384 6432 0281fffeffff '
    '0c790a5000ff1384 6406 0281ffefffff '
    '0c79086000ff1384 6512 0c79029800ff1386 6408 008100020000 4e71 4e75')
code=bytearray(code)
for i in [14,24,34]:code[i+1]=len(code)-4-i
rom[0x3b4500:0x3b4500+len(code)]=code
put(0x402e8,'I',0x3b4500)
# Bank decisions now also depend on camera position within one sector.
# On the no-transition path recheck every eight ticks, without rebuilding sectors.
assert rom[0x3d4b2:0x3d4b8].hex()=='4a406700002a'
# Preserve the tested condition when popping D0.
code=bytes.fromhex('4a40 6706 4ef90003d4b8 0c79000900ff139e 6616 3f00 303900ff128a 02400007 6606 4eb9000402c0 301f 4ef90003d4e0')

rom[0x3b4600:0x3b4600+len(code)]=code
put(0x3d4b2,'HI',0x4ef9,0x3b4600)
runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v24.bin').write_bytes(rom)
report=json.loads((prev/'build_report.json').read_text())
report.update(sha256=hashlib.sha256(rom).hexdigest(),ice_tiles=count,buffers=buffers)
for k in ('ips_bytes','ips_sha256','ips_roundtrip'):report.pop(k)
(root/'build_report.json').write_text(json.dumps(report,indent=2))
