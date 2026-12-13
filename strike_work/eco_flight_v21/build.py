"""Run from the workspace root with clean ROM and v20 binary as arguments.
Pass the private Strike_Palette.html as optional third input for pixel validation.
Run eco_flight_v8/package.py on the resulting bin to build and verify the IPS.
"""
from pathlib import Path
import base64, hashlib, json, re, runpy, struct, sys

root = Path(__file__).resolve().parent
stock, old = [Path(p).read_bytes() for p in sys.argv[1:3]]
assert hashlib.sha1(stock).hexdigest() == '7a7568e39341b1bb218280ee05c2b37c273317b5'
assert hashlib.sha256(old).hexdigest() == '630bd65377d2ed8c03f89c390e1818d0a0809f999a764ffd29f67867119b0c51'
rom = bytearray(old)
mapping = {0:0, 0x11:14, 0x12:2, 0x13:11, 0x14:12, 0x15:13, 0x16:15, 0x1e:10, 0x1f:8}
def w(b,p): return struct.unpack_from('>H',b,p)[0]
def u(b,p): return struct.unpack_from('>I',b,p)[0]
def tile(b,idx):
    return b[idx*32:idx*32+32]

# Campaign 8 native descriptor, base palette row 1.
g = 0x112e8c
bank = u(stock,u(stock,0x525b6+7*4)+w(stock,g+4))
unpack = runpy.run_path(str(root.parent/'eco_flight_v9/water.py'))['unpack_tiles']
art = unpack(stock,u(stock,bank+42),w(stock,bank+34))
def render(b,g,patterns):
    width,height = w(b,g)*8,w(b,g+2)*8
    out = bytearray(width*height)
    for y in range(height):
        for x in range(width):
            p = u(b,g+22)+2*((y//8)*(width//8)+x//8)
            a = w(b,p)+w(b,g+30)
            sx = (x%8) ^ (7 if a&2048 else 0)
            sy = (y%8) ^ (7 if a&4096 else 0)
            v = patterns[(a&2047)*32+sy*4+sx//2]
            v = v&15 if sx%2 else v>>4
            out[y*width+x] = (16*((1+(a>>13))%4)+v) if v else 0
    return bytes(out)

src = render(stock,g,art)
assert set(src)==set(mapping)
fnv = 2166136261
for value in src:
    fnv = ((fnv^value)*16777619)&0xffffffff
assert fnv == 0x1c33c799
expected = bytes(mapping[i] for i in src)
assert [w(rom,0x210400+2*mapping[i]) for i in list(mapping)[1:]] == [0xeee,0xaaa,0x888,0x444,0x222,0,0x464,0x242]
if len(sys.argv)>3:
    profile = json.loads(re.search(r'const preset=(.*);',Path(sys.argv[3]).read_text(encoding='utf8'))[1])
    assert base64.b64decode(profile['pixels']) == src
    assert {int(k):v for k,v in profile['initial'].items()} == {k:v for k,v in mapping.items() if k}
    assert profile['words']==list(struct.unpack_from('>64H',rom,0x210400))

# Reserve the ruin's slots. Keep bank size and all external references unchanged.
desc = u(rom,0x210140)
start = u(rom,desc+42)
size = w(rom,desc+34)
assert (desc,start,size)==(0x2c0800,0x2c1000,5120)
ruin = 0x2c0400
used = {0}|{w(rom,u(rom,ruin+22)+2*i)&2047 for i in range(w(rom,ruin)*w(rom,ruin+2))}
free = iter(sorted(set(range(size//32))-used))
index = {bytes(tile(old[start:start+size],i)):i for i in sorted(used,reverse=True)}
slots = set()
for t in range(320):
    y,x = divmod(t,16)
    data = bytes((expected[p]<<4)|expected[p+1] for dy in range(8)
                 for p in range((8*y+dy)*128+8*x,(8*y+dy)*128+8*x+8,2))
    if data not in index:
        i = next(free)
        index[data] = i
        rom[start+32*i:start+32*i+32] = data
    slots.add(index[data])
    # Priority high, relative palette +3 wraps row 1 to row 0.
    struct.pack_into('>H',rom,0x2c0100+t*2,0xe000|index[data])
for rec in (0x27b210,0x27b250,0x27b290):
    assert (u(rom,rec),u(rom,rec-16))==(0x2c0000,ruin)
patterns = rom[start:start+size]
assert render(rom,0x2c0000,patterns)==expected
assert render(old,ruin,old[start:start+size])==render(rom,ruin,patterns)
assert all(tile(patterns,i)==tile(old[start:start+size],i) for i in used)
cs = sum(i[0] for i in struct.iter_unpack('>H',rom[512:]))&65535
struct.pack_into('>H',rom,0x18e,cs)
assert all(i in (398,399) or 0x2c0100<=i<0x2c0380 or start<=i<start+size
           for i,(a,b) in enumerate(zip(old,rom)) if a!=b)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v21.bin').write_bytes(rom)
report = dict(sha256=hashlib.sha256(rom).hexdigest(),checksum=hex(cs),source_fingerprint=hex(fnv),
              original_sha1=hashlib.sha1(stock).hexdigest(),mapping=mapping,tower_tiles=len(slots),
              bank_tiles=size//32,ruin_unchanged=True,profile_verified=len(sys.argv)>3,
              matched_pixels=len(src),emulator_tested=False)
(root/'build_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
