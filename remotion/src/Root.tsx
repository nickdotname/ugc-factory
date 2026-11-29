import React from 'react';
import {Composition} from 'remotion';
import {NotesCard, NOTES_DEFAULT, NotesProps} from './NotesCard';

// Every composition is 1080x1920 at 30 fps, like the Python renderers; its length comes from the props
// (studio/remotion.py writes them), so a composition never decides how long a video is.
export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="NotesCard"
      component={NotesCard}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={NOTES_DEFAULT.n}
      defaultProps={NOTES_DEFAULT}
      calculateMetadata={({props}: {props: NotesProps}) => ({durationInFrames: Math.max(1, props.n)})}
    />
  </>
);
