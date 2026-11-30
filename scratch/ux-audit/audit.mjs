// CDP-based UX audit harness (no external deps)
const CDP_BASE = 'http://127.0.0.1:9222';

async function getPage() {
  let list = await (await fetch(`${CDP_BASE}/json/list`)).json();
  let page = list.find((t) => t.type === 'page');
  if (!page) {
    await fetch(`${CDP_BASE}/json/new?about:blank`);
    list = await (await fetch(`${CDP_BASE}/json/list`)).json();
    page = list.find((t) => t.type === 'page');
  }
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0;
  const pending = new Map();
  const events = [];
  ws.onmessage = (msg) => {
    const data = JSON.parse(msg.data);
    if (data.id && pending.has(data.id)) {
      const { resolve, reject } = pending.get(data.id);
      pending.delete(data.id);
      data.error ? reject(new Error(JSON.stringify(data.error))) : resolve(data.result);
    } else if (data.method) {
      events.push(data);
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const msgId = ++id;
    pending.set(msgId, { resolve, reject });
    ws.send(JSON.stringify({ id: msgId, method, params }));
  });
  return { send, events, close: () => ws.close() };
}

async function evalJS(cdp, expression, awaitPromise = true) {
  const r = await cdp.send('Runtime.evaluate', {
    expression,
    awaitPromise,
    returnByValue: true,
    userGesture: true,
  });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 2000));
  return r.result.value;
}

const AXE_SRC = null;

async function runAudit(cdp, name, url, opts = {}) {
  await cdp.send('Page.navigate', { url });
  await new Promise((r) => setTimeout(r, opts.wait ?? 3500));
  // scroll through page so lazy content mounts
  if (opts.scroll) {
    await evalJS(cdp, `(async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,120));}window.scrollTo(0,0);})()`);
    await new Promise((r) => setTimeout(r, 800));
  }
  const metrics = await evalJS(cdp, `(() => {
    const vis = (el) => {
      const s = getComputedStyle(el); const r = el.getBoundingClientRect();
      return s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.01 && r.width > 0 && r.height > 0;
    };
    const txt = (el) => (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
    const all = [...document.querySelectorAll('body *')].filter(vis);
    const interactive = all.filter(el => el.matches('a,button,input,select,textarea,[onclick],[role=button],[role=tab],[role=link]'));
    const smallText = all.filter(el => {
      if (el.children.length && ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return false;
      return parseFloat(getComputedStyle(el).fontSize) < 12 && txt(el).length > 0;
    });
    const tinyTargets = interactive.filter(el => { const r = el.getBoundingClientRect(); return (r.width < 32 || r.height < 32); });
    const contrastish = all.filter(el => {
      const s = getComputedStyle(el); const c = s.color;
      return c && (c.includes('rgba') && !c.endsWith(', 1)'));
    });
    const unlabeled = [...document.querySelectorAll('input,select,textarea')].filter(el => vis(el) && !el.labels?.length && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !el.placeholder);
    const imgs = [...document.querySelectorAll('img')].filter(vis);
    const h1 = [...document.querySelectorAll('h1')].filter(vis).map(txt);
    const headings = [...document.querySelectorAll('h1,h2,h3')].filter(vis).map(el => el.tagName + ': ' + txt(el)).slice(0, 40);
    const buttons = interactive.map(el => {
      const r = el.getBoundingClientRect();
      const label = (el.getAttribute('aria-label') || txt(el) || el.value || el.placeholder || '').slice(0, 90);
      return { tag: el.tagName, label, href: el.getAttribute('href') || null, w: Math.round(r.width), h: Math.round(r.height), fs: getComputedStyle(el).fontSize };
    }).filter(x => x.label).slice(0, 120);
    const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
    const dupIds = ids.filter((x, i) => ids.indexOf(x) !== i);
    return {
      title: document.title,
      url: location.href,
      viewport: { w: innerWidth, h: innerHeight },
      scroll: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight, overflowX: document.documentElement.scrollWidth > innerWidth + 2 },
      h1, headings,
      counts: { elements: all.length, interactive: interactive.length, smallText: smallText.length, tinyTargets: tinyTargets.length, unlabeledInputs: unlabeled.length, imgs: imgs.length, dupIds: [...new Set(dupIds)].length },
      smallTextSamples: smallText.slice(0, 15).map(el => txt(el).slice(0, 70) + ' @' + getComputedStyle(el).fontSize),
      tinyTargetSamples: tinyTargets.slice(0, 20).map(el => (txt(el) || el.getAttribute('aria-label') || el.tagName).slice(0, 50) + ' ' + Math.round(el.getBoundingClientRect().width) + 'x' + Math.round(el.getBoundingClientRect().height)),
      buttons,
      bodyText: document.body.innerText.replace(/\\n{3,}/g, '\\n\\n').slice(0, 6000),
      ariaLive: [...document.querySelectorAll('[aria-live]')].map(e => e.getAttribute('aria-live') + ':' + txt(e).slice(0,40)),
    };
  })()`);

  // mobile pass
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await new Promise((r) => setTimeout(r, 1200));
  const mobile = await evalJS(cdp, `(() => {
    const vis = (el) => { const s = getComputedStyle(el); const r = el.getBoundingClientRect(); return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
    const inter = [...document.querySelectorAll('a,button,input,select,textarea,[onclick]')].filter(vis);
    return {
      viewport: { w: innerWidth, h: innerHeight },
      scrollW: document.documentElement.scrollWidth,
      overflowX: document.documentElement.scrollWidth > innerWidth + 2,
      offscreen: inter.filter(el => { const r = el.getBoundingClientRect(); return r.right > innerWidth + 2 || r.left < -2; }).slice(0, 12).map(el => (el.innerText || el.tagName).trim().replace(/\\s+/g,' ').slice(0,50)),
      tiny: inter.filter(el => { const r = el.getBoundingClientRect(); return r.width < 40 || r.height < 40; }).length,
      interactive: inter.length,
    };
  })()`);
  await cdp.send('Emulation.clearDeviceMetricsOverride');
  return { name, metrics, mobile };
}

async function main() {
  const cdp = await getPage();
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Log.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const targets = [
    ['home', 'http://localhost:3000/', { wait: 7000, scroll: true }],
    ['console-next', 'http://localhost:3000/console', { wait: 2500 }],
    ['studio', 'http://localhost:8080/ui/index.html', { wait: 3000, scroll: false }],
    ['landing-static', 'http://localhost:8080/frontend/public/landing.html', { wait: 2500, scroll: true }],
    ['console-static', 'http://localhost:8080/frontend/public/console.html', { wait: 2500 }],
    ['operator', 'http://localhost:8080/scratch/ux-audit/operator.html', { wait: 2500 }],
    ['dashboard', 'http://localhost:8080/scratch/ux-audit/dashboard.html', { wait: 2500 }],
    ['pricing', 'http://localhost:8080/frontend/pricing.html', { wait: 2000 }],
    ['admin', 'http://localhost:8080/frontend/admin-dashboard.html', { wait: 2000 }],
    ['voice-selector', 'http://localhost:8080/frontend/voice-selector.html', { wait: 2000 }],
    ['voice-client', 'http://localhost:8080/frontend/voice-client.html', { wait: 2000 }],
  ];
  const out = [];
  for (const [name, url, opts] of targets) {
    try {
      const r = await runAudit(cdp, name, url, opts);
      out.push(r);
      console.log('AUDITED', name, 'h1=', r.metrics.h1.length, 'smallText=', r.metrics.counts.smallText, 'tiny=', r.metrics.counts.tinyTargets, 'mobileOverflow=', r.mobile.overflowX);
    } catch (e) {
      console.log('FAILED', name, e.message.slice(0, 300));
    }
  }

  // Behavior probe: Next homepage CTAs + console tabs
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await cdp.send('Page.navigate', { url: 'http://localhost:3000/' });
  await new Promise(r => setTimeout(r, 6500));
  const homeProbe = await evalJS(cdp, `(() => {
    const btns = [...document.querySelectorAll('a,button')].map(b => ({t:(b.innerText||'').trim().slice(0,50), href:b.getAttribute('href')}));
    const tool = [...document.querySelectorAll('a,button')].find(b => /launch the tool/i.test(b.innerText||''));
    let before = location.href;
    if (tool) tool.click();
    return { before, after: location.href, buttons: btns };
  })()`);
  await new Promise(r => setTimeout(r, 1500));
  const homeProbeAfter = await evalJS(cdp, `({url: location.href, title: document.title})`);

  await cdp.send('Page.navigate', { url: 'http://localhost:3000/console' });
  await new Promise(r => setTimeout(r, 2500));
  const consoleTabs = await evalJS(cdp, `(() => {
    const nav = [...document.querySelectorAll('nav button')];
    const before = document.querySelector('main').innerText.length;
    const names = nav.map(b => b.innerText.trim());
    const results = [];
    for (const b of nav) {
      b.click();
      results.push({ tab: b.innerText.trim(), hash: location.hash, mainLen: document.querySelector('main').innerText.length });
    }
    return { names, before, results, activeAfter: nav.map(b=>b.className.includes('border-b-2')) };
  })()`);

  console.log('\n=== HOME CTA PROBE ===');
  console.log(JSON.stringify({ homeProbe, homeProbeAfter }, null, 2).slice(0, 2500));
  console.log('\n=== CONSOLE TAB PROBE ===');
  console.log(JSON.stringify(consoleTabs, null, 2).slice(0, 2500));

  await import('node:fs').then(fs => fs.writeFileSync('/Users/urjitupadhyay/Desktop/Voive agent/scratch/ux-audit/audit.json', JSON.stringify(out, null, 2)));
  await import('node:fs').then(fs => fs.writeFileSync('/Users/urjitupadhyay/Desktop/Voive agent/scratch/ux-audit/probes.json', JSON.stringify({ homeProbe, homeProbeAfter, consoleTabs }, null, 2)));
  cdp.close();
}

main().catch(e => { console.error(e); process.exit(1); });
