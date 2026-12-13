# The sprite at $1774e4 reserves 70 contiguous patterns, although each
# of its 23 poses displays one 2x1 or 2x2 piece. Reuse the native $16
# sparse pattern stream at tile boundaries. Keep the 3 native scripts.
p=0x177550
offset=[p]
for _ in range(70):
    p+=2+2*(16-w(p).bit_count())
    offset.append(p)
assert p==0x177912
fx=0x39e000
obj=fx+0x40
gfx=fx+0x100
free(fx,old[0x191056:0x191070])
free(obj,old[0x19049a:0x19049a+66])
free(gfx,old[0x1774e4:0x1774e4+14+4*23])
put(fx+4,'I',obj)
put(obj+54,'I',gfx)
put(gfx,'3H',4,128,8)
for i in range(23):
    orig=u(0x1774e4+14+4*i)
    fr=gfx+0x80+48*i
    free(fr,old[orig:orig+48])
    put(gfx+14+i*4,'I',fr)
    start=w(fr+44)&2047
    n=w(fr+12)//32
    assert n in (2,4) and start+n<=70 and not w(fr+18)
    put(fr+22,'H',0)
    put(fr+28,'HHII',32*n,0x16,offset[start+n]-offset[start],offset[start])
    put(fr+44,'H',w(fr+44)&0xf800)
# Redirect only the default destruction effect for this level.
assert old[0x416ac:0x416b2].hex()=='2854286c0032'
free(0x39e600,bytes.fromhex(
    '2854286c0032 0c79000900ff139e 660e b9fc00191056 6606 287c0039e000 4e75'))
put(0x416ac,'HI',0x4eb9,0x39e600)
