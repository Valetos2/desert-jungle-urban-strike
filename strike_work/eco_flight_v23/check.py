"""Genesis Plus GX headless checks with private inputs. Run from project parent."""
import runpy,struct,json
from pathlib import Path
root=Path(__file__).resolve().parent
m=runpy.run_path(str(root.parent/'eco_flight_v11/check.py'))
spawn=m['spawn'];lng=m['ram_long'];press=m['press'];close=m['closed']
spawn.__globals__['ROM']=next(root.glob('*.bin'))
ships=json.loads((root/'build_report.json').read_text())['ships']
rom=next(root.glob('*.bin')).read_bytes()
def slot(k):return 0xfffba6+struct.unpack_from('>h',rom,0x3b1000+2*k)[0]
def actor(k):return lng(c,slot(k)+4)
def loc(k):
 a=actor(k);p=lng(c,a+34) if a else slot(k)+14
 return [c.rw(p),c.rw(p+4),hex(c.rb(slot(k)+8)),hex(a)]
results=[]
for i,row in enumerate(ships):
    c,_=spawn(row['x']-75,row['y'])
    k=row['ship']
    assert not actor(k)
    for _ in range(3):press(c,'Z')
    first=loc(k)[:2]
    assert actor(k)
    c.run(120)
    last=loc(k)[:2]
    assert all(x>y for x,y in zip(first,last))
    m['damage_actor'](c,actor(k),800)
    assert not actor(k) and actor(row['wreck'])
    assert loc(row['wreck'])[:2]==last
    item=dict(dos=row['dos'],first=first,impact=last,free=lng(c,0x161c),failure=c.rb(0x1621))
    if row['reward']:
        r=row['reward']
        assert actor(r) and loc(r)[:2]==last
        player=lng(c,lng(c,0x29e8)+34)
        for _ in range(300):
            if not actor(r):break
            c.wl(player,last[0]<<16);c.wl(player+4,last[1]<<16);c.run(1)
        item['collected']=not actor(r)
        item['counter']=c.rw(0x10e0)
    print(item,flush=True)
    results.append(item)
    close(c)
c,_=spawn(2020,2090)
for _ in range(3):press(c,'Z')
maps=[]
for j in range(3):
    if j==2:m['damage_actor'](c,actor(138),800)
    press(c,'S',180)
    if j==0:
        for key in 'BASA':press(c,key)
    maps.append([v[1:] for v in m['markers'](c) if v[0]==4])
    press(c,'S',140);c.run(40)
close(c)
assert list(map(len,maps))==[6,6,5] and len(set(maps[0])-set(maps[1]))==1
(root/'validation.json').write_text(json.dumps(dict(ships=results,markers=maps),indent=2))
