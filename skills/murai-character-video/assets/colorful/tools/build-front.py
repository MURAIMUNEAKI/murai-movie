from PIL import Image,ImageDraw
import numpy as np
from functools import lru_cache
from pathlib import Path
folder=Path(__file__).resolve().parents[1]/'public/front'
sheetposes=Image.open(folder/'poses.png').convert('RGBA')
speech=Image.open(folder/'speech.png').convert("RGB")

@lru_cache(155)
def avatar(p,h,m=0,r=False,blink=False):
 x=p%2*627;y=p//2*627
 im=sheetposes.crop((x,y,x+627,y+619))
 d=ImageDraw.Draw(im)
 cx=[300,269,301,276][p];cy=[211,211,210,210][p]
 if blink:
  for u in (cx-30,cx+30):
   d.ellipse((u-16,143,u+16,158),'#efb383');d.arc((u-15,145,u+15,155),0,180,'#502b1b',2)
 if m:
  # Speech texture with fixed corners and mobile lower lip
  a=m/12
  w=54-(7 if r else 1)*a
  gap=2+10*a
  yy,xx=np.mgrid[-16:26,-40:40]
  tx=642+xx*307/w
  ty=np.interp(yy,[-16,-1-a,1+gap,8+gap,26],[726,821,882,948,991])
  mask=np.clip((1-(xx/40)**4-((yy-3)/20)**2)*2.4,0,1)
  src=np.asarray(speech.crop((300,720,983,1000)),dtype=float)
  u=tx-300;v=ty-720
  ix=u.astype(int);iy=v.astype(int)
  sample=sum(src[iy+j,ix+i]*((1-abs(u-ix-i))*(1-abs(v-iy-j)))[:,:,None] for i in (0,1) for j in (0,1))
  sample[:,:,1:]+=np.minimum(12,np.maximum(0,(sample[:,:,0:1]-sample[:,:,1:2]-50)*.22))
  patch=(cx-40,cy-16,cx+40,cy+26)
  base=np.array(im.crop(patch),dtype=float)
  alpha=mask[:,:,None]*min(1,m/2)
  base[:,:,:3]+=alpha*(sample.clip(0,255)-base[:,:,:3])
  im.paste(Image.fromarray(base.astype('uint8')),patch)
 if p!=2:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 return im.resize((round(h*627/619),h),Image.Resampling.LANCZOS)

if __name__=='__main__':
 for p,x in enumerate([327,358,301,351]):
  for b in (0,1):avatar(p,619,0,False,b).save(folder/f'body{p}-{b}.png')
  atlas=Image.new('RGBA',(80*12,84))
  for j in range(2):
   for m in range(1,13):
    y=[211,211,210,210][p]
    atlas.paste(avatar(p,619,m,j).crop((x-40,y-16,x+40,y+26)),((m-1)*80,j*42))
  atlas.save(folder/f'lips{p}.png')
