// Render each complete catalogue animation at its native timing. Outputs stay private.
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {getCompositions,openBrowser,renderMedia} from '@remotion/renderer';
import {motionBundle} from './motion-bundle.mjs';
import {request} from './browser-common.mjs';
const c=request(),directory=path.resolve(c.directory);fs.mkdirSync(directory,{recursive:true});
const serveUrl=await motionBundle();
const browser=await openBrowser('chrome',{browserExecutable:c.chrome,chromiumOptions:{gl:'angle'}});
const reportFile=path.join(directory,'shots.report.json');
// A targeted repair must retain evidence for previously checked catalogue shots.
const results=c.only&&fs.existsSync(reportFile)?JSON.parse(fs.readFileSync(reportFile,'utf8')):[];
function ff(args){const r=spawnSync(c.ffmpeg,['-hide_banner','-nostdin',...args],{windowsHide:true,encoding:'utf8',maxBuffer:4*1024*1024});if(r.status!==0)throw Error(r.stderr.slice(-3000));}
try{
  const compositions=(await getCompositions(serveUrl,{puppeteerInstance:browser})).filter(s=>s.id.startsWith('Shot-'));
  for(const comp of compositions){
    if(c.only&&!c.only.includes(comp.id.slice(5)))continue;
    const output=path.join(directory,comp.id+'.mp4');const started=Date.now();
    console.log(JSON.stringify({starting:comp.id,frames:comp.durationInFrames}));
    try{
      if(!fs.existsSync(output)){
        await renderMedia({composition:comp,serveUrl,codec:'h264',pixelFormat:'yuv420p',colorSpace:'bt709',crf:23,
          outputLocation:output+'.partial.mp4',puppeteerInstance:browser,concurrency:2,scale:c.scale??.25,muted:true,logLevel:'warn'});
        fs.renameSync(output+'.partial.mp4',output);
      }
      ff(['-v','error','-xerror','-i',output,'-f','null','-']);
      for(const [i,fraction] of [.15,.5,.85].entries())ff(['-y','-ss',String(comp.durationInFrames/comp.fps*fraction),'-i',output,'-frames:v','1',path.join(directory,`${comp.id}-${i}.jpg`)]);
      const old=results.findIndex(r=>r.id===comp.id);if(old>=0)results.splice(old,1);
      results.push({id:comp.id,ok:true,duration:comp.durationInFrames/comp.fps,seconds:(Date.now()-started)/1000,output});
    }catch(e){const old=results.findIndex(r=>r.id===comp.id);if(old>=0)results.splice(old,1);results.push({id:comp.id,ok:false,error:String(e)});}
    fs.writeFileSync(reportFile,JSON.stringify(results,null,2));
    console.log(JSON.stringify(results.at(-1)));
  }
}finally{await browser.close({silent:true});}
if(results.some(r=>!r.ok))process.exitCode=1;
