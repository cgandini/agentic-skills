# usage: python3 sheet.py <brand> <week> <key> [video]  |  sheet.py <story-folder> [video]   -> out/<key>-sheet.png
# One frame per ~1 s with the safe-zone guides in red (read it before showing the owner of the brand: texts must sit between the lines).
import subprocess,sys,os,json,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from build import resolve,load_cfg
from PIL import Image,ImageDraw
a=sys.argv[1:]
if len(a)==1 or (len(a)==2 and os.path.isfile(a[1])): D=resolve(a[:1]); vid=a[1] if len(a)==2 else None
else: D=resolve(a[:3]); vid=a[3] if len(a)>3 else None
key=os.path.basename(D); cfg=load_cfg(D); vid=vid or f'{D}/out/{key}.mp4'
H=cfg['canvas']['height']; guides=(cfg['safe']['top'],H-cfg['safe']['bottom'])
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',vid]))
n=int(dur); cols=8; rows=(n+cols-1)//cols; tw,th=270,480
sheet=Image.new('RGB',(cols*(tw+6)+6,rows*(th+6)+6),(30,30,30)); tmp=os.path.join(tempfile.gettempdir(),f'sheet-{key}.png')
for i in range(n):
    t=i+0.5 if i else 0.2
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ss',str(t),'-i',vid,'-frames:v','1',tmp],check=True)
    im=Image.open(tmp).convert('RGB').resize((tw,th),Image.LANCZOS); d=ImageDraw.Draw(im)
    for y in guides: d.line([(0,y*th/H),(tw,y*th/H)],fill=(255,0,0),width=1)
    d.rectangle([0,0,44,12],fill=(0,0,0)); d.text((2,1),f'{t:.1f}s',fill=(255,255,0))
    sheet.paste(im,(6+(i%cols)*(tw+6),6+(i//cols)*(th+6)))
out=f'{D}/out/{key}-sheet.png'; sheet.save(out); print(out)
