from pathlib import Path
import json
import runpy

root=Path(__file__).resolve().parent
tools=runpy.run_path(str(root.parent/'eco_flight_v11/check.py'))
spawn=tools['spawn'];lng=tools['ram_long'];press=tools['press'];close=tools['closed']
base=next(root.glob('*.bin'))
spawn.__globals__['ROM']=base
report=json.loads((root/'build_report.json').read_text())
save=next(Path('upload').glob('*v17.gs0')).read_bytes()[0x2478:0x12478]
sets=[]
for version in (19,20):
    spawn.__globals__['ROM']=next((root.parent/f'eco_flight_v{version}').glob('*.bin'))
    c,_=spawn(367,3337)
    for pos in range(0x10d8,0x10ec):c.wb(pos,save[pos])
    press(c,'S');sets.append(tools['markers'](c));close(c)
assert any(x[0]==3 for x in sets[0])
assert all(x[0]!=3 for x in sets[1])
spawn.__globals__['ROM']=base
collected=[]
x0,y0=report['convoy'][0]['target']['x']-48,report['convoy'][0]['target']['y']
c,b=spawn(x0,y0)
assert all(not c.rb(pair['target']['slot']+8)&8 for pair in report['convoy'])
for _ in range(3):press(c,'Z')
player=lng(c,lng(c,0x29e8)+34)
for i,pair in enumerate(report['convoy']):
    target,reward=pair['target'],pair['reward']
    x0,y0=c.rw(player),c.rw(player+4)
    for k in range(1,151):
        x=x0+(target['x']-48-x0)*k//150
        y=y0+(target['y']-y0)*k//150
        c.wl(player,x<<16);c.wl(player+4,y<<16);c.run(3)
    actor=lng(c,target['slot']+4)
    assert actor,(i,hex(c.rb(target['slot']+8)))
    assert not c.rb(reward['slot']+8)&8
    tools['damage_actor'](c,actor,800)
    pickup=lng(c,reward['slot']+4)
    assert pickup,(i,hex(c.rb(reward['slot']+8)),hex(c.rb(target['slot']+8)))
    p=lng(c,pickup+34);xy=[c.rw(p),c.rw(p+4)]
    player=lng(c,lng(c,0x29e8)+34)
    for _ in range(240):
        if not lng(c,reward['slot']+4):break
        c.wl(player,xy[0]<<16);c.wl(player+4,xy[1]<<16);c.run(1)
    count=c.rw(0x10e0)
    assert count==(i-2)&65535,(i,count,c.rb(reward['slot']+11))
    collected.append(xy)
close(c)

(root/'validation.json').write_text(json.dumps({'markers_v19_v20':sets,'reactor_pickups':collected},indent=2))
