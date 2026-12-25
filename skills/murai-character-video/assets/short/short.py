from PIL import Image,ImageDraw,ImageFont
import math,sys,json,subprocess,wave,os
import numpy as np
from functools import lru_cache
W,H=1080,1920
navy='#102852';white='#ffffff';gold='#ffdf47';red='#dd3549';blue='#1466cd';teal='#008579'
@lru_cache(None)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
def txt(im,x,y,s,n,c=navy,w=1800,edge=0,stroke=navy):
 d=ImageDraw.Draw(im);f=font(n)
 if f.getlength(s)>w:f=font(int(n*w/f.getlength(s)))
 a,b,u,v=d.textbbox((0,0),s,font=f)
 d.text((x-(a+u)/2,y-(b+v)/2),s,c,font=f,stroke_width=edge,stroke_fill=stroke)
def box(im,b,r,c):ImageDraw.Draw(im).rounded_rectangle(b,r,c)
def mix():
 voice=np.zeros(N*800,np.float32)
 for s in sc:
  for l in s['lines']:
   w=wave.open('public/'+l['audio']);v=np.frombuffer(w.readframes(w.getnframes()),'<i2');off=(s['from']+l['start'])*800;voice[off:off+len(v)]=v
 voice*=25500/max(abs(voice))
 w=wave.open('public/music.wav');b=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype('f')
 fade=np.linspace(0,1,24000)[:,None];b[:24000]*=fade;b[-24000:]*=1-fade
 bgm=np.tile(b,(N*1600//len(b)+1,1))[:N*1600-9600];fadeout=min(96000,len(bgm));bgm[-fadeout:]*=np.linspace(1,0,fadeout)[:,None]
 gain=np.interp(np.arange(N*1600)/1600,np.arange(N),np.convolve(np.array(env)>0,np.ones(16)/16,'same')).astype('f')
 mix=np.repeat(voice,2)[:,None]*np.ones((1,2),'f');mix[9600:]+=bool(cfg.get("bgm"))*bgm*(.135-.06*gain[9600:,None])
 print('peak',abs(mix).max(),flush=True)
 with wave.open('mix.wav','wb') as f:f.setparams((2,2,48000,0,'NONE',''));f.writeframes(mix.clip(-32000,32000).astype('<i2').tobytes())

cfg=json.load(open('config.json',encoding='utf-8-sig'))
cover=cfg['cover']
from runpy import run_path
avatar=run_path('tools/build-front.py')['avatar']
def paste(im,a,x,y):im.paste(a,(int(x),int(y)),a)
@lru_cache(8)
def bg(i):
 c=['#2944ac','#005886','#533296','#b43928','#006e65','#302582'][i%6]
 im=Image.new('RGB',(W,H),c);d=ImageDraw.Draw(im,'RGBA')
 for j in range(-16,16):
  x=j*160
  d.polygon([(x,0),(x+80,0),(x-880,H),(x-960,H)],(255,255,255,10))
 for j in range(5):d.ellipse((550-j*68,-430-j*68,1480+j*68,500+j*68),outline=(255,255,255,17),width=5)
 d.rectangle((0,1430,W,H),navy);d.rectangle((0,1430,W,1438),gold)
 return im
def thumb():
 im=bg(0).copy()
 box(im,(78,156,1002,319),22,'#d82036');txt(im,540,237,cover[0],108,white,884,4,'#9b1929')
 txt(im,540,495,cover[1],215,gold,967,12)
 txt(im,540,736,cover[2],160,white,890,9)
 a=avatar(0,930);paste(im,a,(W-a.width)//2,925)
 box(im,(49,1590,1031,1785),32,red);txt(im,540,1685,cover[3],118,white,891,5)
 im.save('public/thumbnail.jpg',quality=95)
if 'thumb' in sys.argv:thumb();quit()
def get(n):return json.load(open('src/'+n+'.json',encoding='utf8'))
tl=get('timeline');sc=tl['scenes'];N=tl['durationInFrames'];env=get('speech-envelope')['frames'];phones=get('phones')
def small(s):return bool(s.get('graph') or s.get('bars') or s.get('count') or s.get('chart'))
@lru_cache(14)
def panel(i,t,k):
 s=sc[i];im=bg(i).copy();d=ImageDraw.Draw(im);q=1-(1-t/24)**3
 box(im,(65,122,552,201),39,navy);txt(im,308,161,s['kicker'],42,white,447)
 txt(im,848,161,f'{i+1:02}  /  {len(sc):02}',39,white)
 if not small(s):
  txt(im,512,339,s['title'],123,white,926,7)
  txt(im,508,556+round(58*(1-q)),s['headline'],round(154*(.87+.13*q)),gold,935,9)
  txt(im,510,710,s.get('note',''),45,white,895)
 else:
  txt(im,503,316,s['title'],99,white,898,5)
  box(im,(48,432,955,1034),46,white)
  if s.get('bars'):
   rows=s['bars'];assert len(rows)==2 and min(v for _,v in rows)>=0
   top=max(1,max(v for _,v in rows))
   for j,(label,v) in enumerate(rows):
    y=544+j*263
    txt(im,252,y,label,44,navy,332)
    txt(im,680,y,f'{v:,}'+s.get('unit',''),68,[blue,red][j],434)
    box(im,(107,y+69,890,y+155),13,'#e7eef6')
    if v*q:box(im,(107,y+69,108+int(781*q*v/top),y+155),12,[blue,red][j])
  elif s.get('count'):
   n=s['count'];assert 1<=n<=35
   for j in range(round(n*q)):
    x=168+(j%7)*110;y=528+j//7*104
    d.ellipse((x-18,y-34,x+18,y+2),teal);box(im,(x-32,y+6,x+32,y+39),12,teal)
  elif s.get('chart'):
   a=Image.open('public/'+s['chart']).convert('RGBA');a.thumbnail((865,572));paste(im,a,502-a.width//2,733-a.height//2)
  else:txt(im,502,730,s['headline'],110,navy,844)
  art=s['lines'][max(0,k)].get('artFile')
  if art:
   a=Image.open('public/'+art).convert('RGBA');a.thumbnail((450,320));paste(im,a,316-a.width//2,1230-a.height//2)
  else:
   txt(im,316,1164,s.get('label',''),58,white,493);txt(im,316,1300,s.get('value',''),95,gold,525,4)
 if k>=0:
  line=s['lines'][k];v=line['text'];cut=line.get('cut')
  if not cut and len(v)>15:
   choices=[j for j in range(1,len(v)) if v[j] not in '、。！？）」％' and not (v[j-1].isdigit() and v[j].isdigit())]
   cut=min(choices,key=lambda j:abs(j-len(v)/2)-(4 if v[j-1] in '、。' else 0),default=len(v)//2)
  rows=[v[:cut],v[cut:]] if cut else [v]
  for j,part in enumerate(rows):txt(im,495,1557+90*j-45*(len(rows)-1),part,60,white,901)
 txt(im,492,1745,'出典　'+cfg['sourceLabel'],30,'#c5daef',897)
 return im
def frame(i,t):
 s=sc[i];g=s['from']+t;k=next((j for j,l in enumerate(s['lines']) if l['start']<=t<l['start']+l['frames']),-1)
 im=panel(i,min(t,24),k).copy()
 z=0 if small(s) else max(0,min(1,t/12 if i and small(sc[i-1]) else 1,(s['duration']-t-1)/12 if i+1<len(sc) and small(sc[i+1]) else 1));z=z*z*(3-2*z)
 h=round(340+340*z)
 def strength(n):
  if n<0 or n>=N or not env[n] or phones[n] in ('','m','p','b','pau','cl'):return 0
  return (.35+.65*env[n])*dict(a=1,i=.36,u=.34,e=.72,o=.82,N=.12).get(phones[n],.22)
 m=round(12*(.22*strength(g-1)+.56*strength(g)+.22*strength(g+1))) if strength(g) else 0
 a=avatar(s['gesture'],h,m,phones[g] in ('o','u'),abs((g+25)%109-54)<=1)
 paste(im,a,round(763-260*z-a.width/2),1430-h)
 ImageDraw.Draw(im).rectangle((0,0,1080*g/N,12),gold)
 return im
print('Duration',N/30,'seconds. Target',cfg['targetSeconds'])
assert tl['fps']==30 and sc[0]['from']==6 and len(env)==len(phones)==N
if 'check' in sys.argv:
 shots=[(i,l) for i,s in enumerate(sc) for l in s['lines']]
 im=Image.new('RGB',(1080,480*((len(shots)+3)//4)))
 for j,(i,l) in enumerate(shots):
  im.paste(frame(i,l['start']+min(41,l['frames']//2)).resize((270,480)),(270*(j%4),480*(j//4)))
 im.save('out/preview.jpg',quality=94)
else:
 mix()
 proc=subprocess.Popen([sys.argv[1],'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','mix.wav','-c:v','libx264','-threads','6','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','out/short.mp4'],stdin=subprocess.PIPE)
 for j in range(6):proc.stdin.write(Image.open('public/thumbnail.jpg').tobytes())
 for i,s in enumerate(sc):
  for t in range(s['duration']):proc.stdin.write(frame(i,t).tobytes())
 proc.stdin.close();assert proc.wait()==0
