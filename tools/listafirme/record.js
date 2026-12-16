// Recorder: deschide Chrome (vizibil) pe listafirme.ro cu un profil separat,
// asteapta login-ul facut de utilizator si inregistreaza click-urile si navigarea.
// NU inregistreaza ce se tasteaza (parole etc.). Se opreste cand inchizi browserul.
const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');

const OUT = path.join(__dirname, 'recording');
const SNAP = path.join(OUT, 'pages');
fs.mkdirSync(SNAP, { recursive: true });
const LOG = path.join(OUT, 'events.jsonl');
const log = (ev) => {
  ev.t = new Date().toISOString();
  fs.appendFileSync(LOG, JSON.stringify(ev) + '\n');
  console.log(ev.type, ev.url || '', ev.text ? '| ' + ev.text : '');
};

let snapN = 0;
async function snapshot(page, reason) {
  try {
    const url = page.url();
    if (/login|autentificare|cont\/intra/i.test(url)) return; // nu salvam pagina de login
    const html = await page.content();
    const f = path.join(SNAP, String(++snapN).padStart(3, '0') + '.html');
    fs.writeFileSync(f, '<!-- ' + url + ' -->\n' + html);
    log({ type: 'snapshot', url, file: path.basename(f), reason });
  } catch (e) {}
}

const CLICK_HOOK = () => {
  if (window.__recHook) return;
  window.__recHook = true;
  const css = (el) => {
    const parts = [];
    while (el && el.nodeType === 1 && parts.length < 6) {
      let s = el.tagName.toLowerCase();
      if (el.id) { s += '#' + el.id; parts.unshift(s); break; }
      if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.');
      parts.unshift(s);
      el = el.parentElement;
    }
    return parts.join(' > ');
  };
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a,button,input,select,label,[onclick]') || e.target;
    const isPwd = a.tagName === 'INPUT' && a.type === 'password';
    window.__recClick && window.__recClick({
      selector: css(a),
      tag: a.tagName,
      text: isPwd ? '' : (a.innerText || a.value || a.getAttribute('aria-label') || '').trim().slice(0, 120),
      href: a.href || null,
      name: a.name || null,
    });
  }, true);
  document.addEventListener('submit', (e) => {
    const f = e.target;
    const fields = [...f.elements]
      .filter((x) => x.name && x.type !== 'password' && !/pass|parola|email/i.test(x.name))
      .map((x) => ({ name: x.name, value: (x.value || '').slice(0, 100) }));
    window.__recClick && window.__recClick({ submit: true, action: f.action, method: f.method, fields });
  }, true);
};

(async () => {
  const browser = await puppeteer.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: false,
    defaultViewport: null,
    userDataDir: path.join(__dirname, 'chrome-profile'),
    args: ['--start-maximized'],
  });
  const wire = async (page) => {
    await page.exposeFunction('__recClick', (d) => log({ type: d.submit ? 'submit' : 'click', url: page.url(), ...d })).catch(() => {});
    await page.evaluateOnNewDocument(CLICK_HOOK);
    await page.evaluate(CLICK_HOOK).catch(() => {});
    page.on('framenavigated', (fr) => {
      if (fr === page.mainFrame()) log({ type: 'nav', url: fr.url() });
    });
    page.on('load', () => snapshot(page, 'load'));
  };
  browser.on('targetcreated', async (t) => {
    if (t.type() === 'page') { const p = await t.page(); if (p) { log({ type: 'newtab', url: p.url() }); await wire(p); } }
  });
  const [page] = await browser.pages();
  await wire(page);
  log({ type: 'start' });
  await page.goto('https://www.listafirme.ro/', { waitUntil: 'domcontentloaded' });
  console.log('\n>>> Ai 30 de secunde sa te loghezi. Apoi navigheaza normal pana la pagina unei firme.');
  console.log('>>> Cand termini, inchide fereastra Chrome.\n');
  await new Promise((r) => browser.on('disconnected', r));
  log({ type: 'end' });
})();
