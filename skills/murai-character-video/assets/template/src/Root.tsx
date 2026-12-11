import {AbsoluteFill,Audio,Composition,Sequence,interpolate,staticFile,useCurrentFrame} from 'remotion';
import {Avatar,POSES} from './Avatar';
import {ExplainUI,isDarkLayout,type Item} from './ExplainUI';
import config from '../config.json';
import raw from './timeline.json';
import envelope from './speech-envelope.json';
type Line={text:string;displayText:string;audio:string;start:number;frames:number};
type Scene={id:string;title:string;kicker:string;kind:string;pose:string;from:number;duration:number;visual:{items:Item[];note?:string};lines:Line[]};
const timeline=raw as {fps:number;durationInFrames:number;scenes:Scene[]};
const ink='#173D48',paper='#F7F4EC';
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
 const dark=isDarkLayout(scene.kind);
 return <AbsoluteFill style={{background:dark?'#0B2437':'#F5F9FC',color:ink,fontFamily:font}}><AbsoluteFill style={{opacity}}>
  <ExplainUI kind={scene.kind} title={scene.title} kicker={scene.kicker} items={scene.visual.items} frame={f} starts={scene.lines.map(l=>l.start)} note={scene.visual.note} duration={scene.duration} index={index} total={timeline.scenes.length} series={config.seriesLabel} episode={config.episodeLabel}/>
  <Portrait pose={pose} opening={envelope.frames[scene.from+f]??0} frame={f}/>
  {active?<div style={{position:'absolute',left:88,right:398,bottom:58,minHeight:108,background:ink,borderRadius:20,padding:'22px 30px',boxSizing:'border-box',color:'white',fontSize:35,lineHeight:1.55,fontWeight:700,textAlign:'center',whiteSpace:'pre-line'}}>{active.displayText}</div>:null}
  <div style={{position:'absolute',left:88,bottom:18,right:88,fontSize:17,color:dark?'#C4DCE8':'#4A6378'}}>出典：{config.sourceLabel}　{config.sourceUrl}　｜　説明用の図解・合成音声</div>
 </AbsoluteFill>{scene.lines.map(l=><Sequence key={l.audio} from={l.start} durationInFrames={l.frames} layout="none"><Audio src={staticFile(l.audio)}/></Sequence>)}</AbsoluteFill>;
};
const Explainer=()=> <AbsoluteFill>{timeline.scenes.map((scene,index)=><Sequence key={scene.id} from={scene.from} durationInFrames={scene.duration}><SceneView scene={scene} index={index}/></Sequence>)}</AbsoluteFill>;
const AvatarSmoke=()=>{const f=useCurrentFrame();return <AbsoluteFill style={{background:paper}}><Portrait pose={POSES[Math.floor(f/30)%POSES.length]} opening={.5+.45*Math.sin(f/3)} frame={f}/></AbsoluteFill>;};
export const Root=()=> <><Composition id="Explainer" component={Explainer} width={1920} height={1080} fps={30} durationInFrames={timeline.durationInFrames}/><Composition id="AvatarSmoke" component={AvatarSmoke} width={1920} height={1080} fps={30} durationInFrames={300}/></>;
