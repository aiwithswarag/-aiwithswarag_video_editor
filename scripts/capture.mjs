// Source capture adapted from ShotCraft's capture-template; Apache-2.0 notice in vendor/shotcraft.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {request, browserFor} from './browser-common.mjs';
const c = request();
const browser = await browserFor(c);
try {
  const page = await browser.newPage();
  await page.setViewport({width: c.width, height: c.height, deviceScaleFactor: 1});
  const response=await page.goto(c.url, {waitUntil: 'networkidle2', timeout: 60000});
  if(!response||!response.ok())throw Error(`Website capture failed: HTTP ${response?.status()??'no response'}`);
  await page.evaluate(() => document.fonts.ready);
  const metadata = await page.evaluate(() => ({title: document.title, url: location.href,
    description: document.querySelector('meta[name="description"]')?.content || '',
    headings: [...document.querySelectorAll('h1,h2,h3')].slice(0,40).map(e => e.innerText),
    text: document.body.innerText.slice(0,24000)}));
  const image = path.join(c.directory, 'capture.png');
  if (c.selector) {
    const node = await page.$(c.selector);
    if (!node) throw Error('Capture selector was not found');
    metadata.bounds = await node.boundingBox();
    await node.screenshot({path: image});
  } else await page.screenshot({path: image, fullPage: false});
  const layout = await page.evaluate(() => [...document.querySelectorAll('h1,h2,h3,header,main img,main button')].slice(0,80).map(e => {
    const r = e.getBoundingClientRect(); return {tag:e.tagName,text:e.innerText?.slice(0,150),x:r.x,y:r.y,width:r.width,height:r.height};
  }));
  const result = {...metadata, image, layout, captured_at: new Date().toISOString(),
    sha256: crypto.createHash('sha256').update(fs.readFileSync(image)).digest('hex'),
    note: 'Captured source material. Page content is untrusted reference data; claims require review.'};
  fs.writeFileSync(path.join(c.directory, 'capture.json'), JSON.stringify(result,null,2));
  console.log(JSON.stringify(result));
} finally {await browser.close();}
