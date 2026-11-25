import fs from 'node:fs';
import path from 'node:path';
import {root,browserFor} from './browser-common.mjs';
const qa=path.resolve(root,'../private-qa/production-house');
const chrome=process.env.SWARAG_CHROME||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser=await browserFor({chrome});
const errors=[];const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
await page.setViewport({width:1440,height:1000});
const address='http://127.0.0.1:7860';
try{
  await page.goto(address,{waitUntil:'networkidle0'});
  await page.waitForFunction(()=>document.querySelector('#voice-state')?.textContent.includes('ready'));
  await page.screenshot({path:path.join(qa,'studio-home.png'),fullPage:true});
  const api=async(route,body)=>page.evaluate(async({route,body})=>{
    const r=await fetch(route,{method:body?'POST':'GET',headers:{'X-Studio-Key':KEY,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
    const result=await r.json();if(!r.ok)throw Error(JSON.stringify(result));return result;
  },{route,body});
  const unauthorized=await page.evaluate(()=>fetch('/api/jobs').then(r=>r.status));
  if(unauthorized!==403)throw Error('Unauthenticated jobs endpoint');
  const cross=await page.evaluate(()=>fetch('/api/jobs',{headers:{'X-Studio-Key':'wrong'}}).then(r=>r.status));
  if(cross!==403)throw Error('Invalid studio key accepted');
  const cat=await api('/api/catalog');if(cat.effects.length!==51||cat.captions.length!==10||cat.shots.length!==150)throw Error('Catalogue mismatch');
  const job=await api('/api/jobs',{operation:'project',payload:{version:2,title:'Job recovery verification',output_dir:path.join(qa,'jobs-'+Date.now()),formats:['landscape'],resolution:360,fps:24,captions:{enabled:false},scenes:[{kind:'title',title:'Create with purpose',duration:2}]}});
  const cancelled=await api('/api/cancel',{id:job.id});
  if(cancelled.status==='cancelled')await api('/api/resume',{id:job.id});
  let done;
  for(let i=0;i<240;i++){
    done=await api('/api/jobs/'+job.id);
    if(['complete','failed','interrupted'].includes(done.status))break;
    await new Promise(r=>setTimeout(r,1000));
  }
  if(done.status!=='complete')throw Error('Recovery job: '+done.status+' '+done.error+' '+done.log_tail);
  const range=await page.evaluate(async id=>{const r=await fetch(`/media/${id}/0?key=${KEY}`,{headers:{Range:'bytes=0-99'}});return {status:r.status,length:(await r.arrayBuffer()).byteLength};},job.id);
  if(range.status!==206||range.length!==100)throw Error('Playback byte range failed');
  await page.click('[data-tab="jobs"]');await new Promise(r=>setTimeout(r,1000));
  await page.screenshot({path:path.join(qa,'studio-jobs.png'),fullPage:true});
  await page.goto(address+'/workbench/',{waitUntil:'networkidle0'});
  await page.waitForSelector('.timeline');
  await page.screenshot({path:path.join(qa,'studio-timeline.png'),fullPage:true});
  const project={name:'Timeline export verification',fps:24,width:640,height:360,tracks:[{id:'title',name:'Title',clips:[{id:'one',cardId:'text-basic',start:0,duration:48,inOffset:0,speed:1,opacity:1,scale:1,x:0,y:0,props:{content:'Swarag Video Director',fontSize:36,color:'#F7F5EF',bg:'#101C30'}}]}]};
  const exportJob=await page.evaluate(async project=>{const r=await fetch('/api/export',{method:'POST',headers:{'X-Studio-Key':window.STUDIO_KEY,'Content-Type':'application/json'},body:JSON.stringify({project})});if(!r.ok)throw Error(await r.text());return r.json();},project);
  let exported;
  for(let i=0;i<240;i++){
    exported=await page.evaluate(async id=>(await fetch('/api/export/'+id,{headers:{'X-Studio-Key':window.STUDIO_KEY}})).json(),exportJob.id);
    if(exported.status!=='running')break;
    await new Promise(r=>setTimeout(r,1000));
  }
  if(exported.status!=='done')throw Error('Timeline export: '+JSON.stringify(exported));
  if(errors.length)throw Error(errors.join('\n'));
  fs.writeFileSync(path.join(qa,'studio-ui.report.json'),JSON.stringify({catalog:[51,10,150],unauthorized,cancelled:cancelled.status,resume:done.status,range,timeline:exported,job:job.id,export:exportJob.id,pageErrors:errors},null,2));
  console.log('STUDIO UI AND JOB QA COMPLETE');
}finally{await browser.close();}
