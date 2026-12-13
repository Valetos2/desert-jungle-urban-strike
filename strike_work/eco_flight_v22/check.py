"""Genesis Plus GX tests, with v21 Fusion saves under upload/."""
from pathlib import Path
import runpy,struct,ctypes as C,json,tempfile
import numpy as np
root=Path(__file__).resolve().parent
tools=runpy.run_path(str(root.parent/'eco_flight_v11/check.py'))
spawn=tools['spawn'];lng=tools['ram_long'];press=tools['press'];close=tools['closed']
rom=next(root.glob('*.bin'))
spawn.__globals__['ROM']=rom
report={}
def restore(c,j):
    # Reuse the game's VBlank wait point. GX keeps its own audio and timing.
    r=next(Path('upload').glob('*v21.gs'+str(j))).read_bytes()
    for a in range(65536):c.wb(a,r[0x2478+a])
    c.lib.retro_debug_vram.restype=C.c_void_p
    C.memmove(c.lib.retro_debug_vram(),np.frombuffer(r[0x12478:0x22478],'>u2').astype('<u2').tobytes(),65536)
    for reg,value in enumerate(struct.unpack_from('<16I',r,128)):c.lib.retro_debug_set(reg,value)
    pc=struct.unpack_from('<I',r,200)[0]
    assert pc in (0x3d770,0x3d778)
    c.lib.retro_debug_set(16,pc)
    c.lib.retro_debug_set(17,struct.unpack_from('<H',r,208)[0])
    c.wb(0x1621,0)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'state'
        c.save(path);c.load(path)

def travel(c,x,y):
    p=lng(c,lng(c,0x29e8)+34)
    a,b=c.rw(p),c.rw(p+4)
    steps=max(abs(x-a),abs(y-b))//10+1
    for i in range(1,steps+1):
        c.wl(p,(a+(x-a)*i//steps)<<16)
        c.wl(p+4,(b+(y-b)*i//steps)<<16)
        c.run(2)
    c.run(45)

c=tools['V10']['Core'](rom);tools['V10']['boot'](c)
restore(c,1)
before=lng(c,0x161c)
c.run(20,'U')
report['tiles_freed']=lng(c,0x161c)-before
assert report['tiles_freed']==160
c.run(130,'U')
assert lng(c,0xf4c6) and not c.rb(0x1621)
report['gs1_actor_frame150']=hex(lng(c,0xf4c6))
travel(c,510,3340)
a=lng(c,0xffbc92+8)
actor=lng(c,a+4)
assert actor==0xffbc92
sp=c.lib.retro_debug_reg(15)-4
c.wl(sp,tools['pc'](c))
for reg,value in ((15,sp),(16,0x4192e),(13,actor),(0,800)):
    c.lib.retro_debug_set(reg,value)
seen=set()
for _ in range(78):
    c.run(1)
    # Runtime sprite references a frame in the new table.
    ram=np.frombuffer(bytes(c.ram),'<u2')
    found=np.where((ram[:-1]==0x39)&(ram[1:]>=0xe180)&(ram[1:]<0xe5d0))[0]
    seen.update(int(ram[i+1]) for i in found if (int(ram[i+1])-0xe180)%48==0)
assert len(seen)>=3 and not c.rb(0x1621),seen
report['death_distinct_frame_pointers']=len(seen)
close(c)
c,_=spawn(165,3469)
poses=[]
for x,y in [(165,3469),(426,3469),(426,3320),(165,3300)]:
    travel(c,x,y)
    s=lng(c,lng(c,0xf4c6)+78)
    poses.append(hex(lng(c,s)))
assert len(set(poses))>=2,poses
report['turret']=poses
close(c)
c,_=spawn(2200,1025)
for j in range(8):
    c.wb(0x10d8+j*2,0);c.wb(0x10d9+j*2,1)
press(c,'S');press(c,'B')
for j in range(12):
    pic=c.frame[40:112,56:144]
    assert np.any(pic[-1]) and np.any(pic[0]),j
    if j in (1,2,8,9,10,11):
        assert np.min(pic[:,0])>=90 and np.min(pic[:,-1])>=90,j
    press(c,'R',40)
report['cards']=12
close(c)
(root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
