import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {bundle} from '@remotion/bundler';
import {root} from './browser-common.mjs';

export async function motionBundle(){
  const hash=crypto.createHash('sha256');
  function scan(directory){
    for(const e of fs.readdirSync(directory,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
      const p=path.join(directory,e.name);
      if(e.isDirectory()){if(!['node_modules','public','exports'].includes(e.name))scan(p);}
      else if(/\.(tsx?|jsx?|css|json)$/.test(p))hash.update(p).update(fs.readFileSync(p));
    }
  }
  for(const p of ['studio','vendor/motion','vendor/shotcraft/demos','vendor/shotcraft/assets/lib','vendor/shotcraft/workbench/src'])scan(path.join(root,p));
  hash.update(fs.readFileSync(path.join(root,'package.json')));
  const outDir=path.join(root,'.cache/bundles',hash.digest('hex').slice(0,20));
  if(fs.existsSync(path.join(outDir,'index.html')))return outDir;
  return bundle({entryPoint:path.join(root,'studio/index.tsx'),outDir,publicDir:path.join(root,'studio/public'),
    webpackOverride:cfg=>({...cfg,resolve:{...cfg.resolve,alias:{...cfg.resolve?.alias,
      '@demos':path.join(root,'vendor/shotcraft/demos'),'@proj':path.join(root,'vendor/shotcraft/workbench/proj-stub')}}})});
}
