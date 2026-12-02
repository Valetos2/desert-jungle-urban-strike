"""Sample the 68000 and flight tick once per emulated video frame during fire."""
from pathlib import Path
import json,runpy
root=Path(__file__).resolve().parent
tools=runpy.run_path(str(root.parent/'eco_flight_v11/check.py'))
spawn=tools['spawn'];report={}
for ver in (17,18):
    spawn.__globals__['ROM']=next((root.parent/f'eco_flight_v{ver}').glob('*.bin'))
    results={}
    for button in ('A','B','C'):
        c,_=spawn(4900,784)
        c.wb(0x12b7,0x12)
        start=c.rw(0x128a);stalled=0;outside=0
        for frame in range(240):
            c.run(1,button if frame%35<25 else '')
            pc=tools['pc'](c)
            if 0x4271c<=pc<=0x427d6 and c.lib.retro_debug_reg(14)&0xffffff==0x2f1640:
                stalled+=1
                outside+=int((c.lib.retro_debug_reg(12)&0xffffff)>0x2f1640+22)
        results[button]={'video_frames':240,'flight_ticks':(c.rw(0x128a)-start)&65535,'inside_igloo_loop':stalled,'past_box':outside}
        tools['closed'](c)
    report[ver]=results
assert report[17]['C']['past_box']>0
assert all(v['flight_ticks']==240 and not v['inside_igloo_loop'] for v in report[18].values())
(root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
