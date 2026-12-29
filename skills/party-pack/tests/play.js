// Plays a built quiz on a small phone: node play.js DIR   (DIR holds index.html; pictures go to DIR/shots)
const path = require('path'), fs = require('fs'), assert = require('assert'), http = require('http'), { chromium } = require('playwright');
(async () => {
  const dir = path.resolve(process.argv[2]), shots = path.join(dir, 'shots');
  // Served the way a real host does; browsers can drop a file:// page's storage on reload.
  const server = http.createServer((q, r) => { r.setHeader('content-type', 'text/html; charset=utf-8'); r.end(fs.readFileSync(path.join(dir, 'index.html'))); });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  const url = `http://127.0.0.1:${server.address().port}/`;
  fs.mkdirSync(shots, { recursive: true });
  const browser = await chromium.launch();
  let want;
  for (const [mode, text] of [['light', 100], ['dark', 100], ['light', 200], ['dark', 200]]) {
    const context = await browser.newContext({ viewport: { width: 360, height: 680 }, hasTouch: true, isMobile: true,
      deviceScaleFactor: 1, colorScheme: mode });
    const page = await context.newPage(), errors = [], outside = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => { if (!r.url().startsWith(url)) outside.push(r.url()); });
    const bigger = () => page.addStyleTag({ content: `html{font-size:${text}%}` });
    await page.goto(url); await bigger();
    const D = JSON.parse(await page.locator('#data').textContent()), points = xs => xs.reduce((n, x) => n + D.points[x.level], 0);
    const shot = async name => {
      await page.waitForTimeout(80);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      assert(wide <= 360, `${name} ${mode} ${text}% is ${wide}px wide`);
      const small = await page.$$eval('button,nav a,a.big,input', els => els.filter(x => x.offsetParent && x.getBoundingClientRect().height < 44).length);
      assert.equal(small, 0, name + ' has small targets');
      await page.waitForFunction(() => { const n = document.querySelector('nav'); return n.offsetHeight <= 90 || getComputedStyle(n).position === 'static'; });
      await page.screenshot({ path: path.join(shots, `${mode}-${text}-${name}.png`), fullPage: true });
    };
    await shot('1-start');
    await page.click('[data-go=find]');
    for (const f of D.find) await page.click(`[data-find="${f.id}"]`);
    await page.click(`[data-find="${D.find[0].id}"]`);                       // tapping again takes it back
    want = points(D.find.slice(1));
    assert((await page.textContent('#tally')).includes(`for ${want} points`));
    await shot('2-find');
    await page.click('nav a[href="#recall"]');
    assert.equal(await page.locator('.opt').count(), 0, 'Game 2 must start closed');
    await shot('3-closed'); await page.click('[data-open]');
    for (const [i, q] of D.recall.entries()) {
      const right = i % 4 !== 1, pick = right ? q.answer : q.options.find(o => o !== q.answer);
      await page.locator('.opt').nth(q.options.indexOf(pick)).click();
      if (right) want += D.points[q.level];
      assert.equal(await page.locator('.opt.right').count(), 1);
      assert.equal(await page.locator('.opt.wrong').count(), right ? 0 : 1);
      if (i < 2) await shot('4-' + (right ? 'right' : 'wrong'));
      if (i === 3) { await page.reload(); await bigger(); assert.equal(await page.locator('.opt.right').count(), 1, 'progress survives a reload'); }
      await page.click('[data-next]');
    }
    await page.click('main [data-go=score]');
    assert.equal(+(await page.textContent('.num')), want);
    await shot('5-score');
    await page.click('main [data-go=poll]');
    await page.locator('[data-vote=favorite]').first().click();
    await page.locator(`[data-vote="${D.poll[0].id}"]`).first().click();
    await page.fill('#from', 'Sprout');
    const message = await page.inputValue('#msg');
    for (const part of [`My score: ${want} of`, D.poll[0].options[0], 'From: Sprout']) assert(message.includes(part), part);
    assert(!/\bsent\b/i.test(await page.textContent('#said')), 'never claim it was sent');
    await context.grantPermissions(['clipboard-read', 'clipboard-write']).catch(() => {});
    await page.click('[data-copy]');
    await page.waitForFunction(() => document.getElementById('said').textContent);
    assert(/Copied|selected above/.test(await page.textContent('#said')));
    for (const [kind, scheme] of [['sms', 'sms:'], ['email', 'mailto:']]) {
      const link = page.locator(`a[data-${kind === 'sms' ? 'sms' : 'mail'}]`);
      if (!D.contact[kind]) { assert.equal(await link.count(), 0); continue; }
      const href = await link.getAttribute('href');
      assert(href.startsWith(scheme + D.contact[kind]) && decodeURIComponent(href).includes('From: Sprout'), href);
    }
    assert.equal(await page.locator('a[data-form]').count(), D.form ? 1 : 0);
    await shot('6-vote');
    await page.click('nav a[href="#score"]');
    await page.click('[data-ask]'); await page.click('[data-keep]');
    assert.equal(+(await page.textContent('.num')), want);
    await page.click('[data-ask]'); await page.click('[data-wipe]'); await page.click('nav a[href="#score"]');
    assert.equal(+(await page.textContent('.num')), 0);
    assert.deepEqual(errors, []); assert.deepEqual(outside, [], 'the page must load nothing from outside');
    await context.close();
  }
  await browser.close(); server.close();
  console.log('PLAY_OK whole quiz played in light and dark, at normal and double text size; score', want, '; pictures in', shots);
})().catch(e => { console.error('FAILED', e.message); process.exit(1); });
