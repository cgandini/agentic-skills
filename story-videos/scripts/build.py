# usage: python3 build.py <brand> <week> <key>  |  build.py <story-folder>  |  build.py --where <brand> <week> <key>   (prints the story folder)
# Builds <story>/build/ = a self-contained Hyperframes project (assets copied INSIDE it, relative paths) from:
#   template/composition.html + brands/<brand>/stories.json (all brand values) + story.json (texts, music) + captures/clip.mp4 + captures/taps.json
import json,sys,os,shutil,subprocess,html,glob,re
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
from sv_config import home,cfg_path,check_complete
REDES=home()
AUDIO_EXT=('.mp3','.m4a','.wav','.ogg','.flac','.aac')
def music_dir():
    d=cfg_path('music.dir')
    if not d or not os.path.isdir(d): sys.exit('Poné tu música en la carpeta music.dir de config.json (la carpeta tiene que existir y tener al menos un archivo de audio).')
    return d
def find_track(trk):
    if os.path.isabs(trk):
        if os.path.exists(trk): return trk
        sys.exit(f'No encuentro la pista: {trk}')
    d=music_dir(); files=sorted(f for f in os.listdir(d) if f.lower().endswith(AUDIO_EXT))
    if not files: sys.exit(f'Poné tu música en la carpeta music.dir de config.json: {d} no tiene archivos de audio ({", ".join(AUDIO_EXT)}).')
    exact=[f for f in files if f==trk or os.path.splitext(f)[0]==trk] or [f for f in files if trk.lower() in f.lower()]
    if not exact: sys.exit(f'No encuentro la pista "{trk}" en {d}. Archivos: {", ".join(files)}')
    return os.path.join(d,exact[0])
def resolve(a):
    if len(a)==1: return os.path.abspath(a[0])
    return f'{REDES}/weeks/{a[1]}/pieces/{a[0]}/_stories/{a[2]}'
def load_cfg(D):
    spec=json.load(open(f'{D}/story.json'))
    p=f'{REDES}/brands/{spec["brand"]}/stories.json'
    if not os.path.exists(p): sys.exit(f'No existe {p}. Copiá stories.example.json de la skill a esa ruta y completalo.')
    check_complete(p)
    return json.load(open(p))
def fontface(role,f,fname):
    ext=os.path.splitext(f['file'])[1].lstrip('.').lower(); fmt={'woff2':'woff2','woff':'woff','ttf':'truetype','otf':'opentype'}[ext]
    return f'@font-face{{font-family:"{f["family"]}";src:url("fonts/{fname}") format("{fmt}");font-weight:{f.get("weight",500)};}}'

# ---- optional camera track (story.json "camera"): pans/zooms INSIDE the frame. Absent = layout and output exactly as before.
def plan_camera(spec,tp,IW,IH):
    """Returns (keyframes, bounds) or (None,None). Keyframe: {t,dur,ease,s,tx,ty}; the layer (crop-sized, CSS px) is moved with x=tx,y=ty,scale=s."""
    cam=spec.get('camera')
    if not cam: return None
    if isinstance(cam,str): cam={'mode':cam}
    if isinstance(cam,list): cam={'keyframes':cam}
    cw,ch=tp['cropw'],tp['croph']; pv=tp.get('preview'); dur=tp['duration']
    smin=max(IW/cw,IH/ch)                       # zoom floor: the view never shows outside the crop
    def view(x,y,w,h):                          # region to CONTAIN -> {s,tx,ty,cx,cy}
        s=max(min(IW/w,IH/h),smin); vw,vh=IW/s,IH/s
        vx=min(max(x+w/2-vw/2,0),cw-vw); vy=min(max(y+h/2-vh/2,0),ch-vh)
        return {'s':s,'tx':-vx*s,'ty':-vy*s,'cx':vx+vw/2,'cy':vy+vh/2}
    full=view(0,0,cw,ch)
    def named(r):
        if r=='full' or r is None: return full
        if r=='preview':
            if not pv: return full
            w=pv['w']*cam.get('preview_pad',1.0); h=w*IH/IW; return view(pv['x']+pv['w']/2-w/2,pv['y']+pv['h']/2-h/2,w,h)
        return view(r['x'],r['y'],r['w'],r.get('h',r['w']*IH/IW))
    move=cam.get('move',0.5); ease=cam.get('ease','power2.inOut'); kfs=[]
    if cam.get('keyframes'):                    # manual: {t, rect:{x,y,w,h}|"preview"|"full", dur?, ease?}; rect in crop CSS px
        for k in sorted(cam['keyframes'],key=lambda k:k['t']):
            v=named(k.get('rect','full')); kfs.append({'t':k['t'],'dur':k.get('dur',move),'ease':k.get('ease',ease),**{a:v[a] for a in ('s','tx','ty')}})
        if not kfs or kfs[0]['t']>0: kfs.insert(0,{'t':0,'dur':0,'ease':'none','s':full['s'],'tx':full['tx'],'ty':full['ty']})
        return kfs
    if cam.get('mode')!='auto': sys.exit('story.json camera: use "auto", a keyframes list or {mode,keyframes}')
    # auto: tap -> zoom to a box around the tap(s); between taps (or after the last) -> the live preview, large
    z0,zmax,zmin=cam.get('zoom',2.1),cam.get('max_zoom',2.4),cam.get('min_zoom',1.5); margin=cam.get('margin',90)
    lead,hold,gapmax=cam.get('lead',0.6),cam.get('hold_after',0.55),cam.get('cluster_gap',1.6); via=cam.get('via_preview_gap',2.3)
    taps=sorted(tp['taps'],key=lambda x:x['t']); groups=[]
    def fit(pts):                               # scale at which the taps (+margin) fit the view
        x0=min(p['x'] for p in pts)-margin; x1=max(p['x'] for p in pts)+margin; y0=min(p['y'] for p in pts)-margin; y1=max(p['y'] for p in pts)+margin
        return min(IW/(x1-x0),IH/(y1-y0)),(x0,y0,x1-x0,y1-y0)
    for t in taps:
        if groups and t['t']-groups[-1][-1]['t']<gapmax and fit(groups[-1]+[t])[0]>=zmin*smin: groups[-1].append(t)
        else: groups.append([t])
    cur=full; kfs=[{'t':0,'dur':0,'ease':'none','s':full['s'],'tx':full['tx'],'ty':full['ty']}]; free=0.0   # free = earliest start of the next move
    def go(t,v,why):
        nonlocal cur,free
        if abs(v['s']-cur['s'])<1e-3 and abs(v['tx']-cur['tx'])<2 and abs(v['ty']-cur['ty'])<2: return
        t=max(t,free); d=min(move,max(0.3,dur-t)); kfs.append({'t':round(t,3),'dur':d,'ease':ease,'s':v['s'],'tx':v['tx'],'ty':v['ty']}); cur=v; free=t+d+0.25
    for i,g in enumerate(groups):
        sfit,(rx,ry,rw,rh)=fit(g); s=min(z0*smin,sfit,zmax*smin); s=max(s,zmin*smin)
        cx=sum(p['x'] for p in g)/len(g); cy=sum(p['y'] for p in g)/len(g)
        if len(g)>1: cx,cy=rx+rw/2,ry+rh/2
        w=IW/s; v=view(cx-w/2,cy-(IH/s)/2,w,IH/s)
        go(g[0]['t']-lead,v,'tap'); t1=g[-1]['t']
        nxt=groups[i+1][0]['t'] if i+1<len(groups) else None
        if nxt is None: ok=dur-t1>=hold+move+0.5
        else: ok=nxt-t1>=via
        if ok: go(t1+hold,named('preview'),'preview')
    return kfs

def main():
    a=sys.argv[1:]
    if a and a[0]=='--where': print(resolve(a[1:])); return
    D=resolve(a); spec=json.load(open(f'{D}/story.json')); cfg=load_cfg(D)
    if not str(cfg['status']).startswith('ready'): sys.exit(f'El status de stories.json es "{cfg["status"]}": completá lo que falta y poné "ready".')
    th=cfg['theme']
    for r_ in th['fonts'].values(): r_['file']=os.path.expanduser(r_['file'])
    if th.get('logo'): th['logo']=os.path.expanduser(th['logo'])
    cv=cfg['canvas']; safe=cfg['safe']; au=cfg['audio']
    tp=json.load(open(f'{D}/captures/taps.json')); dur=tp['duration']
    if not cfg['duration']['min']<=dur<=cfg['duration']['max']: sys.exit(f'La duración ({dur}s) está fuera del rango de stories.json: {cfg["duration"]}')
    W,H=cv['width'],cv['height']; MARGIN=72
    inner=W-2*MARGIN-20; IH=round(inner*tp['croph']/tp['cropw'])
    text_top=safe['top']+95; frame_top=text_top+355
    camera=bool(spec.get('camera'))
    if camera: IH=H-safe['bottom']-frame_top-20      # camera mode: the frame runs down to the bottom safe zone (as large as the canvas allows under the texts); the crop is shown through it
    bleed=bool(th['frame'].get('to_bottom'))        # theme.frame.to_bottom: the frame runs to the bottom edge of the canvas and is cut flat there (rounded top corners only)
    if bleed: IH=H-frame_top-10                     # inner box from frame_top+10 to the canvas bottom; the recording fills it (cover, top-aligned: cropped, never stretched)
    # optional footnote (story.json "footnote": "text" | {text,from,to}): small centred line just above the bottom safe zone; the frame's bottom shrinks just enough to clear it
    fn=spec.get('footnote'); foot_css=foot_html=foot_js=''
    if fn:
        fn={'text':fn} if isinstance(fn,str) else fn
        FH,FGAP,FSIZE=56,18,42; foot_top=H-safe['bottom']-FH
        if bleed:   # the frame owns the bottom: the footnote moves to the logo row, right-aligned (the chip slot; a story uses one or the other)
            if any(t.get('chip') for t in spec['texts']): sys.exit('footnote and chip share the logo row when theme.frame.to_bottom is set: use one of them')
            foot_css=(f'#nota{{position:absolute;left:{MARGIN}px;right:{MARGIN}px;top:{safe["top"]+12}px;height:50px;display:flex;align-items:center;justify-content:flex-end;text-align:right;'
                      f'font-family:"{th["fonts"]["body"]["family"]}",sans-serif;font-weight:{th["fonts"]["body"].get("weight",500)};font-size:32px;line-height:50px;letter-spacing:0.01em;color:{th["ink"]};white-space:nowrap;opacity:0;z-index:9}}')
        else:
            IH=min(IH,foot_top-FGAP-20-frame_top)
            foot_css=(f'#nota{{position:absolute;left:{MARGIN}px;right:{MARGIN}px;top:{foot_top}px;height:{FH}px;display:flex;align-items:center;justify-content:center;text-align:center;'
                      f'font-family:"{th["fonts"]["body"]["family"]}",sans-serif;font-weight:{th["fonts"]["body"].get("weight",500)};font-size:{FSIZE}px;line-height:{FH}px;letter-spacing:0.01em;color:{th["ink"]};white-space:nowrap;opacity:0;z-index:9}}')
        foot_html=f'\n    <div id="nota">{html.escape(fn["text"])}</div>'
        f0=float(fn.get('from',0)); f1=fn.get('to')
        foot_js=f'tl.fromTo("#nota", {{ opacity: 0, y: 10 }}, {{ opacity: 0.8, y: 0, duration: 0.3, ease: "power2.out" }}, {f0});\n    '
        if f1 is not None and float(f1)<dur-0.2: foot_js+=f'tl.to("#nota", {{ opacity: 0, duration: 0.2, ease: "none" }}, {float(f1)-0.2});\n    '
    if not bleed and frame_top+IH+20>H-safe['bottom']: print(f'WARNING: frame bottom {frame_top+IH+20} is inside the bottom safe zone ({H-safe["bottom"]}); crop shorter',file=sys.stderr)
    B=f'{D}/build'; shutil.rmtree(B,ignore_errors=True); os.makedirs(f'{B}/fonts')
    shutil.copy(f'{D}/captures/clip.mp4',f'{B}/rec.mp4'); gs=f'{HERE}/template/gsap.min.js'
    if not os.path.exists(gs): sys.exit('Falta GSAP: corré scripts/setup.sh una vez (lo baja de npm).')
    shutil.copy(gs,f'{B}/gsap.min.js')
    for role in ('title','body'):
        if not os.path.exists(th['fonts'][role]['file']): sys.exit(f'No encuentro la tipografía de theme.fonts.{role}.file: {th["fonts"][role]["file"]}')
    if th.get('logo'):
        ext=os.path.splitext(th['logo'])[1]; shutil.copy(th['logo'],f'{B}/logo{ext}')
        logo_html=f'<img id="logo" src="logo{ext}" alt="{html.escape(cfg["brand"])}" />'
    else:   # no logo file: draw theme.logo_text (a string, or {text,cursor,cursor_color,font,weight,letter_spacing_em}) in the title/body font
        lt=th.get('logo_text') or cfg['brand']
        if isinstance(lt,str): lt={'text':lt}
        role=lt.get('font','title'); fam=th['fonts'][role]['family']; wt=lt.get('weight',th['fonts'][role].get('weight',600)); ls=lt.get('letter_spacing_em',-0.02)
        cur=f'<span style="color:{lt.get("cursor_color",th["accent"])}">{html.escape(lt["cursor"])}</span>' if lt.get('cursor') else ''
        logo_html=f'<div id="logo" class="logotext" style="font-family:\'{fam}\',sans-serif;font-weight:{wt};letter-spacing:{ls}em">{html.escape(lt["text"])}{cur}</div>'
    ff=[]
    for role in ('title','body'):
        f=th['fonts'][role]; fname=f'{role}{os.path.splitext(f["file"])[1]}'; shutil.copy(f['file'],f'{B}/fonts/{fname}'); ff.append(fontface(role,f,fname))
    json.dump({'width':W,'height':H,'fps':cv['fps'],'duration':dur},open(f'{B}/hyperframes.json','w'))
    key=os.path.basename(D)
    open(f'{B}/meta.json','w').write(json.dumps({'id':f'{spec["brand"]}-story-{key}','name':f'{spec["brand"]} story {key}','createdAt':'2026-01-01T00:00:00.000Z'}))
    els=[];texts=[];chips=False
    for i,t in enumerate(spec['texts']):
        at=round(dur-t['last'],2) if t.get('last') else t['at']; fin=t.get('fin')
        cls='t'+(' free' if t.get('free') else '')+(' chip' if t.get('chip') else '')
        topcss=f';top:{text_top+t["top"]}px' if 'top' in t else ''   # optional per-text vertical offset (px from the text zone top)
        if t.get('chip'): chips=True
        els.append(f'<div id="t{i}" class="{cls}" style="font-size:{t.get("size",88)}px{topcss}"><span>{html.escape(t["txt"]).replace(chr(10),"<br>")}</span></div>')
        texts.append({'at':at,'fin':fin})
    taps=[x for x in tp['taps'] if 0<=x['x']<=tp['cropw'] and 0<=x['y']<=tp['croph']]
    paid=spec.get('paid') or tp.get('paid',[])    # story.json "paid" overrides the windows recorded with h.paidOn()/paidOff()
    labels=cfg.get('labels') or {}
    camkfs=plan_camera(spec,{**tp,'taps':taps},inner,IH) if camera else None
    if camkfs:
        print('camera keyframes:'); [print('  t=%.2f dur=%.2f zoom=%.2f x=%.0f y=%.0f'%(k['t'],k['dur'],k['s']*tp['cropw']/inner,-k['tx']/k['s'],-k['ty']/k['s'])) for k in camkfs]
        def s_at(t):   # camera scale in effect at time t (target scale of the last started move), to size tap ripples to 76 px on screen
            cur=camkfs[0]['s']
            for k in camkfs:
                if k['t']<=t+1e-6: cur=k['s']
            return cur
        taps=[{**x,'s':round(s_at(x['t']),4)} for x in taps]
    c={'textos':texts,'taps':taps,'paid':paid if labels else [],'dur':dur,'cw':tp['cropw'],'inner':inner}
    if bleed and not camera:   # cover, top-aligned: one scale for both axes; a crop wider than the box loses its sides (warned), never squashed
        k=max(inner/tp['cropw'],IH/tp['croph']); c['k']=round(k,5); c['ox']=round((inner-tp['cropw']*k)/2,2)
        if tp['cropw']*k>inner+1: print(f'WARNING: crop {tp["cropw"]}x{tp["croph"]} is wider than the {inner}x{IH} box: {round(tp["cropw"]*k-inner)} px of its sides are cut; record it taller (aspect {inner}:{IH})',file=sys.stderr)
    if camkfs: c['cam']=camkfs
    if camkfs:
        cwp,chp=tp['cropw'],tp['croph']
        camcss=(f'#cam{{position:absolute;left:{MARGIN+10}px;top:{frame_top+10}px;width:{inner}px;height:{IH}px;border-radius:{max(th["frame"]["radius"]-10,0)}px;overflow:hidden;z-index:5;background:#fff}}'
                f'#layer{{position:absolute;left:0;top:0;width:{cwp}px;height:{chp}px;transform-origin:0 0;will-change:transform}}'
                '#layer #rec{left:0;top:0;width:100%;height:100%;border-radius:0;object-fit:fill}'
                '#layer #toques{left:0;top:0;width:100%;height:100%;border-radius:0;overflow:visible}')
        rec_html=('<div id="cam"><div id="layer"><video id="rec" class="clip" src="rec.mp4" data-start="0" data-duration="%s" data-track-index="0" muted playsinline></video>'
                  '<div id="toques" data-layout-allow-overflow></div></div></div>')%dur
    else:
        camcss=''
        rec_html=('<video id="rec" class="clip" src="rec.mp4" data-start="0" data-duration="%s" data-track-index="0" muted playsinline></video>\n    <div id="toques" data-layout-allow-overflow></div>')%dur
    if chips:   # chips get their own slot: a pill on the logo row, right-aligned (never in the text zone). Overrides the base .t.chip rule of the template; only emitted when a chip exists
        camcss+=(f'.t.chip{{top:{safe["top"]+12}px;height:50px;align-items:center;justify-content:flex-end}}'
                 f'.t.chip span{{height:50px;padding:0 24px;font-size:26px;letter-spacing:.02em;font-weight:{th["fonts"]["body"].get("weight",500)}}}')
    if bleed:   # flat cut at the canvas bottom: no bottom border, no bottom corners (frame, recording, ripples, camera window)
        camcss+=('#marco{border-bottom:0;border-bottom-left-radius:0;border-bottom-right-radius:0}'
                 '#rec,#toques,#cam{border-bottom-left-radius:0;border-bottom-right-radius:0}')
        if not camera: camcss+='#rec{object-position:50% 0}'
    camcss+=foot_css; rec_html+=foot_html
    rep={'__CAMCSS__':camcss,'__REC_HTML__':rec_html,'__FOOTJS__':foot_js,'__DUR__':str(dur),'__TEXTS__':'\n'.join(els),'__CFG__':json.dumps(c),'__IH__':str(IH),'__OH__':str(H-frame_top if bleed else IH+20),
     '__W__':str(W),'__H__':str(H),'__MARGIN__':str(MARGIN),'__LOGO_TOP__':str(safe['top']+12),'__TEXT_TOP__':str(text_top),'__FRAME_TOP__':str(frame_top),'__FRAME_LEFT__':str(MARGIN),
     '__INNER_LEFT__':str(MARGIN+10),'__INNER_TOP__':str(frame_top+10),'__INNER_W__':str(inner),'__FRAME_W__':str(W-2*MARGIN),'__FRAME_RADIUS__':str(th['frame']['radius']),'__INNER_RADIUS__':str(max(th['frame']['radius']-10,0)),
     '__BG__':th['bg'],'__INK__':th['ink'],'__ACCENT__':th['accent'],'__FRAME_BG__':th['frame']['bg'],'__FRAME_BORDER__':th['frame'].get('border','rgba(255,255,255,.18)'),
     '__PILL_BG__':th['pill']['bg'],'__PILL_INK__':th['pill']['ink'],'__PILL_LABEL__':html.escape(labels.get('paid','')),'__PILL_TOP__':str(frame_top+24),
     '__TITLE_FAMILY__':th['fonts']['title']['family'],'__TITLE_WEIGHT__':str(th['fonts']['title'].get('weight',600)),'__BODY_FAMILY__':th['fonts']['body']['family'],'__BODY_WEIGHT__':str(th['fonts']['body'].get('weight',500)),
     '__FONTFACE__':'\n'.join(ff),'__LOGO_HTML__':logo_html,'__LANG__':cfg['language'].split('-')[0],'__BRAND__':cfg['brand'],
     '__MUSIC_VOL__':str(au['music_volume']),'__CLICK_VOL__':str(au['click_volume'])}
    s=open(f'{HERE}/template/composition.html').read()
    for k,v in rep.items(): s=s.replace(k,v)
    left=re.findall(r'__[A-Z_]+__',s)
    if left: sys.exit(f'unresolved placeholders: {set(left)}')
    open(f'{B}/index.html','w').write(s)
    # music: trimmed with a 0.5 s fade in and a 3 s fade out
    m=spec['music']; trk=m['track']
    srcm=find_track(trk)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ss',str(m['start']),'-i',srcm,'-t',f'{dur:.3f}','-af',f'afade=t=in:st=0:d=0.5,afade=t=out:st={dur-3:.2f}:d=3','-c:a','libmp3lame','-q:a','2',f'{B}/music.mp3'],check=True)
    # click track: one soft click at each real tap
    ck=[x['t'] for x in tp['taps']]
    if ck:
        inputs=[];filt=[];mix=''
        for n,t in enumerate(ck):
            ms=int(round(t*1000)); inputs+=['-i',f'{HERE}/template/click.mp3']; filt.append(f'[{n}:a]adelay={ms}|{ms}[c{n}];'); mix+=f'[c{n}]'
        fc=''.join(filt)+f'{mix}amix=inputs={len(ck)}:normalize=0,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[o]'
        subprocess.run(['ffmpeg','-loglevel','error','-y']+inputs+['-filter_complex',fc,'-map','[o]','-c:a','libmp3lame','-b:a','128k',f'{B}/clicks.mp3'],check=True)
    else:
        subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{dur:.3f}','-c:a','libmp3lame',f'{B}/clicks.mp3'],check=True)
    print('built',B,'dur',dur,'taps in crop',len(taps),'paid',paid)
if __name__=='__main__': main()
