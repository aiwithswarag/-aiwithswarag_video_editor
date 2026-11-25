import React from 'react';
import {registerRoot, Composition} from 'remotion';
import {Scene, SceneProps} from './scene';
import {SHOTS} from './shot-index';

const Root: React.FC = () => <><Composition id="SwaragScene" component={Scene}
  width={1920} height={1080} fps={30} durationInFrames={150}
  defaultProps={{kind:'title', title:'Swarag Video Director', subtitle:'Create with purpose.', width:1920, height:1080, fps:30, duration:5} as SceneProps}
  calculateMetadata={({props}) => ({width: props.width, height: props.height, fps: props.fps,
    durationInFrames: Math.max(1, Math.min(Math.round(props.duration * props.fps),
      props.kind==='shot'&&props.shot&&props.shot in SHOTS?SHOTS[props.shot as keyof typeof SHOTS].duration:Infinity))})}/>
  {Object.entries(SHOTS).map(([id,shot])=><Composition key={id} id={`Shot-${id}`} component={Scene}
    width={1920} height={1080} fps={30} durationInFrames={shot.duration}
    defaultProps={{kind:'shot',shot:id,width:1920,height:1080,fps:30,duration:shot.duration/30} as SceneProps}/>)}</>;
registerRoot(Root);
