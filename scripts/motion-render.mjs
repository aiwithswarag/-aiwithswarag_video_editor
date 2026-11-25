import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {motionBundle} from './motion-bundle.mjs';
import {selectComposition, renderMedia} from '@remotion/renderer';
import {root, request, assertNewOutput} from './browser-common.mjs';
const c=request(); assertNewOutput(c.output);
const files=new Map();
if(c.image){const source=path.resolve(c.image);if(!fs.statSync(source).isFile())throw Error('Image source missing');files.set('image',source);}
if(c.kind==='timeline')for(const track of c.project.tracks)for(const clip of track.clips){
  if(['video-clip','image-clip','audio-clip'].includes(clip.cardId)){
    const source=path.resolve(clip.props.file);if(!fs.statSync(source).isFile())throw Error('Timeline media missing');
    const key=`asset-${files.size}${path.extname(source)}`;files.set(key,source);clip.props.file=key;
  }
}
const assets=http.createServer((req,res)=>{
  const file=files.get(req.url?.slice(1));if(!file){res.writeHead(404);res.end();return;}
  const types={'.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.mp4':'video/mp4','.mov':'video/quicktime','.webm':'video/webm','.mkv':'video/x-matroska','.wav':'audio/wav','.mp3':'audio/mpeg','.m4a':'audio/mp4'};
  res.setHeader('Content-Type',types[path.extname(file).toLowerCase()]||'application/octet-stream');
  res.setHeader('Access-Control-Allow-Origin','*');res.setHeader('Accept-Ranges','bytes');
  const size=fs.statSync(file).size;let start=0,end=size-1;
  if(req.headers.range){const m=/^bytes=(\d+)-(\d*)$/.exec(req.headers.range);if(!m){res.writeHead(416);res.end();return;}start=Number(m[1]);end=Math.min(m[2]?Number(m[2]):end,end);if(start>end){res.writeHead(416);res.end();return;}res.statusCode=206;res.setHeader('Content-Range',`bytes ${start}-${end}/${size}`);}
  res.setHeader('Content-Length',end-start+1);if(req.method==='HEAD'){res.end();return;}
  fs.createReadStream(file,{start,end}).pipe(res);
});
await new Promise(resolve=>assets.listen(0,'127.0.0.1',resolve));
const partial=c.output+'.partial.mp4';
try{
  const props={...c};delete props.chrome;delete props.ffmpeg;delete props.output;
  if(c.image)props.image=`http://127.0.0.1:${assets.address().port}/image`;
  if(c.kind==='timeline')for(const track of props.project.tracks)for(const clip of track.clips)if(['video-clip','image-clip','audio-clip'].includes(clip.cardId))clip.props.file=`http://127.0.0.1:${assets.address().port}/${clip.props.file}`;
  const serveUrl=await motionBundle();
  const composition=await selectComposition({serveUrl,id:'SwaragScene',inputProps:props,browserExecutable:c.chrome});
  await renderMedia({composition,serveUrl,inputProps:props,codec:'h264',pixelFormat:'yuv420p',colorSpace:'bt709',crf:17,
    outputLocation:partial,browserExecutable:c.chrome,concurrency:2,overwrite:false,
    chromiumOptions:{gl:'angle'},muted:c.kind!=='timeline',logLevel:'warn'});
  fs.renameSync(partial,c.output);
  console.log(JSON.stringify({output:c.output,frames:composition.durationInFrames,width:composition.width,height:composition.height,renderer:'remotion-local'}));
}finally{assets.close();if(fs.existsSync(partial))fs.unlinkSync(partial);}
