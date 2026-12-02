from pathlib import Path
import hashlib,struct,runpy,json,subprocess,tempfile,csv
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent;work=root.parent;dos=work/'dos/unpacked/jungle'
rom=bytearray(next((work/'eco_flight_v16').glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest()=='cb51b50124b20313b0afd900afad0cbb483f2f78bd9e8f147d452cb3ef30013a'
w=lambda p:struct.unpack_from('>H',rom,p)[0]
u=lambda p:struct.unpack_from('>I',rom,p)[0]
def put(p,fmt,*values):struct.pack_into('>'+fmt,rom,p,*values)
def copy(dst,src,n):rom[dst:dst+n]=rom[src:src+n]
def asm(dst,source):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'code.asm';out=path.with_suffix('.bin');path.write_text(f' org ${dst:x}\n'+source)
        subprocess.run(['vasm/vasmm68k_mot','-quiet','-Fbin','-o',out,path],check=True)
        blob=out.read_bytes()
    rom[dst:dst+len(blob)]=blob
# Ice Station's marker denotes an area. It has no live radar-like object.
seq=rom.index(bytes.fromhex('60142f08'),0x27a180,0x27a1c0)
target=seq+2+0x14
assert rom[target:target+2]==bytes.fromhex('201f')
# Assemble with the actual restore label of the v16 hook.
asm(0x380000,f''' cmpi.w #2,d0
 bne.s .show
 tst.w $ff10dc
 bpl.s .done
.show:
 jmp ${target:x}
.done:
 move.l (sp)+,d0
 rts
''')
put(seq,'HI',0x4ef9,0x380000)
# Restore the original alternation of graphics buffers on animation change.
original=Path('strikehd/rom/jungle_strike.bin').read_bytes()
animated={u(t+54+12*i) for t in (0x18dc5a,0x18d77e,0x18ded8) for i in range(w(t)+1)}
entries=[]
p=0x2dd100
while u(p):
    if u(p) not in animated:entries.append(u(p))
    p+=4
put(0x2dd100,'I'*(len(entries)+1),*entries,0)
# Extended slots hold the path interpreter's persistent state (stock scientist).
sci=0x2b0780
slot=next(i for i in range(w(0x210226)) if (0xfffba6+struct.unpack_from('>h',rom,u(0x21024c)+i*2)[0])==u(sci+8))
# Each slot grows towards positive addresses from its header. Reserve room
# for a complete record below the lowest pre-existing record.
old_min=min(struct.unpack_from('>h',rom,u(0x21024c)+2*i)[0] for i in range(w(0x210226)))
delta=old_min-42
put(u(0x21024c)+2*slot,'h',delta);put(sci+8,'I',0xfffba6+delta);put(0x210250,'I',u(0x210250)+42)
scientist_slot=slot
rom[sci+21]=0x83
# Match the native scientist's short wait and run script, with an initial
# heading appropriate to the southeast exit.
rom[sci+18:sci+20]=bytes([4,4])
put(sci+4,'I',0x2b4f00)
# The DOS null-route guards are moored boats. Give the native interpreter a
# valid idle route rather than the travelling route of the other boats.
ids=json.loads((work/'eco_flight_v14/build_report.json').read_text())['actors']
idle=0x380090;copy(idle,0x1927aa,36)
rom[idle+24:idle+36]=bytes.fromhex('ff 00 00 00 00 00 00 00 00 00 00 00')
for i in (181,182,183,184,189):
    r=0x2b0000+128*ids.index(i)
    if u(r)==0x18dc5a:put(r+4,'I',idle)
exec(compile((root/'art.py').read_text(),'art.py','exec'))
exec(compile((root/'wires.py').read_text(),'wires.py','exec'))
exec(compile((root/'escorts.py').read_text(),'escorts.py','exec'))
runpy.run_path(str(work/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v17.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps(dict(sha256=hashlib.sha256(rom).hexdigest(),scientist_slot=scientist_slot),indent=2))
