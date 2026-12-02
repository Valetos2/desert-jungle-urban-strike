"""Repair the hitbox count of the Eco Threat landing-zone igloo."""
from pathlib import Path
import hashlib,json,runpy,struct
root=Path(__file__).resolve().parent
rom=bytearray(next((root.parent/'eco_flight_v17').glob('*.bin')).read_bytes())
assert hashlib.sha256(rom).hexdigest()=='820feeb7345090a68034a2d4d2226c440016f3dc8dbf6b34babd224cc172eeba'
descriptor=struct.unpack_from('>I',rom,0x2f1600+26)[0]
assert struct.unpack_from('>7h',rom,descriptor+20)==(0,-17,-8,11,22,0,8)
struct.pack_into('>H',rom,descriptor+20,1)
runpy.run_path(str(root.parent/'eco_flight_v4/build.py'))['checksum'](rom)
(root/'Jungle_Strike_Eco_Threat_Flight_TEST_v18.bin').write_bytes(rom)
(root/'build_report.json').write_text(json.dumps({'sha256':hashlib.sha256(rom).hexdigest(),'hitbox_count_address':hex(descriptor+20)},indent=2))
