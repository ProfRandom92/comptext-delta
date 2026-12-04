import React from 'react';
import { AbsoluteFill, Composition, OffthreadVideo, registerRoot, staticFile } from 'remotion';

const Boot = () => (
  <AbsoluteFill style={{backgroundColor:'#080F24'}}>
    <OffthreadVideo src={staticFile('boot.mp4')} muted style={{width:'100%',height:'100%',objectFit:'contain'}} />
  </AbsoluteFill>
);

const Root = () => <Composition id="CompyBoot" component={Boot} width={1280} height={720} fps={24} durationInFrames={120} />;
registerRoot(Root);