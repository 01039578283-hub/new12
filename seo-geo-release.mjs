import {spawnSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';
const root=path.dirname(fileURLToPath(import.meta.url));
const config=JSON.parse(fs.readFileSync(path.join(root,'seo-geo-config.json'),'utf8'));
if(!/^[a-f0-9]{32}$/.test(config.indexNowKey))throw Error('Invalid public IndexNow key');
const generatedKey=path.join(root,'.public-release',config.indexNowKey+'.txt');
if(fs.existsSync(generatedKey)){
 if(fs.readFileSync(generatedKey,'utf8')!==config.indexNowKey)throw Error('Generated key changed');
 fs.unlinkSync(generatedKey);
}
for(const step of ['kakao-build.mjs','seo-geo-build.mjs']){
 const run=spawnSync(process.execPath,[step],{cwd:root,stdio:'inherit'});
 if(run.error)throw run.error;
 if(run.status!==0)process.exit(run.status??1);
}
