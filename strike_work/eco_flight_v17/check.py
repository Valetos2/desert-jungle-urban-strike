from pathlib import Path
import runpy,struct,json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
m=runpy.run_path(str(root.parent/'eco_flight_v11/check.py'));start=m['spawn'];l=m['ram_long'];press=m['press'];close=m['closed']
start.__globals__['ROM']=next(root.glob('*.bin'))
out={}
c,b=start(680,3089);s=int.from_bytes(b[0x2b0788:0x2b078c],'big')
m['native_destroy'](c,b[0x276297]);a=l(c,s+4);p=l(c,a+34);xy=[c.rw(p),c.rw(p+4)];assert xy[0]>676 and xy[1]>3011
player=l(c,l(c,0x29e8)+34)
for i in range(300):
    if not l(c,s+4):break
    c.wl(player,c.rw(p)<<16);c.wl(player+4,c.rw(p+4)<<16);c.run(1)
out['scientist']=[xy,c.rb(s+11),c.rw(0x10de)]
close(c)
# Use the actual eight objective counters saved in Fusion, then open the
# map normally. Both builds should still display the other live markers.
ram=next(Path('upload').glob('*v16(1).gs0')).read_bytes()[0x2478:0x12478]
sets=[]
for ver in (16,17):
    start.__globals__['ROM']=next((root.parent/f'eco_flight_v{ver}').glob('*.bin'))
    c,b=start(419,2483)
    for offset in range(0x10d8,0x10ec):c.wb(offset,ram[offset])
    press(c,'S');assert c.rw(0x104e)==2
    sets.append(m['markers'](c));close(c)
assert sets[0]!=sets[1] and [entry for entry in sets[0] if entry[0]!=2]==sets[1]
out['gs0_map_v16_v17']=sets
c,b=start(2200,1025);press(c,'S')
press(c,'B')
sheet=Image.new('RGB',(352,216))
for j in range(12):
    sheet.paste(Image.fromarray(c.frame[40:112,56:144]),((j%4)*88,(j//4)*72));press(c,'R',30)
sheet.save('/tmp/card17.png');close(c)
ids=json.loads((root.parent/'eco_flight_v14/build_report.json').read_text())['actors']
for ident,x,y in [(183,3923,1621),(78,1854,406)]:
    c,b=start(x,y);at=0x2b0008+128*ids.index(ident);slot=int.from_bytes(b[at:at+4],'big');track=[]
    for j in range(600):
        c.run(1);a=l(c,slot+4)
        if a and j%20==0:
            pos=l(c,a+34);sp=l(c,a+82);track.append([c.rw(pos),c.rw(pos+4),c.rw(sp+66),c.rw(sp+68)])
    out[str(ident)]=track;close(c)
at=0x382000;word=lambda p:int.from_bytes(b[p:p+2],'big')
c,b=start(word(at+14),word(at+12));states=[]
for j in range(4):
    states.append([bool(c.rb(int.from_bytes(b[at+64*k+8:at+64*k+12],'big')+8)&8) for k in range(6)])
    if j<3:press(c,'Z')
assert not any(any(t) for t in states[:3]) and all(states[3])
assert l(c,int.from_bytes(b[at+8:at+12],'big')+4)
out['escort_activation']=states;close(c)
assert out['scientist'][1:]==[2,65531]
assert len(set(tuple(point[:2]) for point in out['183']))==1
assert all(a!=b for x,y,a,b in out['78'])
(root/'validation.json').write_text(json.dumps(out,indent=2))
