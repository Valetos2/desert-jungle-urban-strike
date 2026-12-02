from pathlib import Path
import subprocess,sys,zipfile
root=Path(__file__).resolve().parent
rom=next(root.glob('*.bin'))
subprocess.run([sys.executable,root.parent/'eco_flight_v8/package.py',rom],check=True)
with zipfile.ZipFile(rom.with_suffix('.zip'),'a',zipfile.ZIP_DEFLATED) as z:
    for asset in sorted((root/'tower').glob('*')):
        z.write(asset,'tower/'+asset.name)
    z.write(root/'grid_validation.json','grid_validation.json')
    assert z.testzip() is None
