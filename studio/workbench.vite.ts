import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';
const root=path.resolve(__dirname,'..');
export default defineConfig({root:path.join(root,'vendor/shotcraft/workbench'),base:'/workbench/',
  publicDir:path.join(root,'studio/public'),plugins:[react()],
  resolve:{alias:{'@demos':path.join(root,'vendor/shotcraft/demos'),'@proj':path.join(root,'vendor/shotcraft/workbench/proj-stub')},dedupe:['react','react-dom','remotion']},
  build:{outDir:path.join(root,'build/workbench'),emptyOutDir:true,chunkSizeWarningLimit:2500}});
