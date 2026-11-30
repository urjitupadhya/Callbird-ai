const CDP_BASE='http://127.0.0.1:9222';
async function page(){const l=await(await fetch(CDP_BASE+'/json/list')).json();const p=l.find(t=>t.type==='page');const ws=new WebSocket(p.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});let id=0;const pen=new Map();ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id&&pen.has(d.id)){const q=pen.get(d.id);pen.delete(d.id);d.error?q.reject(new Error(JSON.stringify(d.error))):q.resolve(d.result)}};return{send:(method,params={})=>new Promise((res,rej)=>{const i=++id;pen.set(i,{resolve:res,reject:rej});ws.send(JSON.stringify({id:i,method,params}))}),close:()=>ws.close()}}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function ev(c,e){const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails).slice(0,800));return r.result.value}
(async()=>{const c=await page();await c.send('Page.enable');await c.send('Runtime.enable');await c.send('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
for(const [name,url,w] of [['studio','http://localhost:8000/studio',4000],['dashboard','http://localhost:8000/dashboard',3000],['console','http://localhost:3000/console',2500]]){
 await c.send('Page.navigate',{url});await sleep(w);
 const r=await ev(c,`(()=>{const vis=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0};const t=el=>(el.innerText||el.textContent||'').replace(/\\s+/g,' ').trim();
 const titles=[...document.querySelectorAll('.card-title,.panel-title,.mode-pane-intro-title,h1,h2,h3')].filter(vis).map(el=>{const r=el.getBoundingClientRect();return {t:t(el).slice(0,70),y:Math.round(r.top),x:Math.round(r.left),fs:getComputedStyle(el).fontSize}}).filter(x=>x.t);
 const prim=[...document.querySelectorAll('button,a')].filter(vis).filter(el=>{const s=getComputedStyle(el); return s.backgroundColor!=='rgba(0, 0, 0, 0)'||el.matches('.btn-primary,.btn-try-call,.mode-tab-btn,.filter-pill-btn')}).map(el=>{const r=el.getBoundingClientRect();return {t:t(el).slice(0,45),y:Math.round(r.top),x:Math.round(r.left),bg:getComputedStyle(el).backgroundColor}}).filter(x=>x.t);
 const scrollers=[...document.querySelectorAll('*')].filter(el=>{const s=getComputedStyle(el);return (s.overflowY==='auto'||s.overflowY==='scroll')&&el.scrollHeight>el.clientHeight+20}).map(el=>({tag:el.tagName,cls:(el.className||'').toString().slice(0,40),ch:el.clientHeight,sh:el.scrollHeight})).slice(0,10);
 return {title:document.title,aboveFold:titles.filter(x=>x.y<900),prim:prim.filter(x=>x.y<900),scrollers,count:{titles:titles.length,prim:prim.length}}})()`);
 console.log('\n### '+name+' '+JSON.stringify(r,null,1).slice(0,6000));
}
c.close()})()
