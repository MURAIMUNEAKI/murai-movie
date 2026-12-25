import {AbsoluteFill,Audio,Composition,Sequence,Img,staticFile,useCurrentFrame,spring} from 'remotion';
import raw from './timeline.json';
import env from './speech-envelope.json';
import phones from './phones.json';
const colors=[['#390092','#a52aff','#ffdf22'],['#003780','#00babc','#cfff26'],['#981249','#ff4250','#fff139'],['#2027aa','#775aff','#65ffed'],['#006455','#00bc78','#ffed32'],['#8c2009','#ff7612','#ffff77'],['#371386','#fa1781','#ffe43c']];
import config from '../config.json';
type Scene={title:string;kicker:string;from:number;duration:number;variant?:number;gesture?:number;graph?:boolean;chart?:string;art?:number;artAt?:number;sheet?:string;visual:{items:{label:string}[]};lines:{audio:string;text:string;frames:number;start:number}[]};
const t=raw as unknown as {durationInFrames:number;scenes:Scene[]};
const words=t.scenes.map(s=>s.title.split('\n'));
const chips=t.scenes.map(s=>s.visual.items.map(v=>v.label));
const pop=(f:number)=>spring({fps:30,frame:Math.max(0,f),config:{damping:13,stiffness:175,mass:.8}});
const clamp=(x:number)=>Math.max(0,Math.min(1,x));
const graph=(s?:Scene)=>!!(s?.graph||s?.chart);
const strength=(n:number)=>{
 const ph=phones[n],amp=env.frames[n];
 if(!amp||!ph||['m','p','b','pau','cl'].includes(ph))return 0;
 const weight:Record<string,number>={a:1,i:.36,u:.34,e:.72,o:.82,N:.12};
 return (.35+.65*amp)*(weight[ph]??.22);
};
function Presenter({index,f,g}:{index:number;f:number;g:number}){
 const s=t.scenes[index],small=graph(s);
 const p=[0,1,2,3].includes(s.gesture??-1)?s.gesture!:(s.gesture===-1?0:[0,1,2,0,1,0,3][index%7]);
 const u=small?0:clamp(Math.min(graph(t.scenes[index-1])?f/12:1,graph(t.scenes[index+1])?(s.duration-f-1)/12:1));
 const z=u*u*(3-2*u),h=Math.floor(380+380*z),w=Math.round(h*627/619);
 const m=strength(g)?Math.round(12*(.22*strength(g-1)+.56*strength(g)+.22*strength(g+1))):0;
 const blink=Math.abs((g+25)%109-54)<=1?1:0;
 return <div style={{position:'absolute',left:Math.round(1693-188*z-w/2),top:940-h,width:627,height:619,transformOrigin:'0 0',transform:'scale('+w/627+','+h/619+')'}}>
 <Img src={staticFile('front/body'+p+'-'+blink+'.png')} style={{position:'absolute',inset:0}}/>
 {m>0&&<div style={{position:'absolute',overflow:'hidden',left:[327,358,301,351][p]-40,top:p<2?195:194,width:80,height:42}}>
 <Img src={staticFile('front/lips'+p+'.png')} style={{position:'absolute',left:80*(1-m),top:['o','u'].includes(phones[g])?-42:0}}/></div>}
 </div>;
}
function reveal(i:number,j:number,k:number,n:number,f:number){
 const t=f-k*10-(i===4?Math.abs(j-(n-1)/2)*3:i===5?(n-1-j)*1.7:j*1.7);
 const z=pop(t),d=1-z;
 const pulse=1+.065*Math.exp(-Math.pow((f-46-k*32-j*3)/4,2));
 const transforms=[
 `translateY(${d*135}px) rotate(${d*(j%2?26:-26)}deg) scale(${z})`,
 `translateX(${-340*d}px) skewX(${d*32}deg)`,
 `translateY(${185*d}px) scale(${.7+.3*z},${z})`,
 `perspective(680px) rotateX(${-100*d}deg)`,
 `translateX(${(j-(n-1)/2)*65*d}px) scale(${1+.95*d})`,
 `translateY(${-160*d}px) rotate(${18*d}deg)`,
 `translateY(${(j%2?1:-1)*180*d}px) rotateY(${d*90}deg) scale(${z})`];
 return {opacity:clamp(t/5),transform:transforms[i]+' scale('+pulse+')',transformOrigin:i===3?'50% 85%':'center'};
}
function Tags({i,f,c,index}:{i:number,f:number,c:string,index:number}){
return <div style={{position:'absolute',top:672,left:78,display:'flex',gap:18}}>
{chips[index].map((v,j)=>{
 const t=f-30-j*(i===2?29:15),z=pop(t),d=1-z;
 const dark='#130d39',fill=j%2?c:'white';
 const designs=[
 {borderRadius:14,boxShadow:'0 9px 0 '+dark},
 {clipPath:'polygon(0 0,92% 0,100% 50%,92% 100%,0 100%,7% 50%)',padding:'18px 44px'},
 {borderRadius:100,border:'6px solid '+dark,boxShadow:'0 7px 0 '+dark},
 {borderLeft:'14px solid '+c,borderRight:'14px solid '+c,background:dark,color:'white',transform:'skew(-6deg)'},
 {border:'8px double '+dark,borderRadius:'32px 0',padding:'12px 26px'},
 {clipPath:'polygon(4% 0,100% 0,96% 100%,0 100%)',padding:'16px 56px',background:dark,color:c,borderBottom:'8px solid '+c},
 {borderRadius:10,border:'5px solid '+dark,boxShadow:'10px 10px 0 '+c,transform:'rotate(-3deg)'}
 ];
 const motion=[`scale(${z})`,`translateX(${-150*d}px)`,`translateY(${110*d}px) rotate(${-20*d}deg)`,`scaleX(${z})`,`rotate(${d*30}deg) scale(${z})`,`translateX(${-350*d}px)`,`scale(${1+.8*d})`][i];
 return <div key={j} style={{opacity:clamp(t/6),transform:motion,transformOrigin:'center',filter:i===1||i===5?'drop-shadow(4px 7px 0 #180d3980)':undefined}}>
 <div style={{background:fill,color:dark,fontSize:Math.min(52,Math.floor(890/Math.max(1,chips[index].join("").length))),padding:'14px 23px',...designs[i]}}>{v}</div></div>
})}</div>}

function View({index,cover=false}:{index:number,cover?:boolean}){
 const frame=useCurrentFrame(),f=cover?95:frame,s=t.scenes[index],i=s.variant??index%7,g=s.from+f,[a,b,c]=colors[i],line=s.lines.find(l=>f>=l.start&&f<l.start+l.frames);
 const topic=cover?-1:(s.art??-1);
 const elapsed=f-(s.artAt??Math.min(65,Math.floor(s.duration*.35)));
 const u=topic<0?0:clamp(elapsed/15);
 const move=u*u*(3-2*u);
 const below=i===2||i===5;
 const art=pop(elapsed-7),side=below?435:510;
 const box=below?440:515;
 const artIntro=[
  'translateX('+(-480*(1-art))+'px)',
  'translateY('+(140*(1-art))+'px) rotate('+(-12*(1-art))+'deg)',
  'scale('+art+')',
  'rotate('+(18*(1-art))+'deg) scale('+art+')'
 ][topic];
 const pattern=['repeating-conic-gradient(from '+f*.22+'deg at 30% 67%,#fff2 0deg 7deg,transparent 7deg 16deg)','repeating-linear-gradient(120deg,#fff2 0 18px,transparent 18px 90px)','radial-gradient(#fff4 5px,transparent 6px)','repeating-radial-gradient(circle at 30% 48%,transparent 0 80px,#fff2 81px 98px)','linear-gradient(#fff2 3px,transparent 3px),linear-gradient(90deg,#fff2 3px,transparent 3px)','repeating-linear-gradient(45deg,#fff2 0 35px,transparent 35px 130px)','repeating-conic-gradient(from '+(-f*.3)+'deg at 50% 80%,#fff2 0deg 5deg,transparent 5deg 15deg)'][i];
 return <AbsoluteFill style={{background:`linear-gradient(${120+f*.23}deg,${a} 10%,${b} 90%)`,color:'white',fontFamily:'"Yu Gothic","Meiryo",sans-serif',fontWeight:1000}}>
 <AbsoluteFill style={{inset:-250,width:2420,height:1580,backgroundImage:pattern,backgroundSize:i===2?'47px 47px':i===4?'110px 110px':'auto',backgroundPosition:[0,3,1,0,2,-3,0][i]*f+'px '+(i===4?f*3:0)+'px',transform:i===4?'perspective(900px) rotateX(38deg)':i===3?'scale('+(1+f*.003)+')':'none'}}/>
 <Presenter index={index} f={f} g={cover?-100:g}/>
 {s.chart?<Img src={staticFile(s.chart)} style={{position:'absolute',left:48,top:90,width:1414,height:802,objectFit:'contain'}}/>:<>
 <div style={{position:'absolute',left:78,top:90,background:'#100c39',padding:'12px 32px',fontSize:42,borderLeft:'13px solid '+c,transform:'rotate(-2deg)'}}>{s.kicker}</div>
 {topic>=0&&elapsed>7&&<div style={{position:'absolute',left:43,top:below?190:226,width:box,height:box,opacity:clamp((elapsed-7)/9),transform:artIntro,transformOrigin:'50% 75%',filter:'drop-shadow(0 11px 0 #150a4d60)',overflow:'hidden'}}>
 <Img src={staticFile(s.sheet||'topics.png')} style={{width:'200%',position:'absolute',left:topic%2?'-100%':0,top:topic>=2?'-100%':0}}/></div>}
 <AbsoluteFill style={{transformOrigin:'0 0',transform:`translate(${side*move}px,${(below?147:164)*move}px) scale(${1-(below ? .32:.39)*move})`}}>
 {words[index].map((row,k)=><div key={k} style={{position:'absolute',left:70,top:193+k*205,display:'flex',color:k?c:'white',fontSize:Math.min(k?188:166,1185/row.length),lineHeight:1.2,letterSpacing:1,WebkitTextStroke:'15px #160d36',paintOrder:'stroke fill',textShadow:'0 11px 0 #160d36, 4px 15px 0 #14072870',transform:'rotate(-2deg)'}}>{[...row].map((x,j)=><span key={j} style={{paintOrder:'stroke fill',...reveal(i,j,k,row.length,f)}}>{x}</span>)}</div>)}
 { !below && <Tags index={index} i={i} f={f} c={c}/> }
 </AbsoluteFill>
 {below && <Tags index={index} i={i} f={f} c={c}/>}
 </>}{!cover&&line&&<div style={{position:'absolute',bottom:49,left:0,right:0,background:'#10082cf7',boxShadow:'inset 0 4px 0 '+c,padding:'0 32px',fontSize:Math.min(50,Math.floor(1810/line.text.length)),lineHeight:'91px',whiteSpace:'nowrap',textAlign:'center'}}>{line.text}</div>}
 <div style={{position:'absolute',bottom:0,width:'100%',background:'#120c33',padding:'9px 70px',fontSize:22}}>{cover?config.episodeLabel:['出典　'+config.sourceLabel,config.episodeLabel,config.credit].filter(Boolean).join('　｜　')}</div>
 <div style={{position:'absolute',height:9,width:100*(cover?0:g-intro)/(t.durationInFrames-intro)+'%',background:c}}/>
 <AbsoluteFill style={{background:c,transform:'skewX(-20deg) translateX('+(140-(cover||index===t.scenes.length-1?0:140)*clamp((f-s.duration+9)/9))+'%)'}}/>
 {!cover&&s.lines.map(l=><Sequence key={l.audio} from={l.start} durationInFrames={l.frames} layout="none"><Audio volume={1.38} src={staticFile(l.audio)}/></Sequence>)}</AbsoluteFill>
}
const intro=t.scenes[0].from;
const Film=()=> <AbsoluteFill>
 {intro>0&&<Sequence from={0} durationInFrames={intro}><Thumbnail/></Sequence>}
 {t.scenes.map((s,i)=><Sequence key={i} from={s.from} durationInFrames={s.duration}><View index={i}/></Sequence>)}{config.bgm&&<Sequence from={intro}><Audio loop src={staticFile(config.bgm)} volume={local=>{const f=local+intro;let d=100;for(const s of t.scenes)for(const l of s.lines){let n=f-s.from-l.start;d=Math.min(d,Math.max(-n,n-l.frames,0))}return (.19+.23*clamp(d/17))*clamp((t.durationInFrames-1-f)/13)}}/></Sequence>}</AbsoluteFill>;
const Thumbnail=()=> <AbsoluteFill><Img src={staticFile(config.thumbnail)} style={{width:'100%',height:'100%',objectFit:'cover'}}/></AbsoluteFill>;
export const Root=()=> <>
 <Composition id="Explainer" component={Film} width={1920} height={1080} fps={30} durationInFrames={t.durationInFrames}/>
 <Composition id="Thumbnail" component={Thumbnail} width={1920} height={1080} fps={30} durationInFrames={1}/>
</>;

