"""Build from TEST22 and the user's unpacked DOS CD."""
from pathlib import Path
import struct,hashlib,runpy,csv,json,sys
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
work=root.parent
dos=Path(sys.argv[1])
res=runpy.run_path(str(work/'dos/eco_threat_reference.py'))
sprite=lambda n,j:res['sprite']((dos/n).read_bytes(),j)
rom=bytearray(next((work/'eco_flight_v22').glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest()=='1ed818a8a067df6185331e10bd9179c5db8e1746760f031addecdb06ed169018'
assert rom[0x3a0000:]==b'\xff'*0x60000
w=lambda p:struct.unpack_from('>H',rom,p)[0]
u=lambda p:struct.unpack_from('>I',rom,p)[0]
def put(p,f,*v):struct.pack_into('>'+f,rom,p,*v)
def pack(t):
    t=t.ravel().astype(np.uint8)
    return (16*t[::2]+t[1::2]).tobytes()
def card(frame,mask,idx):
    # Apply changes at native pixel coordinates, leaving overlay sprites intact.
    for j in range(9):
        a=frame+40+(j+(frame==0x2f70a0))*8
        top=w(a)-80;left=w(a+6)-84
        p=u(frame+36)+32*(w(a+4)&2047)
        for x in range(left,min(88,left+32),8):
            for y in range(top,top+24,8):
                t=np.frombuffer(rom,np.uint8,32,p)
                px=np.column_stack([t>>4,t&15]).reshape(8,8)
                sl=np.s_[y:y+8,x:x+8]
                px[mask[sl]]=idx[sl][mask[sl]]
                rom[p:p+32]=pack(px);p+=32
# Restore the earth-toned right face and edge of the lid from stock contours.
pic=Image.new('L',(88,72))
draw=ImageDraw.Draw(pic)
draw.polygon([(47,23),(54,26),(55,32),(63,32),(63,31)],fill=7)
draw.line([(47,23),(51,25),(55,27),(59,29),(63,31)],fill=8)
draw.line([(55,32),(62,32)],fill=8)
draw.line([(21,36),(45,23)],fill=9)
draw.line([(23,37),(39,28)],fill=7)
idx=np.asarray(pic)
card(0x2f70a0,idx!=0,idx)
src=(work/'eco_flight_v16/cards.py').read_text()
exec(src[:src.index('for i in (0,3,4,5):')])
hull=sprite('BOATPT',1).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
canvas=Image.new('RGBA',(88,72))
canvas.paste(hull,((88-hull.width)//2,(72-hull.height)//2))
a=np.array(canvas)
bg=2
allowed=np.array([i for i in range(1,16) if rows[1,i]!=rows[1,bg]])
idx=allowed[((a[:,:,None,:3]-colors[1,allowed])**2).sum(3).argmin(2)]
idx[a[:,:,3]==0]=bg
assert rows[1,bg] not in rows[1,idx[a[:,:,3]!=0]]
card(0x2e00a0,idx>0,idx)
pal=np.array([[(w(0x210400+2*i)>>j&7)*255/7 for j in (1,5,9)] for i in range(64)]).reshape(4,16,3)
sizes=[]
def shape(i,im,width,height):
    im=im.resize((width,height),Image.Resampling.LANCZOS)
    px=np.asarray(im)
    allowed=np.array([1,2,3,4,5,6,9,10,11,12,13])
    idx=allowed[((px[:,:,None,:3]-pal[3,allowed])**2).sum(3).argmin(2)]
    idx[px[:,:,3]<100]=0
    data=bytearray();pieces=[]
    for y in range(0,height,24):
        for x in range(0,width,32):
            part=idx[y:y+24,x:x+32]
            if not part.any():continue
            yy,xx=np.where(part)
            l,t=xx.min()//8*8,yy.min()//8*8
            wd,h=xx.max()//8+1-l//8,yy.max()//8+1-t//8
            pieces.append((128+y+t-height//2,((wd-1)*4+h-1)<<8,0x6000+len(data)//32,128+x+l-width//2))
            for tx in range(l,l+wd*8,8):
                for ty in range(t,t+h*8,8):data.extend(pack(part[ty:ty+8,tx:tx+8]))
    gfx=0x3a0000+i*0x4000;frame=gfx+0x100;art=gfx+0x400
    assert len(data)<0x3c00
    rom[art:art+len(data)]=data
    size=len(data);sizes.append(size//32)
    put(gfx,'7HI',4,size,8,8,0,0,0,frame)
    rom[frame:frame+40]=rom[0x1420ae:0x1420ae+40]
    put(frame,'4h',-height//2,-width//2,height//2,width//2)
    put(frame+12,'HH',size,size//32)
    put(frame+18,'H',len(pieces)-1)
    put(frame+28,'HHII',size,2,size,art)
    for n,entry in enumerate(pieces):put(frame+40+8*n,'4H',*entry)
    put(0x2dd120+4*i,'II',gfx,0)
    kind=0x3b0000+128*i
    donor=[0x384100,0x18dbaa,0x19049a,0x19049a][i]
    rom[kind:kind+66]=rom[donor:donor+66]
    put(kind+54,'I',gfx)
    if i<2:
        put(kind+4,'H',400)
        put(kind+14,'hhhh',-42,-19,42,19)
        put(kind+64,'H',0x0c00)
    else:
        put(kind+46,'I',0)
        put(kind+4,'H',10000)
        put(kind+12,'H',0x0200)
        put(kind+64,'H',0x4800)
    return kind
types=[shape(i,sprite(name,n),wd,h) for i,(name,n,wd,h) in enumerate([
    ('TANK1',3,144,80),('TANK1',4,144,88),('TANK2',3,96,56),('TANK2',4,64,40)])]
level=(dos/'LEVELA').read_bytes();exe=(dos/'EXECUTABLE').read_bytes()
le=lambda b,p:struct.unpack_from('<H',b,p)[0]
mz=exe[16*le(exe,8):]
records={int(row['index']):int(row['level_offset'],16) for row in csv.DictReader(open(work/'dos/eco_dynamic.csv'))}
table=u(0x210242)
groups=[]
for s in range(70):
    p=u(table+4*s)
    groups.append([a for a in [u(p+2+4*i) for i in range(w(p))] if not 0x385000<=a<0x385400] if p else [])
slots=list(struct.unpack_from('>143h',rom,u(0x21024c)))
for _ in range(6):slots.append(min(slots)-42)
put(0x210226,'H',149)
put(0x21024c,'II',0x3b1000,u(0x210250)+252)
put(0x3b1000,'149h',*slots)
debug_dots='--no-dots' not in sys.argv
ships=[]
for j in range(6):
    p=records[48+j]
    off=(le(level,p+6)-0x1a7e+le(mz,4))*16+le(level,p+4)
    program=mz[off:off+30]
    assert program==bytes.fromhex('01ff')+bytes(22)+bytes.fromhex('010102000000')
    rom[0x3b0300:0x3b031e]=program
    target=j%2
    reward=134+3*(j//2)
    ship=reward+2-target
    wreck=143+j
    y,x=struct.unpack_from('<HH',level,p+12)
    sector=level[p+22]
    def register(k,kind,route,script,flags):
        a=0x3b2000+64*(k-134)
        put(a,'IIIHHh',kind,route,0xfffba6+slots[k],y,x,0)
        data=flags+bytes([sector,4 if route and debug_dots else 0,0,0])+script+bytes(2)
        rom[a+18:a+18+len(data)]=data
        groups[sector].append(a)
    register(wreck,types[2+target],0,b'',bytes.fromhex('00004186'))
    script=b''
    if target:register(reward,0x18e762,0,bytes.fromhex('2a04021a0401'),bytes.fromhex('00004386'))
    for dest in ([wreck,reward] if target else [wreck]):
        script+=bytes([22,4,6,66,1,dest,22,4,6,6,1,dest])
    if not target:script+=bytes([22,6,6,10,3,135,138,141])
    register(ship,types[target],0x3b0300,script,level[p+18:p+22])
    ships.append(dict(dos=48+j,x=x,y=y,ship=ship,wreck=wreck,reward=reward if target else None))
cursor=0x3b3000
for s,g in enumerate(groups):
    put(table+4*s,'I',cursor if g else 0)
    if g:
        put(cursor,'H'+'I'*len(g),len(g),*g);cursor+=2+4*len(g)
assert cursor<0x3b4000
# Bound the iceberg and pad banks by the union of each type's padded
# screen rectangles. Only remove requests, never reload an unrequested bank.
code=bytearray.fromhex('4eb900390000 0c79000900ff139e 6702 4e75')
for bank in (12,18):
    boxes=set()
    for sector in range(70):
        start=u(0x210500+4*sector)
        if not start:continue
        for n in range(w(start)):
            a=u(start+2+4*n)
            if w(u(a)+4)!=bank*4:continue
            t,l,b,r=[8*w(a+i) for i in (4,6,8,10)]
            boxes.add((max(0,l-368),r+48,max(0,t-272),b+48))
    assert len(boxes)==(8 if bank==12 else 5)
    done=[]
    for l,r,t,b in sorted(boxes):
        for addr,v,branch in [(0xff1386,l,0x651e),(0xff1386,r,0x6414),(0xff1384,t,0x650a),(0xff1384,b,0x6404)]:
            code.extend(struct.pack('>HHIH',0x0c79,v,addr,branch+4 if branch!=0x6404 else branch))
        code.extend(bytes.fromhex('60000000'));done.append(len(code)-2)
    code.extend(struct.pack('>HI',0x0281,0xffffffff^(1<<(bank-1))))
    for pos in done:struct.pack_into('>h',code,pos,len(code)-pos)
code.extend(bytes.fromhex('4e75'))
rom[0x3b4000:0x3b4000+len(code)]=code
put(0x402e8,'I',0x3b4000)
runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v23.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps(dict(sha256=hashlib.sha256(rom).hexdigest(),tiles=sizes,ships=ships,dots=debug_dots),indent=2))
