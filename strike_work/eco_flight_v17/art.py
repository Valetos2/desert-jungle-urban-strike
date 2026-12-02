from tempfile import TemporaryDirectory
# The old 30-piece supply frame exceeded the on-screen sprite budget on
# some rows of the pause menu. Use nine larger pieces; dither only the
# background when choosing between the available neutral shades.
res=runpy.run_path(str(work/'dos/eco_threat_reference.py'))
cards=(work/'eco_flight_v16/cards.py').read_text()
exec(cards[:cards.index('for i in (0,3,4,5):')])
for i in [0]:
    obj=0x2e0000;frame=obj+160
    hull=res['sprite']((dos/'BOATPT').read_bytes(),1).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    target=np.zeros((72,88,3),float);target[:]=(70,105,142)
    left=(88-hull.width)//2;top=(72-hull.height)//2
    part=np.array(hull);target[top:top+hull.height,left:left+hull.width][part[:,:,3]!=0]=part[:,:,:3][part[:,:,3]!=0]
    # One background shade across all pieces.
    colorset=colors[1]
    rgb=(target==[70,105,142]).all(2)
    px=1+((target[:,:,None]-colorset[1:])**2).sum(3).argmin(2)
    px[rgb]=13
    data=bytearray()
    for j in range(9):
        y,x=divmod(j,3);put(frame+44+8*j,'H',0x2000|(w(frame+44+8*j)&2047))
        for tx in range(32*x,min(32*x+32,88),8):
            for ty in range(24*y,24*y+24,8):
                v=px[ty:ty+8,tx:tx+8].astype(np.uint8).ravel();data.extend((16*v[::2]+v[1::2]).tobytes())
    rom[obj+320:obj+320+len(data)]=data
# Repack the existing native supply artwork with larger SAT pieces. Reuse
# the palette of each source pixel; optimise the row for each output piece.
# Decode foreground masks from the original pause illustrations. The actual
# battlefield snow supplies the background, including pixels on sprite seams.
from scipy.ndimage import binary_fill_holes,label
helper=(work/'eco_flight_v16/supplies.py').read_text()
exec(helper[helper.index('def native_photos'):helper.index('snowpic=')])
menu=u(0x212480+36);snow_menu=u(0x212480+20)
slots=[menu+2+12*(8+j) for j in range(4)]
saved=[u(s) for s in slots]
for j,slot in enumerate(slots):put(slot,'I',u(snow_menu+2+12*(11+j)))
photos=native_photos()
for slot,ptr in zip(slots,saved):put(slot,'I',ptr)
gfx_source=(work/'eco_flight_v16/build.py').read_text()
exec(gfx_source[gfx_source.index('def img('):gfx_source.index('# The null')])
exec(helper[helper.index('def snow_sample'):helper.index('def native_photos')])
snow=snow_sample()
for j,photo in enumerate(photos):
    obj=0x2f4000+0x1800*j;frame=obj+160;art=obj+512
    yy,xx=np.indices((72,88));r,g,b=photo.transpose(2,0,1).astype(int)
    candidate=(xx>=18)&(xx<=71)&(yy>=15)&(yy<=57)&~((r>g+8)&(g>b+8))&~((g>125)&(r<70)&(b<12))
    regions,n=label(candidate);sizes=np.bincount(regions.ravel());sizes[0]=0
    mask=binary_fill_holes(regions==sizes.argmax())
    pic=np.where(mask[:,:,None],photo.astype(float)*255/238,snow)
    put(frame+18,'H',8);data=bytearray()
    for k in range(9):
        y,x=divmod(k,3);x*=32;y*=24;wd=min(32,88-x)
        p=pic[y:y+24,x:x+wd]
        # Carry fine snow texture through palette reduction using ordered thresholds.
        best=None
        for row in range(4):
            dist=((p[:,:,None]-colors[row,1:])**2).sum(3)
            fg=mask[y:y+24,x:x+wd]
            err=(dist.min(2)*(1+fg*50)).sum()
            # At least two neutral ramp entries bracketing the local snow.
            grays=np.flatnonzero(np.ptp(colors[row],axis=1)<1)
            if not np.any(colors[row,grays,0]>=210):err+=1e11
            if best is None or err<best[0]:best=(err,row,dist)
        _,row,dist=best;px=1+dist.argmin(2)
        # Reconstruct the luminance with two stable grey slots per pixel.
        # This also works for item pieces whose row only offers coarse greys.
        ramp=sorted((colors[row,k,0],k) for k in range(1,16) if np.ptp(colors[row,k])<1)
        vals=np.array([v for v,k in ramp]);slots_gray=np.array([k for v,k in ramp])
        lum=np.clip(snow[y:y+24,x:x+wd].mean(2),vals[0],vals[-1])
        hi=np.searchsorted(vals,lum).clip(1,len(vals)-1);lo=hi-1
        frac=(lum-vals[lo])/np.maximum(1,vals[hi]-vals[lo])
        threshold=(np.array([[0,2],[3,1]])[(yy[y:y+24,x:x+wd]%2),(xx[y:y+24,x:x+wd]%2)]+.5)/4
        px=np.where(fg,px,slots_gray[np.where(frac>threshold,hi,lo)])
        put(frame+40+8*k,'4H',79+y,((wd//8-1)*4+2)<<8,(row<<13)+len(data)//32,84+x)
        for tx in range(0,wd,8):
            for ty in range(0,24,8):
                v=px[ty:ty+8,tx:tx+8].astype(np.uint8).ravel();data.extend((16*v[::2]+v[1::2]).tobytes())
    rom[art:art+3168]=data
