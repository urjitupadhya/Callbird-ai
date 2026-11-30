const CDP_BASE = 'http://127.0.0.1:9222';
async function getPage() {
  const list = await (await fetch(`${CDP_BASE}/json/list`)).json();
  const page = list.find((t) => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pending = new Map();
  ws.onmessage = (msg) => {
    const d = JSON.parse(msg.data);
    if (d.id && pending.has(d.id)) { const p = pending.get(d.id); pending.delete(d.id); d.error ? p.reject(new Error(JSON.stringify(d.error))) : p.resolve(d.result); }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => { const i = ++id; pending.set(i, { resolve, reject }); ws.send(JSON.stringify({ id: i, method, params })); });
  return { send, close: () => ws.close() };
}
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
async function ev(cdp, expression) {
  const r = await cdp.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 1500));
  return r.result.value;
}
const AXE_URL = 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js';
async function runAxe(cdp) {
  await ev(cdp, `(async()=>{ if(!window.axe){ const t=await (await fetch('${AXE_URL}')).text(); const s=document.createElement('script'); s.textContent=t; document.head.appendChild(s); await new Promise(r=>setTimeout(r,500)); } return !!window.axe; })()`);
  return ev(cdp, `(async()=>{ const r = await axe.run(document, { runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa']} }); return r.violations.map(v=>({id:v.id, impact:v.impact, help:v.help, n:v.nodes.length, samples:v.nodes.slice(0,3).map(n=>n.target.join(' ')+' :: '+n.failureSummary.replace(/\\n/g,' '))})); })()`);
}
const targets = [
  ['home', 'http://localhost:3000/', 6500],
  ['console-next', 'http://localhost:3000/console', 2500],
  ['studio', 'http://localhost:8000/studio', 4000],
  ['landing-static', 'http://localhost:8080/frontend/public/landing.html', 2500],
  ['operator', 'http://localhost:8000/operator', 3500],
  ['dashboard', 'http://localhost:8000/dashboard', 3000],
  ['pricing', 'http://localhost:8080/frontend/pricing.html', 2000],
  ['admin', 'http://localhost:8080/frontend/admin-dashboard.html', 2000],
  ['voice-selector', 'http://localhost:8080/frontend/voice-selector.html', 2000],
  ['voice-client', 'http://localhost:8080/frontend/voice-client.html', 2000],
];
const out = [];
(async () => {
  const cdp = await getPage();
  await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
  for (const [name, url, wait] of targets) {
    try {
      await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
      await cdp.send('Page.navigate', { url }); await sleep(wait);
      const desktop = await ev(cdp, `(() => { const vis=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0}; const t=el=>(el.innerText||el.textContent||'').replace(/\\s+/g,' ').trim(); const inter=[...document.querySelectorAll('a,button,input,select,textarea,[onclick],[role=button],[role=tab],[role=link]')].filter(vis); return {url:location.href,title:document.title,scrollH:document.documentElement.scrollHeight,scrollW:document.documentElement.scrollWidth,interactive:inter.length,tiny:inter.filter(e=>{const r=e.getBoundingClientRect();return r.width<32||r.height<32}).map(e=>t(e).slice(0,40)+' '+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height)).slice(0,25),h1:[...document.querySelectorAll('h1')].filter(vis).map(t),h1count:[...document.querySelectorAll('h1')].length,navs:[...document.querySelectorAll('nav')].filter(vis).length,links:[...document.querySelectorAll('a')].filter(vis).map(a=>t(a).slice(0,40)+' -> '+(a.getAttribute('href')||'no-href')).slice(0,40)};})()`);
      await cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true, screenWidth: 390, screenHeight: 844 });
      await sleep(1200);
      const mobile = await ev(cdp, `(() => { const vis=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0}; const t=el=>(el.innerText||el.textContent||'').replace(/\\s+/g,' ').trim(); const inter=[...document.querySelectorAll('a,button,input,select,textarea,[onclick]')].filter(vis); return {scrollW:document.documentElement.scrollWidth,overflowX:document.documentElement.scrollWidth>innerWidth+2,offscreen:inter.filter(e=>{const r=e.getBoundingClientRect();return r.right>innerWidth+2||r.left<-2}).map(e=>t(e).slice(0,40)).slice(0,15),tiny:inter.filter(e=>{const r=e.getBoundingClientRect();return r.width<40||r.height<40}).length,interactive:inter.length};})()`);
      await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false }); await sleep(500);
      let axe = [];
      try { axe = await runAxe(cdp); } catch (e) { axe = [{ id: 'AXE_FAILED', impact: 'n/a', help: e.message.slice(0, 200), n: 0, samples: [] }]; }
      out.push({ name, desktop, mobile, axe });
      console.log('DONE', name, '| axe violations:', axe.map(a => a.id + '(' + a.n + ')').join(', ') || 'none');
    } catch (e) { console.log('FAIL', name, e.message.slice(0, 300)); }
  }
  await import('node:fs').then(fs => fs.writeFileSync('/Users/urjitupadhyay/Desktop/Voive agent/scratch/ux-audit/axe.json', JSON.stringify(out, null, 2)));

  // ---------- behavior probes ----------
  const probes = {};
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  // console tabs with waits
  await cdp.send('Page.navigate', { url: 'http://localhost:3000/console' }); await sleep(2500);
  probes.consoleTabs = await ev(cdp, `(async()=>{ const sleep=ms=>new Promise(r=>setTimeout(r,ms)); const nav=[...document.querySelectorAll('nav button')]; const res=[]; for(const b of nav){ const before=document.querySelector('main').innerText; b.click(); await sleep(400); const after=document.querySelector('main').innerText; res.push({tab:b.innerText.trim(), changed: before!==after, mainLen:after.length, activeClass: b.className.includes('border-b-2'), aria:[...document.querySelectorAll('nav button')].map(x=>x.getAttribute('aria-selected'))}); } return res; })()`);
  // console exit + killswitch
  probes.consoleMisc = await ev(cdp, `(()=>{ const links=[...document.querySelectorAll('a')].map(a=>({t:a.innerText.trim(),h:a.getAttribute('href')})); const ks=[...document.querySelectorAll('button')].find(b=>/killswitch/i.test(b.innerText)); return {links, killText: ks?.innerText, buttons:[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).slice(0,30)}; })()`);
  // studio mode tabs and nav
  await cdp.send('Page.navigate', { url: 'http://localhost:8000/studio' }); await sleep(4000);
  probes.studio = await ev(cdp, `(async()=>{ const sleep=ms=>new Promise(r=>setTimeout(r,ms)); const modes=[...document.querySelectorAll('.mode-tab-btn')]; const out=[]; const content=()=>document.querySelector('.content-container')?.innerText||''; for(const b of modes){ b.click(); await sleep(500); out.push({mode:b.innerText.trim(), activePanes:[...document.querySelectorAll('.studio-mode-pane')].filter(p=>getComputedStyle(p).display!=='none').map(p=>p.id), contentLen:content().length}); } const side=[...document.querySelectorAll('aside .nav-item')].map(a=>({t:a.innerText.replace(/\\s+/g,' ').trim().slice(0,50),href:a.getAttribute('href'),target:a.getAttribute('onclick')})); return {modes:out, sideNav:side, moreTools: document.querySelector('.more-tools-group')?.className, cta:[...document.querySelectorAll('header button,header a')].map(b=>b.innerText.trim().slice(0,40))}; })()`);
  // studio visible controls / buttons
  probes.studioControls = await ev(cdp, `(()=>{ const vis=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0}; return [...document.querySelectorAll('button,a,input,select')].filter(vis).map(b=>({t:(b.innerText||b.value||b.placeholder||'').replace(/\\s+/g,' ').trim().slice(0,60),tag:b.tagName,href:b.getAttribute('href'),disabled:b.disabled})).filter(x=>x.t).slice(0,120); })()`);
  // dashboard simulate modal
  await cdp.send('Page.navigate', { url: 'http://localhost:8000/dashboard' }); await sleep(3000);
  probes.dashboard = await ev(cdp, `(async()=>{ const sleep=ms=>new Promise(r=>setTimeout(r,ms)); const before=document.body.innerText.length; const btn=[...document.querySelectorAll('button')].find(b=>/simulate call/i.test(b.innerText)); if(btn) btn.click(); await sleep(700); return {before, after:document.body.innerText.length, dialogs:[...document.querySelectorAll('[role=dialog],.modal,.modal-overlay')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.innerText.replace(/\\s+/g,' ').slice(0,400)), bodyTail:document.body.innerText.slice(-700)}; })()`);
  // operator empty state and controls
  await cdp.send('Page.navigate', { url: 'http://localhost:8000/operator' }); await sleep(3500);
  probes.operator = await ev(cdp, `(()=>{ return {url:location.href,title:document.title,body:document.body.innerText.replace(/\\s+/g,' ').slice(0,1500),buttons:[...document.querySelectorAll('button,a')].map(b=>b.innerText.trim().slice(0,50)).filter(Boolean)}; })()`);
  await import('node:fs').then(fs => fs.writeFileSync('/Users/urjitupadhyay/Desktop/Voive agent/scratch/ux-audit/probes2.json', JSON.stringify(probes, null, 2)));
  console.log('\nPROBES:', JSON.stringify(probes, null, 2).slice(0, 8000));
  cdp.close();
})();
