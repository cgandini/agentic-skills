# usage: python3 clip.py <brand> <week> <key>  |  clip.py <story-folder>
# captures/frames.json -> captures/clip.mp4 (crop of the source, CFR 30 fps) + captures/taps.json (taps and paid windows relative to the clip start)
import json,sys,subprocess,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from build import resolve,load_cfg
D=resolve(sys.argv[1:]); C=f'{D}/captures'
cfg=load_cfg(D); fps=cfg['canvas']['fps']
d=json.load(open(f'{C}/frames.json')); fr=d['frames']; m=d['marks']
t0=m['start']; t1=m['end']; dur=t1-t0
CX,CY,CW,CH=[d['crop'][k] for k in ('x','y','w','h')]   # crop in CSS px, set per story (keep the editor AND the phone preview)
DSF=d.get('dsf',1)   # >1 (sharp mode): frames are already the crop at device px (record.cjs), so no crop/downscale here
# one concat segment per screencast frame, each lasting until the next frame: the screencast is variable-rate, this makes it constant-rate
lines=[]
for i,f in enumerate(fr):
    a=max(f['t'],t0); b=min(fr[i+1]['t'] if i+1<len(fr) else t1,t1)
    if b>a: lines.append((f['file'],b-a))
pre=[f for f in fr if f['t']<=t0]   # the frame already on screen at t0 must open the clip
if pre and (not lines or lines[0][0]!=pre[-1]['file']):
    k=fr.index(pre[-1]); lines.insert(0,(pre[-1]['file'],fr[k+1]['t']-t0 if k+1<len(fr) else 0.04))
open(f'{C}/concat.txt','w').write(''.join(f"file '{f}'\nduration {x:.5f}\n" for f,x in lines)+f"file '{lines[-1][0]}'\n")
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',f'{C}/concat.txt','-vf',(f'fps={fps},crop={CW}:{CH}:{CX}:{CY},scale=1090:-2:flags=lanczos,format=yuv420p' if DSF==1 else f'fps={fps},format=yuv420p'),'-t',f'{dur:.3f}','-c:v','libx264','-crf','14','-preset','slow','-r',str(fps),'-g',str(fps),f'{C}/clip.mp4'],check=True)
taps=[{'t':round(x['t']-t0,3),'x':round(x['x']-CX,1),'y':round(x['y']-CY,1)} for x in d['taps'] if t0<=x['t']<=t1]
paid=[[round(max(a,t0)-t0,3),round(min(b,t1)-t0,3)] for a,b in d.get('paid',[]) if b>t0 and a<t1]
pv=d.get('preview')   # live-preview box in crop CSS px (for camera "auto"); None when the source has no child frame
pv={'x':round(pv['x']-CX,1),'y':round(pv['y']-CY,1),'w':round(pv['width'],1),'h':round(pv['height'],1)} if pv else None
json.dump({'duration':round(dur,3),'cropw':CW,'croph':CH,'taps':taps,'paid':paid,'dsf':DSF,'preview':pv},open(f'{C}/taps.json','w'))
print(D.split('/')[-1],'dur',round(dur,2),'taps',len(taps),'paid',paid)
