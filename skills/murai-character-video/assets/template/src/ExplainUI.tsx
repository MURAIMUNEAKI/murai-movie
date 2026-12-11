import type {CSSProperties,ReactNode} from 'react';
import {AbsoluteFill,Easing,interpolate} from 'remotion';

export type Item={label:string;detail:string;amount?:number;cue?:number};
type Props={kind:string;title:string;kicker:string;items:Item[];frame:number;starts:number[];note?:string;duration:number;index:number;total:number;series:string;episode?:string};
const navy='#132B43', mint='#58DCC3', gold='#EBC376', muted='#466075';
const row:CSSProperties={display:'flex',alignItems:'center'};
const base:CSSProperties={position:'absolute',left:88,top:345,width:1370};
const shadow='0 13px 35px #0c2d4817';
const colors=['#8FB8DB',gold,mint];
const easing=Easing.out(Easing.cubic);
const progress=(f:number,at:number)=>interpolate(f,[at,at+20],[0,1],{easing,extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const reveal=(f:number,at:number,x=0,y=22):CSSProperties=>{
 const p=progress(f,at);
 return {opacity:p,transform:'translate('+x*(1-p)+'px,'+y*(1-p)+'px)'};
};

export const isDarkLayout=(kind:string)=>['cover','flow','budget'].includes(kind);

export function ExplainUI({kind,title,kicker,items,frame:f,starts,note,duration,index,total,series,episode}:Props){
 const second=starts[1]??Math.min(52,duration-24);
 const cue=(item:Item,fallback:number)=>item.cue===undefined?fallback:(starts[item.cue]??fallback);
 const dark=isDarkLayout(kind);
 const accent=dark?mint:'#116E65';
 const foreground=dark?'#F6FAFF':navy;
 const bg=kind==='budget'?'linear-gradient(135deg,#0B2838,#12444A)'
  :dark?'linear-gradient(133deg,#0B192D,#173B55)'
  :'linear-gradient(135deg,#F8FBFE,#E5F0F1)';
 let art:ReactNode;
 const cards=!['cover','compare','flow','document','budget','check'].includes(kind);
 if(kind==='cover'||kind==='compare'||cards){
   const intro=kind==='cover';
   const compare=kind==='compare';
   art=<div style={{...base,top:intro?402:355,display:'grid',gridTemplateColumns:'repeat('+items.length+',1fr)',gap:30}}>
    {items.map((item,i)=><div key={item.label} style={{...reveal(f,cue(item,compare&&i===1?second-6:23+i*12),intro?0:i===0?-42:42,intro?22:0),padding:34,boxSizing:'border-box',height:intro?243:360,borderRadius:25,boxShadow:shadow,borderTop:'7px solid '+(intro?colors[i]:i===0?'#158777':'#607AB1'),background:intro?'#CCE5FF13':i===0?'#D9F3EC':'#EDF1FC'}}>
     
     <div style={{fontSize:intro?49:46,fontWeight:900,margin:'12px 0 24px',color:intro?colors[i]:navy}}>{item.label}</div>
     <div style={{fontSize:33,lineHeight:1.5}}>{item.detail}</div>
    </div>)}
   </div>;
 } else if(kind==='flow'){
   const defaults=[23,Math.floor(second*.55),second-4,Math.floor((duration+second)/2)-8];
   const cues=items.map((item,i)=>cue(item,defaults[i]??i*32));
   const fill=cues.slice(1).reduce((a,c)=>a+progress(f,c),0)/Math.max(1,cues.length-1);
   art=<div style={{...base,top:397}}>
    <div style={{position:'absolute',top:49,left:1370/(2*items.length),right:1370/(2*items.length),height:7,borderRadius:7,background:'#A5D9F049'}}><div style={{height:'100%',width:fill*100+'%',borderRadius:7,background:mint}}/></div>
    <div style={{display:'grid',gridTemplateColumns:'repeat('+items.length+',1fr)'}}>
     {items.map((item,i)=><div key={item.label} style={{...reveal(f,cues[i]),textAlign:'center'}}>
      <div style={{margin:'0 auto 30px',display:'grid',placeItems:'center',width:102,height:102,borderRadius:'50%',background:i===2?gold:mint,color:navy,fontSize:42,fontWeight:900}}>{i+1}</div>
      <strong style={{fontSize:52}}>{item.label}</strong><p style={{fontSize:28,color:'#C5E2ED'}}>{item.detail}</p>
     </div>)}
    </div>
   </div>;
 } else if(kind==='document'){
   art=<div style={{...base,...reveal(f,16),top:318,background:'#FFF',border:'1px solid #C7D8E4',borderRadius:24,boxShadow:shadow,padding:'23px 33px',boxSizing:'border-box'}}>
    <div style={{...row,justifyContent:'space-between',borderBottom:'2px solid #D3E1EC',padding:'4px 14px 18px',fontSize:28,fontWeight:850}}><span>文書の見本</span><span style={{color:muted,fontSize:23}}>{note}</span></div>
    {items.map((item,i)=>{
     const activeLine=Math.max(0,starts.filter(start=>f>=start).length-1);
     const on=item.cue===undefined?(f<second?i===1:i>=2):item.cue===activeLine;
     return <div key={item.label} style={{...row,...reveal(f,25+i*7,18,0),minHeight:77,marginTop:11,padding:'0 17px',borderLeft:'6px solid '+(on?'#198876':'transparent'),borderRadius:12,background:on?'#DDF5EE':'#F3F7FC'}}>
      <strong style={{width:203,fontSize:31}}>{item.label}</strong><span style={{fontSize:30}}>{item.detail}</span>
     </div>;
    })}
   </div>;
 } else if(kind==='budget'){
   const totalAmount=items[0]?.amount??0;
   const segments=items.slice(1).map(item=>Math.max(0,item.amount??0));
   const scale=Math.max(totalAmount,segments.reduce((a,b)=>a+b,0),1);
   art=<div style={{...base,...reveal(f,17),background:'#CBEFFF10',border:'1px solid #BCFFED50',borderRadius:24,padding:33,boxSizing:'border-box'}}>
    <div style={{...row,justifyContent:'space-between',fontSize:33,fontWeight:850}}><span>{items[0]?.label}　{items[0]?.detail}</span><span style={{fontSize:24,color:'#C0E3EB'}}>{note}</span></div>
    <div style={{...row,margin:'30px 0',height:77,overflow:'hidden',background:'#34616A',borderRadius:13}}>
     {segments.map((w,i)=><div key={i} style={{width:w/scale*100*progress(f,cue(items[i+1],second+i*11))+'%',height:'100%',background:colors[i]}}/>)}
    </div>
    <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:23}}>
     {items.slice(1).map((item,i)=><div key={item.label} style={{...reveal(f,cue(item,second+5+i*11)),borderTop:'5px solid '+colors[i],borderRadius:15,padding:'19px 23px',background:'#C4E9FF12'}}>
      <div style={{fontSize:27,color:'#CBE3EA'}}>{item.label}</div><strong style={{fontSize:61,color:colors[i]}}>{item.detail}</strong>
     </div>)}
    </div>
   </div>;
 } else {
   const cues=[24,Math.floor(second*.68),second+5];
   art=<div style={{...base,display:'grid',gap:18}}>
    {items.map((item,i)=>{
     const at=cue(item,cues[i]??i*20);
     const p=progress(f,at+15);
     return <div key={item.label} style={{...row,...reveal(f,at,-26,0),minHeight:107,borderRadius:18,gap:25,padding:'0 26px',background:'#FFF',boxShadow:shadow}}>
      <div style={{display:'grid',placeItems:'center',width:63,height:63,borderRadius:16,background:'#D7F2EB',color:'#0D6F5D',fontSize:43,fontWeight:900}}><span style={{opacity:p,transform:'scale('+(0.6+0.4*p)+')'}}>✓</span></div>
      <strong style={{width:515,fontSize:38}}>{item.label}</strong><span style={{fontSize:29,color:muted}}>{item.detail}</span>
     </div>;
    })}
   </div>;
 }
 return <AbsoluteFill style={{background:bg,color:foreground,overflow:'hidden'}}>
   <div style={{position:'absolute',width:530,height:530,top:172+f*.075,right:-30,borderRadius:'50%',border:'1px solid #77BDD13F',boxShadow:'0 0 0 52px #70B8D00D, 0 0 0 116px #70B8D00A'}}/>
   <div style={{position:'absolute',top:0,left:0,height:8,width:(index+f/duration)/total*100+'%',background:accent}}/>
   <div style={{...row,position:'absolute',left:88,right:88,top:50,justifyContent:'space-between',fontSize:24,fontWeight:750,color:dark?'#B8D2E2':muted,borderBottom:'1px solid #7D9CAD70',paddingBottom:22}}><span>{series}</span><span>{episode ? episode+' / ' : ''}{String(index+1).padStart(2,'0')} / {String(total).padStart(2,'0')}</span></div>
   <div style={{position:'absolute',left:88,top:149,fontSize:28,fontWeight:850,letterSpacing:2,color:accent,...reveal(f,2)}}>{kicker}</div>
   <div style={{position:'absolute',left:88,top:205,width:1670,fontSize:title.includes('\n')?46:kind==='cover'?92:72,letterSpacing:-2,lineHeight:1.18,whiteSpace:'pre-line',fontWeight:900,...reveal(f,8)}}>{title}</div>
   {art}
   {note&&cards&&<div style={{position:'absolute',left:88,top:746,width:1370,fontSize:22,color:muted}}>{note}</div>}
 </AbsoluteFill>;
}

