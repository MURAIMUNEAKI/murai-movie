import {AbsoluteFill,Audio,Composition,Sequence,interpolate,staticFile,useCurrentFrame} from 'remotion';
import {Avatar,POSES} from './Avatar';
import config from '../config.json';
import raw from './timeline.json';
import envelope from './speech-envelope.json';
type Line={text:string;displayText:string;audio:string;start:number;frames:number};
type Scene={id:string;title:string;kicker:string;kind:string;pose:string;from:number;duration:number;visual:{items:{label:string;detail:string}[];note?:string};lines:Line[]};
const timeline=raw as {fps:number;durationInFrames:number;scenes:Scene[]};
const ink='#173D48',teal='#177A7D',gold='#E7BA61',paper='#F7F4EC';
const font='"Yu Gothic",Meiryo,sans-serif';
const Portrait=({pose,opening,frame}:{pose:string;opening:number;frame:number})=><div style={{position:'absolute',right:41,bottom:55,width:390,height:345}}>
 <div style={{position:'absolute',left:89,right:29,bottom:0,height:272,borderRadius:'50% 50% 24px 24px',background:'linear-gradient(145deg,#DCEAE0,#C5DCD2)'}}/>
 <Avatar pose={pose} localFrame={frame} openingOverride={opening}/>
</div>;
const SceneView=({scene,index}:{scene:Scene;index:number})=>{
 const f=useCurrentFrame();
 const active=scene.lines.find(l=>f>=l.start&&f<l.start+l.frames);
 const li=Math.max(0,scene.lines.filter(l=>f>=l.start).length-1);
 const pose=li===0?scene.pose:POSES[(index*3+li*2)%POSES.length];
 const opacity=interpolate(f,[0,10,scene.duration-9,scene.duration-1],[0,1,1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 const columns=scene.visual.items.length===4?2:scene.visual.items.length;
 return <AbsoluteFill style={{background:paper,color:ink,fontFamily:font}}><AbsoluteFill style={{opacity}}>
  <div style={{position:'absolute',left:0,right:0,top:0,height:14,background:ink}}/>
  <div style={{position:'absolute',left:88,top:54,right:88,display:'flex',justifyContent:'space-between',fontSize:25,fontWeight:700,color:'#6D7D72',letterSpacing:2}}><span>{config.seriesLabel}</span><span>{config.episodeLabel} / {String(index+1).padStart(2,'0')}</span></div>
  <div style={{position:'absolute',left:88,right:88,top:110,height:1,background:'#D8D8CB'}}/>
  <div style={{position:'absolute',left:88,top:150,fontSize:27,color:teal,fontWeight:800}}>{scene.kicker}</div>
  <div style={{position:'absolute',left:88,top:208,width:1530,fontSize:68,lineHeight:1.23,fontWeight:800,whiteSpace:'pre-line'}}>{scene.title}</div>
  <div style={{position:'absolute',left:88,top:430,width:1400}}><div style={{display:'grid',gridTemplateColumns:`repeat(${columns},1fr)`,gap:24,minHeight:330}}>{scene.visual.items.map((item,i)=><div key={i} style={{background:i%2?'#E5ECE2':'#DFECE5',borderRadius:24,padding:28,borderTop:`7px solid ${i===0?gold:teal}`}}><div style={{fontSize:36,fontWeight:800}}>{item.label}</div><div style={{fontSize:30,color:'#536E68',lineHeight:1.6,marginTop:25,whiteSpace:'pre-line',overflowWrap:'anywhere'}}>{item.detail}</div></div>)}</div><div style={{fontSize:22,color:'#6D7D72',marginTop:18}}>{scene.visual.note}</div></div>
  <Portrait pose={pose} opening={envelope.frames[scene.from+f]??0} frame={f}/>
  {active?<div style={{position:'absolute',left:88,right:398,bottom:58,minHeight:108,background:ink,borderRadius:20,padding:'22px 30px',boxSizing:'border-box',color:'white',fontSize:35,lineHeight:1.55,fontWeight:700,textAlign:'center',whiteSpace:'pre-line'}}>{active.displayText}</div>:null}
  <div style={{position:'absolute',left:88,bottom:18,right:88,fontSize:17,color:'#819188'}}>出典：{config.sourceLabel}　{config.sourceUrl}　｜　説明用の図解・合成音声</div>
 </AbsoluteFill>{scene.lines.map(l=><Sequence key={l.audio} from={l.start} durationInFrames={l.frames} layout="none"><Audio src={staticFile(l.audio)}/></Sequence>)}</AbsoluteFill>;
};
const Explainer=()=> <AbsoluteFill>{timeline.scenes.map((scene,index)=><Sequence key={scene.id} from={scene.from} durationInFrames={scene.duration}><SceneView scene={scene} index={index}/></Sequence>)}</AbsoluteFill>;
const AvatarSmoke=()=>{const f=useCurrentFrame();return <AbsoluteFill style={{background:paper}}><Portrait pose={POSES[Math.floor(f/30)%POSES.length]} opening={.5+.45*Math.sin(f/3)} frame={f}/></AbsoluteFill>;};
export const Root=()=> <><Composition id="Explainer" component={Explainer} width={1920} height={1080} fps={30} durationInFrames={timeline.durationInFrames}/><Composition id="AvatarSmoke" component={AvatarSmoke} width={1920} height={1080} fps={30} durationInFrames={300}/></>;
