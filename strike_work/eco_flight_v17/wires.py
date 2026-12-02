# The two tile rectangles share six occupied cells. Compose each once so
# either draw order produces the same plane A word while the wire is active.
station=u(0x279490);wire=u(0x2c4b00);clone=0x380400
copy(clone,station,32);copy(clone+32,u(station+22),w(station)*w(station+2)*2)
put(clone+22,'I',clone+32);put(0x279490,'I',clone)
bank=u(0x210100+68);raw=u(bank+42);size=w(bank+34)
pal=np.array([[(w(0x210400+2*j)>>k)&7 for k in (1,5,9)] for j in range(64)])
def tile(v):
    buf=np.frombuffer(rom,np.uint8,32,raw+32*(v&2047));px=np.stack([buf>>4,buf&15],axis=1).reshape(8,8)
    if v&2048:px=px[:,::-1]
    if v&4096:px=px[::-1]
    return px
for wy in (4,5):
    for wx in range(6):
        we=u(wire+22)+2*(wy*w(wire)+wx);wa=w(we)+w(wire+30)
        front=tile(wa)
        if not front.any():continue
        se=clone+32+2*((wy-4)*16+wx+10);sa=(w(se)+w(station+30))&65535
        behind=tile(sa)
        row=sa>>13&3;other=wa>>13&3
        lut=1+((pal[16*other:16*other+16,None,:]-pal[16*row+1:16*row+16])**2).sum(2).argmin(1)
        px=np.where(front,lut[front],behind).ravel()
        rom[raw+size:raw+size+32]=(16*px[::2]+px[1::2]).astype(np.uint8).tobytes()
        merged=(sa&0x6000)|0x8000|(size//32);size+=32
        put(se,'H',(merged-w(station+30))&65535);put(we,'H',(merged-w(wire+30))&65535)
put(bank+34,'HHI',size,2,size)
# When the pylon is destroyed, draw the station's unconnected tile map.
back=u(station+22);flag=u(0x2c4b00+30)+25
asm(0x380680,f''' movea.l $16(a6),a2
 cmpa.l #${clone:x},a6
 bne.s .done
 btst #3,${flag:x}.l
 bne.s .done
 movea.l #${back:x},a2
.done:
 move.w (a6),d6
 rts
''')
assert rom[0x3fd6a:0x3fd70]==bytes.fromhex('246e00163c16')
put(0x3fd6a,'HI',0x4eb9,0x380680)
