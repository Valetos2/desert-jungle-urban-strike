helper=(work/'eco_flight_v16/supplies.py').read_text()
exec(helper[helper.index('def native_photos'):helper.index('snowpic=')])
menu=u(0x212480+36);snow_menu=u(0x212480+20)
slots=[menu+2+12*(8+j) for j in range(4)]
saved=[u(slot) for slot in slots]
for j,slot in enumerate(slots):
    put(slot,'I',u(snow_menu+2+12*(11+j)))
photos=native_photos()
for slot,ptr in zip(slots,saved):
    put(slot,'I',ptr)

for j in (1,2,3):
    photo=photos[j]
    yy,xx=np.indices((72,88))
    r,g,b=photo.transpose(2,0,1).astype(int)
    if j==1:
        warm=(r==205)&(g==101)&(b==0)
        ink=9
    else:
        warm=(r>=98)&(g<30)&(b<30)
        ink=7 if j==2 else 9
    ys,xs=np.where(warm)
    assert len(ys)
    x,y=int(xs.min()),int(ys.min())
    nx,ny=(int(xs.max())-x)//8+1,(int(ys.max())-y)//8+1
    assert nx<=3 and ny<=3
    px=np.zeros((8*ny,8*nx),np.uint8)
    px[ys-y,xs-x]=ink
    base=0x2f4000+0x1800*j
    gfx=base+128;frame=base+160;art=base+512
    # In the Genesis sprite table the earliest piece wins priority.
    entries=rom[frame+40:frame+112]
    rom[frame+48:frame+120]=entries
    put(frame+40,'4H',79+y,((nx-1)*4+ny-1)<<8,0x2000+99,84+x)
    put(frame+18,'H',9)
    size=3168+32*nx*ny
    put(gfx+2,'H',size)
    put(frame+12,'HH',size,size//32)
    put(frame+28,'HHI',size,2,size)
    cursor=art+3168
    for tx in range(0,nx*8,8):
        for ty in range(0,ny*8,8):
            v=px[ty:ty+8,tx:tx+8].ravel()
            rom[cursor:cursor+32]=(16*v[::2]+v[1::2]).tobytes()
            cursor+=32
