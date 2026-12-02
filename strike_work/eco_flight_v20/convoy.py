"""Activate the prototype convoy with the existing escort helicopters."""
# Use the Genesis transport hull and floating pickup while testing the
# objective. Park the convoy offshore until a separate water route is ready.
ship_type, pickup_type = 0x18dbaa, 0x18e762
civilian_type = 0x384100
rom[civilian_type:civilian_type+66] = rom[ship_type:ship_type+66]
put(civilian_type+6,'H',14)
put(civilian_type+54,'I',0x150566)
route = 0x380090
stage_slots = w(0x210226)
slots = list(struct.unpack_from('>'+str(stage_slots)+'h',rom,u(0x21024c)))
table = u(0x210242)
groups = []
for s in range(70):
    start = u(table+4*s)
    groups.append([u(start+2+4*i) for i in range(w(start))] if start else [])

# Three small convoys in open water, each with a civilian and a target.
locations = [(2370,700),(3940,1350),(3500,2180)]
convoy = []
def register(x,y,kind,heading,script,marker):
    index = len(slots)
    record = 0x385000+64*(index-stage_slots)
    offset = min(slots)-42
    slots.append(offset)
    put(record,'IIIHHh',kind,route if kind!=pickup_type else 0,0xfffba6+offset,y,x,0)
    sector = (y//512)*10+(x//512)
    rom[record+18:record+26] = bytes([heading,heading,0x43,0x86,sector,0,marker,0])
    rom[record+26:record+28+len(script)] = script+bytes(2)
    groups[sector].append(record)
    return dict(index=index,x=x,y=y,record=record,slot=0xfffba6+offset)

for j,(x,y) in enumerate(locations):
    reward = register(x,y,pickup_type,0,bytes([0x2a,4,2,0x1a,4,1]),4)
    slot = reward['index']
    script = bytes([0x16,4,6,0x42,1,slot,0x16,4,6,6,1,slot])
    target = register(x,y,ship_type,0,script,4)
    civilian = register(x+96,y+40,civilian_type,0,b'',0)
    convoy.append(dict(target=target,civilian=civilian,reward=reward))

put(0x210226,'H',len(slots))
put(0x21024c,'II',0x385400,u(0x210250)+42*(len(slots)-stage_slots))
put(0x385400,'h'*len(slots),*slots)
cursor = 0x385600
for s,group in enumerate(groups):
    put(table+4*s,'I',cursor if group else 0)
    if group:
        put(cursor,'H'+'I'*len(group),len(group),*group)
        cursor += 2+4*len(group)
assert cursor<0x386000
indices = [ship['index'] for pair in convoy for ship in (pair['target'],pair['civilian'])]
indices = list(range(stage_slots-6,stage_slots))+indices
activate = bytes([0, (len(indices)+4)&~1,6,6,len(indices),*indices,0,0,0])
rom[0x386000:0x386000+len(activate)] = activate
put(0x273108,'I',0x386000)
