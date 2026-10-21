/** Run once after a verified production deployment. Acceptance is not indexing. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
const config=JSON.parse(fs.readFileSync(path.join(root,'seo-geo-config.json'),'utf8'));
const review=JSON.parse(fs.readFileSync(path.join(root,'seo-geo-review.json'),'utf8'));
const urlList=Object.keys(review.pages).map(p=>new URL('/'+p.replace(/index\.html$/,''),config.origin).href);
if(!process.argv.includes('--send')){console.log(JSON.stringify({dryRun:true,changedURLs:urlList.length}));process.exit(0);}
const proof=await fetch(config.origin+'/'+config.indexNowKey+'.txt');
if(!proof.ok||(await proof.text()).trim()!==config.indexNowKey)throw Error('Public key verification failed');
for(let i=0;i<urlList.length;i+=10000){
 const chunk=urlList.slice(i,i+10000),response=await fetch('https://searchadvisor.naver.com/indexnow',{method:'POST',headers:{'Content-Type':'application/json; charset=utf-8'},body:JSON.stringify({host:new URL(config.origin).host,key:config.indexNowKey,keyLocation:config.origin+'/'+config.indexNowKey+'.txt',urlList:chunk})});
 const body=await response.text();console.log(JSON.stringify({engine:'Naver',urls:chunk.length,status:response.status,receiptOnly:true,body:body.slice(0,600)}));
 if(!response.ok)process.exit(1);
}
