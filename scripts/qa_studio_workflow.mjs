// Browser acceptance against an isolated local server and queue.
// Pass private JSON: {directory, source, chrome}. Use a 4-second synthetic clip.
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import http from 'node:http';
import {spawn} from 'node:child_process';
import puppeteer from 'puppeteer-core';
import {root,request} from './browser-common.mjs';
const config=request(),base=path.resolve(config.directory);
if(base===root||!path.relative(root,base).startsWith('..'))throw Error('Use a private directory outside the checkout');
fs.mkdirSync(base,{recursive:true});
const audit=fs.mkdtempSync(path.join(base,'studio-'));
const python=path.join(root,process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python');
const port=await new Promise(resolve=>{const s=net.createServer();s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p));});});
const log=fs.openSync(path.join(audit,'server.log'),'a');
const server=spawn(python,['-m','swarag','serve','--port',String(port)],
  {cwd:root,env:{...process.env,SWARAG_JOB_HOME:path.join(audit,'jobs')},stdio:['ignore',log,log],windowsHide:true});
let browser;
const errors=[];
try{
  const url=`http://127.0.0.1:${port}`;
  for(let i=0;i<100;i++){
    const ready=await new Promise(resolve=>http.get(url,r=>{r.resume();resolve(r.statusCode===200);}).on('error',()=>resolve(false)));
    if(ready)break;
    if(server.exitCode!==null)throw Error('Test server exited; inspect server.log');
    await new Promise(r=>setTimeout(r,100));
  }
  browser=await puppeteer.launch({executablePath:config.chrome,headless:true,defaultViewport:{width:1440,height:1000}});
  const page=await browser.newPage();page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(url,{waitUntil:'networkidle0'});
  await page.waitForFunction(()=>document.getElementById('effect-count').textContent==='51');
  await page.select('#mode','shorts');
  await (await page.$('#upload')).uploadFile(path.resolve(config.source));
  await page.waitForFunction(()=>document.getElementById('upload-status').textContent.startsWith('Ready:'));
  await page.evaluate(()=>{
    document.getElementById('title').value='Studio acceptance fixture';
    // A hidden invalid shorts field must not block a subsequent footage edit.
    document.getElementById('seconds').value='3';
    document.getElementById('captions').checked=false;
    document.querySelectorAll('[name=format]').forEach(e=>e.checked=['landscape','vertical'].includes(e.value));
  });
  await page.select('#mode','video');
  await page.evaluate(()=>document.getElementById('trim').checked=false);
  if(!await page.$eval('#create-form',form=>form.checkValidity()))throw Error('Hidden controls blocked the form');
  await page.click('#submit');
  await page.waitForFunction(()=>[...document.querySelectorAll('#job-list .tag')].some(e=>['complete','failed'].includes(e.textContent)),{timeout:240000});
  const result=await page.evaluate(async()=>{
    const response=await fetch('/api/jobs',{headers:{'X-Studio-Key':KEY}});return response.json();
  });
  if(result.length!==1||result[0].status!=='complete')throw Error(JSON.stringify(result.map(r=>({status:r.status,error:r.error}))));
  if(result[0].files.filter(f=>f.endsWith('.mp4')).length!==2)throw Error('Wrong export count');
  await page.waitForFunction(()=>{const v=document.querySelector('#jobs video');return v&&v.readyState>=1;});
  const playback=await page.evaluate(async()=>{
    const v=document.querySelector('#jobs video');v.muted=true;
    await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('Seek timed out')),10000);
      v.addEventListener('seeked',()=>{clearTimeout(timer);resolve();},{once:true});
      v.addEventListener('error',()=>{clearTimeout(timer);reject(Error('Preview failed'));},{once:true});
      v.currentTime=2;
    });
    await v.play();await new Promise(r=>setTimeout(r,350));v.pause();
    return {time:v.currentTime,duration:v.duration,width:v.videoWidth,height:v.videoHeight};
  });
  if(playback.time<=2)throw Error('Preview did not play after seeking');
  await page.screenshot({path:path.join(audit,'studio.png'),fullPage:true});
  await page.goto(url+'/workbench/',{waitUntil:'networkidle0'});
  await page.waitForSelector('button');
  await page.screenshot({path:path.join(audit,'workbench.png'),fullPage:true});
  if(errors.length)throw Error(errors.join('\n'));
  fs.writeFileSync(path.join(audit,'studio.report.json'),JSON.stringify({passed:true,playback,outputs:result[0].files,pageErrors:errors},null,2));
  console.log('PASS studio upload, hidden fields, queue, two exports, seek, playback and workbench:',audit);
}finally{
  if(browser)await browser.close();server.kill();fs.closeSync(log);
}
