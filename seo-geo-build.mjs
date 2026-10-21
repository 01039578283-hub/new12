/** Final, review-gated content pass. Original URLs, image tags and map sections stay intact. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {parseHTML} from './image-order-build.mjs';
const root=path.dirname(fileURLToPath(import.meta.url));
const out=path.resolve(process.argv.find(x=>x.startsWith('--input='))?.slice(8)||path.join(root,'.public-release'));
const stage=process.argv.find(x=>x.startsWith('--stage='))?.slice(8),target=stage?path.resolve(stage):out;
const write=(name,content)=>{const f=path.join(target,name);fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,content);};
const facts=JSON.parse(fs.readFileSync(path.join(root,'crawl-improvements-data.json'),'utf8'));
const date='2026-10-21',reviewFile=path.join(root,'seo-geo-review.json');
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const plain=x=>x.replace(/<[^>]+>/g,' ').replaceAll('&amp;','&').replaceAll('&nbsp;',' ').replace(/\s+/g,' ').trim();
const sha=x=>createHash('sha256').update(x.replaceAll('\r\n','\n')).digest('hex');
const inner=(s,n)=>s.slice(n.openEnd,n.closeStart),raw=(s,n)=>s.slice(n.start,n.end);
const ancestor=(n,p)=>{for(let a=n.parent;a;a=a.parent)if(a===p)return true;return false;};
function edits(s,changes){let edge=s.length;for(const x of changes.sort((a,b)=>b.start-a.start)){if(x.end>edge)throw Error('Overlapping SEO edit');s=s.slice(0,x.start)+x.value+s.slice(x.end);edge=x.start;}return s;}
function anchors(s,nodes){return nodes.filter(n=>n.attrs.id&&['h2','h3','span','section'].includes(n.tag)).map(n=>'<span id="'+esc(n.attrs.id)+'"></span>').join('');}
const p=x=>'<p>'+esc(x)+'</p>',a=(url,label)=>'<a href="'+esc(url)+'">'+esc(label)+'</a>';
function curriculum(grade,subject){
 const file=path.join(out,'학습커리큘럼',grade,subject,'index.html');
 if(!fs.existsSync(file))throw Error('Curriculum missing '+grade+subject);
 const s=fs.readFileSync(file,'utf8'),nodes=parseHTML(s),focus=nodes.find(n=>n.attrs.id==='focus'),task=nodes.find(n=>n.attrs.id==='check-task'),sequence=nodes.find(n=>n.attrs.id==='study-sequence');
 if(!focus||!task||!sequence)throw Error('Curriculum structure changed');
 const title=nodes.find(n=>n.tag==='h3'&&ancestor(n,task));
 const steps=nodes.filter(n=>n.tag==='li'&&ancestor(n,sequence)).map(n=>plain(inner(s,n))).slice(0,3);
 return {url:'/학습커리큘럼/'+grade+'/'+subject+'/',task:plain(inner(s,title)),focus:plain(inner(s,focus)).replace(/^이번 공부에서 연결할 핵심\s*/,''),steps};
}
const learning=new Map();
function subjectPass(s,name,c){
 const m=name.match(/^과목별학원\/(초[3-6]|중[1-3]|고[1-2])(영어|수학)학원\/([^/]+)\/index\.html$/);
 if(!m||!c)return {html:s};
 const [,grade,subject,area]=m,nodes=parseHTML(s),main=nodes.find(n=>n.tag==='main');
 const groups=Array.from({length:7},(_,i)=>{
  const h=nodes.find(n=>n.tag==='h2'&&n.attrs.id==='subject-section-'+String(i+1).padStart(2,'0'));
  return h?.parent?.tag==='div'?h.parent.parent:null;
 });
 if(groups.some(n=>!n||n.tag!=='section'||n.parent!==main||!n.attrs.class?.includes('subject-content-section')))return {html:s};
 if(groups.some(n=>/<(?:img|source|iframe)\b/.test(raw(s,n))))throw Error('Protected media in editorial section '+name);
 const key=grade+subject;if(!learning.has(key))learning.set(key,curriculum(grade,subject));const task=learning.get(key);
 const keepIds=g=>anchors(s,nodes.filter(n=>ancestor(n,g)));
 const record='<table><caption>상담과 복습에 사용할 학생 기록 예시</caption><thead><tr><th scope="col">기록 항목</th><th scope="col">학생이 적을 내용</th></tr></thead><tbody><tr><th scope="row">혼자 한 것</th><td>교재·쪽수와 도움 없이 설명하거나 해결한 부분</td></tr><tr><th scope="row">막힌 곳</th><td>마지막으로 이해한 단계와 다음에 필요한 질문</td></tr><tr><th scope="row">다시 확인할 것</th><td>해설을 가리고 재시도할 과제와 실제로 가능한 날짜</td></tr></tbody></table>';
 const sec=(heading,ids,body)=>'<section class="section subject-content-section seo-geo-section">'+ids+'<div class="section-head"><h2>'+esc(heading)+'</h2></div>'+body+'</section>';
 const first=sec(grade+' '+subject+' 공부 상태를 확인하는 방법',keepIds(groups[0])+keepIds(groups[1])+keepIds(groups[2])+keepIds(groups[4]),
  p('이 페이지는 '+area+'에서 '+c.key+'의 수강 조건과 '+grade+' '+subject+' 학습 준비를 함께 확인하는 안내입니다. 아래 내용은 집과 상담에서 활용할 학습 점검 예시이며, 이 지점에서 시행하는 진단·수업 절차를 확정하는 설명은 아닙니다.')+
  '<h3>지금 배우는 자료에서 해 볼 과제</h3>'+p(task.task)+p(task.focus)+'<ol>'+task.steps.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol>'+
  p('정답 수만 적지 말고 혼자 해결한 단계, 설명을 들은 단계와 재시도한 결과를 나누어 남겨 보세요. 학교의 현재 교과서와 실제 진도를 우선합니다.')+
  '<p>'+a(task.url,grade+' '+subject+' 공부 순서와 확인 과제')+'</p>');
 const schoolLabel=grade.startsWith('초')?'초등학교':grade.startsWith('중')?'중학교':'고등학교';
 const schools=(c.schoolAreas.find(x=>x.neighborhood===area)?.schools||c.schools)[schoolLabel]||[];
 const location=sec(area+'에서 방문과 학교 자료를 준비하기',keepIds(groups[3]),
  p('안내하는 실제 지점은 '+c.registeredName+'이며, 주소는 '+c.address+'입니다.')+
  (schools.length?p('제공된 지역 자료의 참고 학교는 '+schools.join(' · ')+'입니다. 학교명은 제휴나 학교별 개설 수업을 뜻하지 않습니다.'):'')+
  p('학생이 다니는 학교의 교과서·현재 단원·최근 답안과 평가 안내를 대조하세요. 시험 범위와 과제 마감을 표시한 뒤, 이동 시간까지 고려해 실제로 공부할 수 있는 요일을 적어 오면 상담 질문을 정하기 쉽습니다.')+
  '<p>'+a(c.path,c.key+' 과목별 수강 학년·교육비·위치 확인')+'</p>');
 const next=sec('상담 답변을 다음 공부로 연결하기',keepIds(groups[5])+keepIds(groups[6]),record+
  p(c.key+' 상담에서는 표시한 과제를 어떤 순서로 보완할지, 질문에 답을 받는 방법과 재확인 주기를 구체적으로 물어보세요. 피드백·학부모 공유 방식과 수업 배정은 실제 운영 조건을 확인해 기록합니다.')+
  '<p>'+a('/상담문의/','학습 상담에 가져갈 자료 정리')+'</p>');
 // All old fragment destinations survive; only the redundant menu entries are merged.
 const patch=groups.map((n,i)=>({start:n.start,end:n.end,value:i===0?first:i===3?location:i===5?next:''}));
 const tocCandidates=nodes.filter(n=>(n.tag==='details'&&n.attrs.class?.split(/\s+/).includes('mi-toc'))||(n.tag==='nav'&&n.attrs.class?.split(/\s+/).includes('subject-page-toc')));
 const tocs=tocCandidates.filter(n=>!tocCandidates.some(parent=>parent!==n&&ancestor(n,parent)));
 if(tocs.length!==1)throw Error('Unexpected subject contents structure '+name);
 const toc=tocs[0];
 if(toc){
  const labels={'subject-section-01':grade+' '+subject+' 공부 상태 확인','subject-section-04':'방문과 학교 자료 준비','subject-section-06':'상담 답변과 다음 공부'};
  const links=nodes.filter(n=>n.tag==='a'&&ancestor(n,toc));
  let number=0;for(const link of links){const id=(link.attrs.href||'').slice(1);if(/^subject-section-\d+$/.test(id)){
   const li=link.parent?.tag==='li'?link.parent:null;
   if(!li)throw Error('Unexpected subject contents menu');
   const remove=/^subject-section-0[1-7]$/.test(id)&&!labels[id];
   const label=labels[id]||plain(inner(s,link)).replace(/^\d{2}\s*/,'');
   patch.push({start:li.start,end:li.end,value:remove?'':'<li><a href="#'+id+'"><span class="subject-page-toc-number" aria-hidden="true">'+String(++number).padStart(2,'0')+'</span><span class="subject-page-toc-text">'+esc(label)+'</span></a></li>'});
  }}
 }
 const listed=(c.subjects[subject]||[]).includes(grade);
 return {html:edits(s,patch),kind:'subject',merged:4,title:area+' '+grade+' '+subject+'학원 '+(listed?'안내':'상담 점검')+' | '+c.key+' '+(listed?'수강 조건':'안내 학년'),description:area+' '+grade+' '+subject+' 공부 점검 과제와 '+c.key+'의 수강 조건·위치를 확인하세요.'};
}
function transform(s,name){
 const center=facts.centers[facts.pageCenter[name]];const result=subjectPass(s,name,center);s=result.html;
 if(s===undefined)throw Error('Missing transformed page');
 if(result.kind){
  if(result.description.length>80)throw Error('Description too long '+name);
  const metaNodes=parseHTML(s).filter(n=>n.tag==='meta'&&['description','og:description','twitter:description'].includes(n.attrs.name||n.attrs.property));
  if(metaNodes.length!==3)throw Error('Description metadata changed '+name);
  s=edits(s,metaNodes.map(n=>({start:n.start,end:n.end,value:raw(s,n).replace(/\bcontent="[^"]*"/,'content="'+esc(result.description)+'"')})));
  const titleNodes=parseHTML(s),headTitle=titleNodes.find(n=>n.tag==='title'),socialTitles=titleNodes.filter(n=>n.tag==='meta'&&['og:title','twitter:title'].includes(n.attrs.name||n.attrs.property));
  const head=titleNodes.find(n=>n.tag==='head');
  if(!headTitle||!head||['og:title','twitter:title'].some(key=>socialTitles.filter(n=>(n.attrs.name||n.attrs.property)===key).length>1))throw Error('Title metadata changed '+name);
  const missingTitles=['og:title','twitter:title'].filter(key=>!socialTitles.some(n=>(n.attrs.name||n.attrs.property)===key)).map(key=>'<meta '+(key.startsWith('og:')?'property':'name')+'="'+key+'" content="'+esc(result.title)+'">').join('');
  s=edits(s,[{start:headTitle.openEnd,end:headTitle.closeStart,value:esc(result.title)},...socialTitles.map(n=>({start:n.start,end:n.end,value:raw(s,n).replace(/\bcontent="[^"]*"/,'content="'+esc(result.title)+'"')})),{start:head.closeStart,end:head.closeStart,value:missingTitles}]);
  s=s.replace('</head>','<style data-seo-geo="20261021">.seo-geo-section table{border-collapse:collapse;width:100%;table-layout:fixed;margin:20px 0;overflow-wrap:anywhere}.seo-geo-section caption{text-align:left;font-weight:700;margin:0 0 10px}.seo-geo-section th,.seo-geo-section td{padding:12px;border:1px solid #d5e1db;text-align:left;vertical-align:top;line-height:1.65}.seo-geo-section th{background:#f2f7f4}.seo-geo-section span[id]{scroll-margin-top:100px}@media(max-width:600px){.seo-geo-section table{font-size:14px}.seo-geo-section th,.seo-geo-section td{padding:8px}}</style></head>');
  s=s.replace(/<p\b[^>]*class="[^"]*\bmi-reviewed\b[^"]*"[^>]*>[\s\S]*?<\/p>/, '<p class="mi-reviewed">학습 안내 수정 '+date+' · 현재 개설·접수 조건은 지점에서 확인하세요.</p>');
  // Reflect changed article prose without inventing an expert author or changing entity IDs.
  const nodes=parseHTML(s),main=nodes.find(n=>n.tag==='main'),body=plain(inner(s,main));
  const scripts=nodes.filter(n=>n.tag==='script'&&n.attrs.type==='application/ld+json');
  const update=o=>{if(!o||typeof o!=='object')return;if(Array.isArray(o)){o.forEach(update);return;}const types=[o['@type']].flat();
   if(types.some(t=>['WebPage','Article'].includes(t)))o.name=result.title;
   if(types.includes('Article')&&'headline' in o)o.headline=result.title;
   if(types.some(t=>['WebPage','Article'].includes(t))){o.description=result.description;if('abstract' in o)o.abstract=result.description;if('dateModified' in o)o.dateModified=date;if('articleBody' in o)o.articleBody=body;}
   Object.values(o).forEach(update);
  };
  const patch=[];for(const n of scripts){const o=JSON.parse(inner(s,n));update(o);patch.push({start:n.openEnd,end:n.closeStart,value:JSON.stringify(o).replaceAll('<','\\u003c')});}
  s=edits(s,patch);
 }
 return {...result,html:s};
}
const prepare=process.argv.includes('--prepare');
const review=prepare?{version:1,date,baselineCommit:'67a0e848c48c16a368a30b97d6bad9f360faa27b',pages:{}}:JSON.parse(fs.readFileSync(reviewFile,'utf8'));
let changed=0,merged=0;const changedURLs=[];
for(const name of Object.keys(facts.pageCenter)){
 const f=path.join(out,name),before=fs.readFileSync(f,'utf8'),beforeHash=sha(before);
 if(!prepare&&!review.pages[name])continue;
 if(!prepare&&beforeHash===review.pages[name].after)continue;
 if(!prepare&&beforeHash!==review.pages[name].before)throw Error('Unreviewed SEO/GEO input '+name);
 const result=transform(before,name),after=result.html;
 if(after===before)continue;
 const beforeImages=before.match(/<(?:img|source)\b[^>]*>/g)||[],afterImages=after.match(/<(?:img|source)\b[^>]*>/g)||[];
 if(JSON.stringify(beforeImages)!==JSON.stringify(afterImages))throw Error('Images changed '+name);
 const afterHash=sha(after);
 if(prepare)review.pages[name]={before:beforeHash,after:afterHash,kind:result.kind,merged:result.merged};
 else if(afterHash!==review.pages[name].after)throw Error('Unreviewed SEO/GEO result '+name);
 if(!prepare)write(name,after);
 changed++;merged+=result.merged||0;changedURLs.push('/'+name.replace(/index\.html$/,''));
}
const mapFile=path.join(out,'sitemap.xml'),mapBefore=fs.readFileSync(mapFile,'utf8'),selected=new Set(Object.keys(review.pages).map(n=>'/'+n.replace(/index\.html$/,'')));
const mapAfter=mapBefore.replace(/<url\b[^>]*>[\s\S]*?<\/url>/g,row=>{const url=row.match(/<loc>([^<]+)<\/loc>/)?.[1];return url&&selected.has(decodeURIComponent(new URL(url).pathname))?row.replace(/<lastmod>[^<]*<\/lastmod>/,'<lastmod>'+date+'</lastmod>'):row;});
if(prepare){review.sitemap={before:sha(mapBefore),after:sha(mapAfter)};fs.writeFileSync(reviewFile,JSON.stringify(review,null,2)+'\n');}
else {if(sha(mapAfter)!==review.sitemap.after||![review.sitemap.before,review.sitemap.after].includes(sha(mapBefore)))throw Error('Unreviewed sitemap input');write('sitemap.xml',mapAfter);
 const config=JSON.parse(fs.readFileSync(path.join(root,'seo-geo-config.json'),'utf8'));
 if(!/^[a-f0-9]{32}$/.test(config.indexNowKey))throw Error('Invalid public IndexNow key');
 write(config.indexNowKey+'.txt',config.indexNowKey);
}
console.log(JSON.stringify({seoGeoPages:changed,mergedSections:merged,prepared:prepare,imagesPreserved:true}));
