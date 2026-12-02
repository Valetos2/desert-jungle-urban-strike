# LEVELA enables these six helicopters when the power-grid task completes.
# Each has its own extended slot and uses the DOS flight program.
rows={int(r['index']):r for r in csv.DictReader((work/'dos/eco_dynamic.csv').open())}
level=(dos/'LEVELA').read_bytes();exe=(dos/'EXECUTABLE').read_bytes()
le=lambda b,p:struct.unpack_from('<H',b,p)[0]
mz=exe[16*le(exe,8):]
table=u(0x210242)
groups=[]
for j in range(70):
    p=u(table+4*j);groups.append([u(p+2+4*i) for i in range(w(p))] if p else [])
n=w(0x210226);ptr=u(0x21024c)
slots=list(struct.unpack_from('>'+str(n)+'h',rom,ptr))
escort_ids=[81,82,87,88,91,92]
for j,ident in enumerate(escort_ids):
    row=rows[ident];p=int(row['level_offset'],16);rec=0x382000+64*j
    offset=(le(level,p+6)-0x1a7e+le(mz,4))*16+le(level,p+4)
    code=mz[offset:offset+34]
    assert code[24:]==bytes.fromhex('50012008500120040000')
    rom[0x382300:0x382300+len(code)]=code
    delta=min(slots)-42;slots.append(delta)
    put(rec,'IIIHHh',0x18de14,0x382300,0xfffba6+delta,*struct.unpack_from('<HHh',level,p+12))
    rom[rec+18:rec+28]=level[p+18:p+23]+bytes(5)
    groups[int(row['sector'])].append(rec)
put(0x210226,'H',len(slots));put(0x21024c,'II',0x382400,u(0x210250)+42*len(escort_ids))
put(0x382400,'h'*len(slots),*slots)
cursor=0x382600
for j,g in enumerate(groups):
    put(table+4*j,'I',cursor if g else 0)
    if g:
        put(cursor,'H'+'I'*len(g),len(g),*g);cursor+=2+len(g)*4
assert cursor<0x383000 and not u(0x273108)
# event 0, dependency threshold 0, dynamic "enable" list
cmd=bytes([0,10,6,6,6,*range(n,n+6),0,0,0])
rom[0x383000:0x383000+len(cmd)]=cmd
put(0x273108,'I',0x383000)
