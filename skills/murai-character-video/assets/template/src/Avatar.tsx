import {useEffect,useLayoutEffect,useRef,useState} from 'react';
import {continueRender,delayRender,staticFile} from 'remotion';
import bounds from './character-bounds.json';

type Point=[number,number];
type Hand={pivot:Point;polygon:Point[];degrees:number;phase?:number};
type Rig={file:string;mouth:Point;mouthWidth:number;mouthRotate?:number;hands:Hand[]};

export const POSES=['neutral','explain','think','point','greeting','palm-up','two-hands','thumbs-up','questioning','chest'];
export const RIGS:Record<string,Rig>={
 neutral:{file:'neutral.png',mouth:[.470,.284],mouthWidth:.080,hands:[]},
 explain:{file:'explain.png',mouth:[.590,.289],mouthWidth:.067,hands:[{pivot:[.216,.670],degrees:7,polygon:[[.018,.500],[.245,.500],[.245,.705],[.018,.705]]}]},
 think:{file:'think.png',mouth:[.465,.293],mouthWidth:.075,hands:[]},
 point:{file:'point.png',mouth:[.477,.287],mouthWidth:.077,hands:[{pivot:[.254,.483],degrees:4.2,polygon:[[.214,.261],[.240,.266],[.269,.329],[.276,.343],[.313,.347],[.329,.365],[.335,.412],[.321,.449],[.291,.487],[.251,.493],[.220,.470],[.216,.417],[.212,.389],[.223,.349]]}]},
 greeting:{file:'poses-v2/greeting.png',mouth:[.464,.284],mouthWidth:.094,hands:[{pivot:[.168,.487],degrees:8,polygon:[[.121,.455],[.122,.374],[.139,.314],[.158,.287],[.184,.278],[.211,.275],[.238,.289],[.251,.323],[.247,.357],[.270,.362],[.283,.378],[.270,.402],[.241,.431],[.224,.465],[.197,.493],[.158,.491]]}]},
 'two-hands':{file:'poses-v2/two-hands.png',mouth:[.460,.296],mouthWidth:.106,hands:[{pivot:[.223,.780],degrees:5,polygon:[[.057,.742],[.065,.699],[.070,.675],[.093,.667],[.139,.688],[.181,.711],[.229,.736],[.246,.770],[.237,.798],[.195,.811],[.143,.799],[.093,.780]]},{pivot:[.636,.785],phase:1.8,degrees:4.5,polygon:[[.603,.783],[.620,.752],[.658,.730],[.700,.706],[.753,.682],[.790,.680],[.818,.697],[.833,.719],[.814,.747],[.777,.775],[.727,.797],[.668,.805]]}]},
 'thumbs-up':{file:'poses-v2/thumbs-up.png',mouth:[.460,.296],mouthWidth:.104,hands:[{pivot:[.251,.637],degrees:4.5,polygon:[[.228,.589],[.248,.549],[.276,.510],[.286,.473],[.294,.459],[.311,.463],[.322,.481],[.320,.523],[.352,.525],[.370,.540],[.379,.563],[.374,.589],[.373,.613],[.347,.635],[.303,.646],[.265,.645],[.236,.630]]}]},
 'palm-up':{file:'poses-v2/palm-up.png',mouth:[.475,.283],mouthWidth:.085,hands:[{pivot:[.202,.586],degrees:5,polygon:[[.016,.497],[.030,.485],[.096,.506],[.096,.475],[.108,.462],[.125,.467],[.159,.495],[.185,.517],[.204,.548],[.212,.579],[.198,.603],[.175,.594],[.161,.575],[.115,.557],[.061,.535],[.025,.515]]}]},
 questioning:{file:'poses-v2/questioning.png',mouth:[.473,.284],mouthWidth:.084,mouthRotate:-10,hands:[{pivot:[.731,.675],degrees:5,polygon:[[.708,.658],[.718,.630],[.761,.606],[.828,.586],[.861,.579],[.879,.589],[.876,.607],[.850,.630],[.872,.632],[.881,.643],[.868,.659],[.835,.680],[.794,.696],[.754,.694],[.724,.681]]}]},
 chest:{file:'poses-v2/chest.png',mouth:[.474,.285],mouthWidth:.084,hands:[{pivot:[.459,.593],degrees:1,polygon:[[.446,.571],[.462,.542],[.480,.512],[.522,.487],[.533,.474],[.545,.475],[.543,.490],[.587,.477],[.615,.473],[.628,.481],[.644,.486],[.650,.497],[.643,.509],[.647,.517],[.639,.526],[.630,.530],[.627,.542],[.605,.555],[.593,.567],[.570,.584],[.529,.601],[.481,.617],[.463,.604]]}]},
};

const images=new Map<string,Promise<HTMLImageElement>>();
const image=(path:string)=>{
 if(!images.has(path))images.set(path,new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>reject(new Error('Cannot load '+path));img.src=staticFile('character/'+path);}));
 return images.get(path)!;
};

const polygon=(ctx:CanvasRenderingContext2D,points:Point[],w:number,h:number)=>{
 ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x*w,y*h):ctx.moveTo(x*w,y*h));ctx.closePath();
};

// Lip textures come from the already generated portraits. They are composited as
// video layers at render time; the original PNG files remain unchanged.
const lipTexture=(img:HTMLImageElement,cx:number,cy:number,mouthWidth:number)=>{
 const c=document.createElement('canvas');c.width=256;c.height=160;
 const x=c.getContext('2d')!; const cropW=img.naturalWidth*mouthWidth*1.65;
 const cropH=cropW*.625;
 x.drawImage(img,cx*img.naturalWidth-cropW/2,cy*img.naturalHeight-cropH/2,cropW,cropH,0,0,256,160);
 x.globalCompositeOperation='destination-in';x.save();x.translate(128,80);x.scale(1,.625);
 const g=x.createRadialGradient(0,0,0,0,0,128);g.addColorStop(0,'white');g.addColorStop(.68,'white');g.addColorStop(1,'transparent');
 x.fillStyle=g;x.fillRect(-128,-128,256,256);x.restore();return c;
};

type Assets={portrait:HTMLImageElement;closed:HTMLCanvasElement;open:HTMLCanvasElement};
export const Avatar=({pose,localFrame,alpha=1,still=false,openingOverride=0}:{pose:string;localFrame:number;alpha?:number;still?:boolean;openingOverride?:number})=>{
 const rig=RIGS[pose]??RIGS.neutral;
 const ref=useRef<HTMLCanvasElement>(null);
 const[assets,setAssets]=useState<Assets|null>(null);
 const[handle]=useState(()=>delayRender('Loading animated character '+pose));
 useEffect(()=>{
  let live=true;
  Promise.all([image(rig.file),image('neutral.png'),image('explain.png')]).then(([portrait,closed,open])=>{
   if(live)setAssets({portrait,closed:lipTexture(closed,.470,.284,.080),open:lipTexture(open,.590,.289,.067)});
   continueRender(handle);
  }).catch(e=>{continueRender(handle);throw e;});
  return()=>{live=false;};
 },[rig.file,handle]);
 const opening=still?0:Math.max(0,Math.min(1,openingOverride));
 useLayoutEffect(()=>{
  if(!assets||!ref.current)return;
  const c=ref.current; const ctx=c.getContext('2d')!;ctx.clearRect(0,0,c.width,c.height);
  const img=assets.portrait,w=img.naturalWidth,h=img.naturalHeight;
  // Normalize visible head-to-hem height, independently of transparent padding
  // and outstretched hands. Anchor every face at the same horizontal position.
  const box=bounds[pose as keyof typeof bounds]??bounds.neutral;
  const scale=650/(box[3]-box[1]);
  const left=450-rig.mouth[0]*w*scale,top=c.height-box[3]*scale;
  ctx.save();ctx.translate(left,top);ctx.scale(scale,scale);ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  ctx.drawImage(img,0,0);
  for(const hand of rig.hands){
   if(pose==='two-hands' && hand.phase===1.8)continue;
   const px=hand.pivot[0]*w,py=hand.pivot[1]*h;
   const phase=hand.phase??0;
   const beat=Math.sin(localFrame/8+phase)*.56+Math.sin(localFrame/21+phase)*.44;
   const angle=still?0:hand.degrees*beat*(.25+.75*Number(opening>0))*Math.PI/180;
   // Erase only the hand from its original position, then redraw it rotated
   // around the wrist. Restore a small cuff overlap to avoid joint seams.
   ctx.save();polygon(ctx,hand.polygon,w,h);ctx.globalCompositeOperation='destination-out';ctx.fill();ctx.restore();
   ctx.save();ctx.translate(px,py);ctx.rotate(angle);ctx.translate(-px,-py);polygon(ctx,hand.polygon,w,h);ctx.clip();ctx.drawImage(img,0,0);ctx.restore();
   ctx.save();ctx.beginPath();ctx.arc(px,py,w*.013,0,Math.PI*2);ctx.clip();ctx.drawImage(img,0,0);ctx.restore();
  }
  const mx=rig.mouth[0]*w,my=rig.mouth[1]*h;
  const boxW=rig.mouthWidth*w*1.65,boxH=boxW*.625;
  ctx.save();ctx.translate(mx,my);ctx.rotate((rig.mouthRotate??0)*Math.PI/180);
  ctx.drawImage(assets.closed,-boxW/2,-boxH/2,boxW,boxH);
  if(opening>.025){
   ctx.save();ctx.globalAlpha=Math.min(1,opening*1.8);
   const ow=boxW*(1-.08*opening),oh=boxH*(.55+.50*opening);
   ctx.drawImage(assets.open,-ow/2,-oh/2+opening*boxH*.04,ow,oh);ctx.restore();
  }
  ctx.restore();
  ctx.restore();
 },[assets,rig,opening,localFrame,pose,still]);
 return <canvas ref={ref} width={780} height={690} style={{position:'absolute',inset:0,width:'100%',height:'100%',opacity:alpha}}/>;
};

