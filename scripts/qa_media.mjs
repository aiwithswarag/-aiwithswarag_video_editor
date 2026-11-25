import fs from 'node:fs';
import path from 'node:path';
import {root,browserFor} from './browser-common.mjs';
const qa=path.resolve(root,'../private-qa/production-house');
const browser=await browserFor({chrome:process.env.SWARAG_CHROME||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
try{
  const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.evaluateOnNewDocument(()=>localStorage.setItem('shotcraft-workbench-project-v1',JSON.stringify({name:'Media import verification',fps:24,width:640,height:360,tracks:[{id:'media',name:'Media',clips:[]}]})));
  await page.goto('http://127.0.0.1:7860/workbench/',{waitUntil:'networkidle0'});
  const input=await page.$('input[accept="video/*,audio/*,image/*"]');if(!input)throw Error('Media import control missing');
  await input.uploadFile(path.join(qa,'caption-source.mp4'));
  await page.waitForFunction(()=>document.body.innerText.includes('caption-source.mp4'),{timeout:30000});
  const start=Date.now()/1000;
  await page.evaluate(()=>[...document.querySelectorAll('button')].find(b=>b.textContent==='Export video').click());
  let job;
  for(let i=0;i<180;i++){
    job=await page.evaluate(async start=>{const jobs=await(await fetch('/api/jobs',{headers:{'X-Studio-Key':window.STUDIO_KEY}})).json();return jobs.find(j=>j.operation==='timeline'&&j.created>=start);},start);
    if(job&&['complete','failed'].includes(job.status))break;
    await new Promise(r=>setTimeout(r,1000));
  }
  if(job?.status!=='complete'||!job.result.outputs[0].audio||errors.length)throw Error(JSON.stringify({job,errors}));
  fs.writeFileSync(path.join(qa,'media-import.report.json'),JSON.stringify({job:job.id,result:job.result,errors},null,2));
  console.log('MEDIA IMPORT AND AUDIO EXPORT PASSED');
}finally{await browser.close();}
