"""Offline palette experiment. Takes the private DOS folder as first argument."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import runpy,sys,struct
root=Path(__file__).resolve().parent
src=runpy.run_path(str(root.parent/'dos/color_experiment/preview.py'))
sprite=src['sprite'];sprite.__globals__['RES']=Path(sys.argv[1])
rom=next(root.glob('*.bin')).read_bytes()
w=lambda p:struct.unpack_from('>H',rom,p)[0]
pal=src['DAC'][[[(w(0x210400+2*i)>>j)&7 for j in (1,5,9)] for i in range(16)]].astype(float)
sheet=Image.new('RGB',(1400,1490),'#0c1826')
draw=ImageDraw.Draw(sheet)
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
draw.text((26,14),'ECO THREAT     /     ICEBERGS                                       Genesis     •     3×',font=font(30),fill='#b0e6f4')
labels=['TEST 23    /    В игре сейчас','A    /    Шахматка 50 %','B    /    Матрица Байера 4×4','C    /    Рассеивание ошибки Флойда — Стейнберга']
for n,text in enumerate(labels):
    draw.text((26,68+n*354),text,font=font(22),fill='#f7d391')
for i in range(3):
    a,p=sprite('ICEBERGS',i);rgb=p[a].astype(float)
    g=0x293000+768*i
    raw=np.frombuffer(rom,'>u2',w(g)*w(g+2),g+64).reshape(w(g+2),w(g))
    tiles=np.frombuffer(rom,np.uint8,310*32,0x294000)
    dec=np.column_stack([tiles>>4,tiles&15]).reshape(310,8,8)[raw].transpose(0,2,1,3).reshape(a.shape)
    valid=np.array([2,3,4,5,6,7,11,12,13,14,15])
    y,x=np.indices(a.shape)
    def ordered(N,threshold):
        mixes=[]
        for j in valid:
            for k in valid[valid>=j]:
                delta=np.linalg.norm(pal[k]-pal[j])
                if delta>129:continue
                for m in range(1,N) if k!=j else [0]:
                    mixes.append((j,k,m,delta))
        j,k,m,d=np.array(mixes).T
        avg=(pal[j.astype(int)]*(N-m[:,None])+pal[k.astype(int)]*m[:,None])/N
        cost=((p[:,None,:].astype(float)-avg)**2).sum(2)+d**2*.012
        choice=cost.argmin(1)[a]
        return np.where(threshold<m[choice],k[choice],j[choice]).astype(int)
    checker=ordered(2,(x+y)%2)
    bayer=ordered(16,np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])[y%4,x%4])
    diff=np.zeros_like(a);buf=rgb.copy()
    for yy,xx in zip(*np.where(a)):
        v=buf[yy,xx]
        k=valid[((v-pal[valid])**2).sum(1).argmin()]
        diff[yy,xx]=k
        for dy,dx,f in [(0,1,7),(1,-1,3),(1,0,5),(1,1,1)]:
            if yy+dy<a.shape[0] and 0<=xx+dx<a.shape[1]:buf[yy+dy,xx+dx]+=(v-pal[k])*f/16
    for n,idx in enumerate([dec,checker,bayer,diff]):
        img=pal[idx].astype(np.uint8);img[a==0]=[0,62,81]
        im=Image.fromarray(img).crop(Image.fromarray(a).getbbox())
        sheet.paste(im.resize((3*im.width,3*im.height),Image.Resampling.NEAREST),(240+i*465-im.width*3//2,402+n*354-im.height*3))
sheet.save('Eco_Threat_Icebergs_v23.png')
