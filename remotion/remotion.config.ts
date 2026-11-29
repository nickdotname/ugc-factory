// Settings for `npx remotion ...` run from this folder (studio/remotion.py passes the rest on the command line).
import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setPublicDir('../fonts'); // the repo's own OFL fonts, never a copy
Config.setChromiumOpenGlRenderer('swangle');
