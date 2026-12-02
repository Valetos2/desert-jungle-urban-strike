"""Export original Genesis art and the Eco CRAM slots for indexed editing."""
from pathlib import Path
import struct,runpy,csv
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parent;work=root.parent
dst=root/'tower';dst.mkdir(exist_ok=True)
stock=Path('strikehd/rom/jungle_strike.bin').read_bytes()
eco=next((work/'eco_flight_v16').glob('*.bin')).read_bytes()
def w(b,p):return struct.unpack_from('>H',b,p)[0]
def u(b,p):return struct.unpack_from('>I',b,p)[0]
g=0x112e8c;bank=u(stock,u(stock,0x525b6+7*4)+w(stock,g+4))
unpack=runpy.run_path(str(work/'eco_flight_v9/water.py'))['unpack_tiles']
tiles=unpack(stock,u(stock,bank+42),w(stock,bank+34))
h,wd=w(stock,g+2),w(stock,g);pixels=np.zeros((h*8,wd*8),np.uint8)
for i in range(h*wd):
    attr=w(stock,u(stock,g+22)+2*i)+w(stock,g+30)
    v=np.frombuffer(tiles,np.uint8,32,(attr&2047)*32);v=np.stack((v>>4,v&15),axis=1).reshape(8,8)
    if attr&2048:v=v[:,::-1]
    if attr&4096:v=v[::-1]
    y,x=divmod(i,wd);pixels[8*y:8*y+8,8*x:8*x+8]=np.where(v,v+16*((1+(attr>>13))%4),0)
for b,p,label in [(stock,u(stock,u(stock,0x19292e+7*4)+0x46),'Campaign08'),(eco,0x210400,'Eco10')]:
    words=[w(b,p+2*i) for i in range(64)];rgb=[tuple(round((x>>k&7)*255/7) for k in (1,5,9)) for x in words]
    im=Image.frombytes('P',(wd*8,h*8),pixels.tobytes());im.putpalette([c for color in rgb for c in color]);im.save(dst/(label+'_tower.png'),transparency=0,bits=8)
    if label=='Eco10':
        (dst/'Eco10.gpl').write_text('GIMP Palette\nName: Eco Threat CRAM\nColumns: 16\n#\n'+''.join(f'{r} {g} {b}  {i:02X}  ${words[i]:04X}\n' for i,(r,g,b) in enumerate(rgb)))
        with (dst/'Eco10.csv').open('w') as f:
            writer=csv.writer(f);writer.writerow(['row','slot','CRAM','R','G','B'])
            for i,word in enumerate(words):writer.writerow([i//16,i%16,f'{word:04X}',*rgb[i]])
assert np.array_equal(np.asarray(Image.open(dst/'Campaign08_tower.png')),pixels)
from PIL import ImageDraw
chart=Image.new('RGB',(16*50,4*42),'white');draw=ImageDraw.Draw(chart)
for i,col in enumerate(rgb):
    x=i%16*50;y=i//16*42
    draw.rectangle((x,y,x+49,y+23),fill=col)
    draw.text((x+1,y+25),f'{i:02X}:{words[i]:03X}',fill='black')
chart.save(dst/'Eco10_palette.png')
