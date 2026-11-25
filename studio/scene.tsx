import React, {useLayoutEffect, useRef} from 'react';
import {AbsoluteFill, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Entrance, WordReveal} from '../vendor/motion/examples/src/components/Motion';
import {SHOTS} from './shot-index';
import {MainComposition} from '../vendor/shotcraft/workbench/src/preview/Composition';
import type {ProjectData} from '../vendor/shotcraft/workbench/src/types';

export type SceneProps = {
  kind: string; title?: string; subtitle?: string; eyebrow?: string; footer?: string;
  width: number; height: number; fps: number; duration: number;
  image?: string; items?: string[]; shot?: string; replacements?: Record<string,string>;
  brand?: {background?:string; primary?:string; accent?:string; text?:string};
  project?: ProjectData;
};
const defaults = {background:'#101C30', primary:'#3478F6', accent:'#D4AF62', text:'#F7F5EF'};
const fontCss = `@font-face{font-family:Inter;src:url('${staticFile('fonts/Inter.ttf')}');font-weight:100 900}
@font-face{font-family:'Space Mono';src:url('${staticFile('fonts/SpaceMono-Bold.ttf')}');font-weight:700}
@font-face{font-family:'Playfair Display';src:url('${staticFile('fonts/PlayfairDisplay.ttf')}');font-weight:100 900}`;

const FitText: React.FC<{text:string;size:number;style?:React.CSSProperties}> = ({text,size,style}) => {
  const ref=useRef<HTMLDivElement>(null);
  useLayoutEffect(()=>{
    const e=ref.current; if(!e)return;
    let s=size; e.style.fontSize=`${s}px`;
    while((e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)&&s>22){s-=2;e.style.fontSize=`${s}px`;}
  },[text,size]);
  return <div ref={ref} style={{fontSize:size,lineHeight:1.12,overflowWrap:'anywhere',maxHeight:'100%',...style}}>{text}</div>;
};

const ShotScene:React.FC<SceneProps> = props => {
  const frame=useCurrentFrame(), ref=useRef<HTMLDivElement>(null);
  const shot=SHOTS[props.shot as keyof typeof SHOTS];
  useLayoutEffect(()=>{
    if(!ref.current)return;
    const walker=document.createTreeWalker(ref.current,NodeFilter.SHOW_TEXT);
    const nodes:Node[]=[];while(walker.nextNode())nodes.push(walker.currentNode);
    for(const n of nodes){const value=n.textContent??'';const next=props.replacements?.[value];if(next!==undefined)n.textContent=next;}
  },[frame,props.replacements]);
  if(!shot)throw new Error(`Unknown shot: ${props.shot}`);
  const Comp=shot.component;
  const scale=Math.min(props.width/1920,props.height/1080);
  return <AbsoluteFill ref={ref} style={{justifyContent:'center',alignItems:'center',background:defaults.background}}>
    <div style={{width:1920,height:1080,position:'absolute',transform:`scale(${scale})`}}>
      <Sequence width={1920} height={1080} layout="none">
        <Comp/>
      </Sequence>
    </div>
  </AbsoluteFill>;
};

export const Scene:React.FC<SceneProps> = props => {
  const frame=useCurrentFrame(); const {width:w,height:h,durationInFrames}=useVideoConfig();
  const brand={...defaults,...props.brand}; const vertical=h>w;
  const u=Math.min(w,h)/1080, margin=78*u;
  const title=props.title??'', subtitle=props.subtitle??'';
  const exit=interpolate(frame,[durationInFrames-10,durationInFrames-1],[1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
  if(props.kind==='shot')return <><style>{fontCss}</style><ShotScene {...props}/></>;
  if(props.kind==='timeline')return <><style>{fontCss}</style><MainComposition project={props.project!}/></>;
  return <AbsoluteFill style={{background:brand.background,color:brand.text,fontFamily:'Inter',padding:margin,overflow:'hidden'}}>
    <style>{fontCss}</style>
    <div style={{position:'absolute',height:6*u,top:0,left:0,width:interpolate(frame,[0,20],[0,w],{extrapolateRight:'clamp'}),background:brand.primary}}/>
    <AbsoluteFill style={{opacity:exit,padding:margin,justifyContent:'center'}}>
      {props.eyebrow&&<div style={{fontSize:25*u,fontWeight:650,letterSpacing:3*u,color:brand.accent,marginBottom:30*u}}>{props.eyebrow.toUpperCase()}</div>}
      {props.kind==='image'||props.kind==='web' ? <>
        {title&&<div style={{fontWeight:750,fontSize:(vertical?66:72)*u,marginBottom:30*u,lineHeight:1.1}}>{title}</div>}
        <Entrance><div style={{width:'100%',height:vertical?h*.43:h*.58,border:`1px solid ${brand.primary}66`,borderRadius:18*u,overflow:'hidden',background:'#FFFFFF'}}>
          <Img src={props.image!} style={{width:'100%',height:'100%',objectFit:'contain'}}/>
        </div></Entrance>
        {subtitle&&<div style={{fontSize:31*u,lineHeight:1.4,marginTop:32*u,color:'#B9C5D8'}}>{subtitle}</div>}
      </>:props.kind==='steps'?<>
        <FitText text={title} size={76*u} style={{fontWeight:750,maxHeight:h*.22,marginBottom:42*u}}/>
        <div style={{display:'flex',flexDirection:vertical?'column':'row',gap:24*u}}>
          {(props.items??[]).map((text,i)=><Entrance key={i} delay={i*8} style={{flex:1}}><div style={{padding:32*u,borderTop:`3px solid ${brand.primary}`,background:'#17273F',minHeight:vertical?130*u:200*u,borderRadius:12*u}}>
            <div style={{color:brand.accent,fontSize:24*u,marginBottom:18*u}}>{String(i+1).padStart(2,'0')}</div>
            <FitText text={text} size={39*u} style={{fontWeight:650,maxHeight:150*u}}/>
          </div></Entrance>)}
        </div>
      </>:<>
        {props.kind==='quote'&&<div style={{color:brand.accent,fontFamily:'Playfair Display',fontSize:160*u,lineHeight:.5,marginBottom:35*u}}>“</div>}
        <Entrance><FitText text={title} size={(vertical?96:112)*u} style={{fontWeight:760,letterSpacing:-2*u,maxHeight:h*.43}}/></Entrance>
        {subtitle&&<div style={{marginTop:36*u,maxWidth:vertical?'100%':'82%'}}><WordReveal text={subtitle} delay={12} per={3} style={{justifyContent:'flex-start',fontSize:34*u,lineHeight:1.4,color:'#C0CBDC'}}/></div>}
      </>}
    </AbsoluteFill>
    <div style={{position:'absolute',left:margin,bottom:margin*.8,fontSize:22*u,color:'#9FAEC3'}}>{props.footer??'Swarag Ravikumar  ·  @aiwithSwarag'}</div>
  </AbsoluteFill>;
};
