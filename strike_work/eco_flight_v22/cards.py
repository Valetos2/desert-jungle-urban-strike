# Recover native pause photos from the stock menu entries in GX, using
# the unmodified v21 engine. Keep opaque snow on row zero across all seams.
from tempfile import TemporaryDirectory
from scipy.ndimage import binary_fill_holes,label
helper=(work/'eco_flight_v16/supplies.py').read_text()
exec(helper[helper.index('def snow_sample'):helper.index('snowpic=')])
source=(work/'eco_flight_v16/build.py').read_text()
exec(source[source.index('def img('):source.index('# The null')])
snow=snow_sample()
code=(work/'eco_flight_v16/cards.py').read_text()
exec(code[code.index('rows=np.array'):code.index('for i in (0,3,4,5):')])
menu=u(0x212480+36)
snow_menu=u(0x212480+20)
slots=[menu+2+12*(8+j) for j in range(4)]
saved=[u(s) for s in slots]
for j,s in enumerate(slots):put(s,'I',u(snow_menu+2+12*(11+j)))
photos=native_photos()
for s,d in zip(slots,saved):put(s,'I',d)

def nearest(pic,row):
    return (1+((pic[:,:,None]-colors[row,1:])**2).sum(3).argmin(2)).astype(np.uint8)
# Use the same neutral snow ramp over the full 88x72 frame.
gray=np.array([5,8,2,9,7,11,6])
lum=snow.mean(2)
ramp=colors[0,gray,0]
hi=np.searchsorted(ramp,lum).clip(1,len(gray)-1)
lo=hi-1
threshold=np.tile(np.array([[.125,.625],[.875,.375]]),(36,44))
background=gray[np.where(lum>ramp[lo]+threshold*(ramp[hi]-ramp[lo]),hi,lo)].astype(np.uint8)
def write_card(obj,pixels,layers):
    gfx=obj+128
    frame=gfx+32
    # Allocate away from the adjacent records for the old 64x48 cards.
    art=0x394000+0x1800*write_card.count
    write_card.count+=1
    data=bytearray()
    pieces=[]
    def piece(x,y,px,row):
        h,wd=px.shape
        assert h%8==wd%8==0 and 0<h<=32 and 0<wd<=32
        pieces.append((80+y,((wd//8-1)*4+h//8-1)<<8,(row<<13)+len(data)//32,84+x))
        for tx in range(0,wd,8):
            for ty in range(0,h,8):
                t=px[ty:ty+8,tx:tx+8].ravel()
                data.extend((16*t[::2]+t[1::2]).astype(np.uint8).tobytes())
    for row,px in layers:
        ys,xs=np.where(px)
        if not len(xs):continue
        for y in range(int(ys.min()),int(ys.max())+1,32):
            for x in range(int(xs.min()),int(xs.max())+1,32):
                part=px[y:y+32,x:x+32]
                if not part.any():continue
                yy,xx=np.where(part)
                padded=np.zeros(((yy.max()//8+1)*8,(xx.max()//8+1)*8),np.uint8)
                padded[yy,xx]=part[yy,xx]
                piece(x,y,padded,row)
    for y in (0,24,48):
        for x in (0,32,64):piece(x,y,pixels[y:y+24,x:x+32],0)
    assert len(data)<=0x1800 and len(pieces)<=16
    free(art,data)
    put(gfx+2,'H',len(data))
    put(frame,'4h',-36,-44,36,44)
    put(frame+12,'HH',len(data),len(data)//32)
    put(frame+18,'H',len(pieces)-1)
    put(frame+28,'HHII',len(data),2,len(data),art)
    for i,entry in enumerate(pieces):put(frame+40+i*8,'4H',*entry)
write_card.count=0
# Decode the full DOS photos, avoiding the old 64x48 resampling step.
import sys
icons=Path(sys.argv[1]).read_bytes()
palette=np.asarray(runpy.run_path(str(work/'dos/eco_threat_reference.py'))['palette'](icons)).reshape(-1,3)
for j,obj in enumerate((0x2a2000,0x2b9000),2):
    off=32+struct.unpack_from('<I',icons,60+16*j)[0]
    photo=palette[np.frombuffer(icons,np.uint8,6336,off).reshape(72,88)]
    write_card(obj,nearest(photo,0),[])
for j,photo in enumerate(photos):
    yy,xx=np.indices((72,88))
    r,g,b=photo.transpose(2,0,1).astype(int)
    # Keep detached highlights and tiny lamps. Remove earthy ground
    # outside the silhouette, excluding the brown-red tips on the ammo.
    soil=(r>g+8)&(g>b+8)&~((r==205)&(g==101))
    mask=(xx>=14)&(xx<78)&(yy>=22)&(yy<58)&~soil&~((g>125)&(r<70)&(b<12))
    if j==1:mask&=(xx>=30)&(xx<=61)&(yy>=27)
    if j==3:
        mask&=(xx>=15)&(xx<=75)&(yy>=23)&(yy<=55)
        mask|=(yy>=26)&(yy<=53)&(xx>=18)&(xx<=69)&(r==98)&(g==68)&(b==32)
    mask=binary_fill_holes(mask)
    pic=background.copy()
    original=photo.astype(float)*255/238
    pic[mask]=nearest(original,0)[mask]
    red=mask&(((r==205)&(g==101)&(b==0))|((r>=98)&(g<30)&(b<30)))
    green=mask&(g>r+15)&(g>=b)&~red if j in (1,3) else np.zeros_like(mask)
    if j==3:
        pic[mask&(r==98)&(g==68)&(b==32)]=8
    layers=[(1,np.where(red,7 if j==2 else 9,0)),(2,np.where(green,nearest(original,2),0))]
    write_card(0x2f4000+j*0x1800,pic,layers)
# One-pixel vertical offset, including all frames of the rotating dish.
for j in (0,3,4,5,6,7):
    frame=0x2e00a0+4096*j
    for i in range(9):
        p=frame+40+i*8
        put(p,'H',w(p)+1)
for j in range(12):
    p=u(0x2f2000+14+4*j)+40
    put(p,'H',w(p)+1)
