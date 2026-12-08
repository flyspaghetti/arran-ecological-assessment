// Optional tested fallback when native Rscript is unavailable.
// Install the official npm package in a separate runtime folder, then set:
// WEBR_MODULE=/absolute/path/to/node_modules/webr/dist/webr.mjs
// node code/run_r_with_webr.mjs [project-root]
// Normal RStudio users can source plot_report_figures.R directly instead.
import path from 'node:path';
import fs from 'node:fs';
import {pathToFileURL, fileURLToPath} from 'node:url';
const root=path.resolve(process.argv[2] || path.dirname(path.dirname(fileURLToPath(import.meta.url))));
const modulePath=process.env.WEBR_MODULE;
if(!modulePath) throw new Error('Set WEBR_MODULE to the installed official webr module.');
const {WebR}=await import(pathToFileURL(modulePath).href);
const webR=new WebR({interactive:false});
try {
  await webR.init();
  await webR.FS.mkdir('/project');
  await webR.FS.mount('NODEFS',{root},'/project');
  await webR.evalRVoid("options(arran.root='/project');source('/project/code/plot_report_figures.R')");
  const version=await webR.evalRString('R.version.string');
  const webrVersion=JSON.parse(fs.readFileSync(path.resolve(path.dirname(modulePath),'../package.json'),'utf8')).version;
  fs.writeFileSync(path.join(root,'audit','r_execution.json'),JSON.stringify({engine:'R compiled to WebAssembly via WebR',webr:webrVersion,R:version,script:'code/plot_report_figures.R',status:'executed'},null,2));
  console.log(version);
} finally {await webR.close();}
