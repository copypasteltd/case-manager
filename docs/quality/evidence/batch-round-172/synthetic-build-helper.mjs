import {createRequire} from 'node:module';
import fs from 'node:fs/promises';
const root='D:/dev/copypaste/内部管理/case-manager';
const require=createRequire(root+'/app/package.json');
const esbuild=require('esbuild');
const dir=root+'/app/.local/optimization172-preview';
await esbuild.build({entryPoints:[dir+'/main.tsx'],bundle:true,platform:'browser',format:'esm',jsx:'automatic',outfile:dir+'/dist/gallery.js',loader:{'.css':'css'},minify:false,define:{'process.env.NODE_ENV':'"production"'},logLevel:'warning'});
await fs.writeFile(dir+'/dist/index.html','<html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>172合成只读证据组件</title><link rel="stylesheet" href="gallery.css"></head><body><div id="root"></div><script type="module" src="gallery.js"></script></body></html>',{flag:'wx'});
console.log(JSON.stringify({built:true,synthetic_only:true,output:dir+'/dist'}));
