// Run with Playwright available on NODE_PATH; the application needs no extra runtime dependency.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const base = process.env.TOPPER_BASE_URL || 'http://localhost:3011';
const directory = path.resolve('docs/design-review/final');
fs.mkdirSync(directory, { recursive: true });
const results = { checks: [], pageErrors: [], consoleErrors: [], performance: {}, screenshots: [], recordings: [] };
function check(name, condition, detail) {
  results.checks.push({ name, passed: !!condition, detail });
  assert(condition, name + ': ' + JSON.stringify(detail));
}
function observe(page) {
  page.on('pageerror', error => results.pageErrors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') results.consoleErrors.push({ page: page.url(), text: message.text() }); });
}
async function shot(page, name, fullPage = false) {
  const file = path.join(directory, name + '.png');
  await page.screenshot({ path: file, fullPage, animations: 'disabled' });
  results.screenshots.push(name + '.png');
}
async function noOverflow(page, name) {
  const metrics = await page.evaluate(() => ({ width: innerWidth, scrollWidth: document.documentElement.scrollWidth }));
  check(name, metrics.scrollWidth <= metrics.width, metrics);
}
async function main() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await context.newPage(); observe(page);
    await page.goto(base, { waitUntil: 'networkidle' });
    for (const width of [360, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(250);
      await noOverflow(page, `Landing fits ${width}px`);
      await shot(page, 'landing-' + width);
    }
    await page.setViewportSize({ width: 1280, height: 900 });
    for (const selector of ['.statement', '.dashboard-reveal', '.landing-flow', '.landing-features', '.landing-closing']) {
      await page.locator(selector).scrollIntoViewIfNeeded();
      await page.waitForTimeout(300);
      await shot(page, 'section-' + selector.slice(1));
    }
    await page.getByRole('button', { name: 'Review', exact: true }).click();
    check('Product preview is interactive', await page.getByRole('heading', { name: 'Independent eyes. Clear judgments.' }).isVisible());

    await page.goto(base + '/sign-in');
    await page.getByLabel('Email address').waitFor();
    await page.getByLabel('Email address').fill('demo@topper.local');
    await page.getByLabel('Password', { exact: true }).fill('invalid-demo-password');
    await page.getByRole('button', { name: 'Show password' }).click();
    check('Password visibility control', await page.locator('#password').getAttribute('type') === 'text');
    await page.getByRole('button', { name: 'Open workbench', exact: true }).click();
    await page.locator('.auth-error').waitFor();
    check('Invalid sign-in has an inline alert', await page.locator('.auth-error').getAttribute('role') === 'alert');
    await page.getByRole('button', { name: 'Hide password' }).click();
    for (const width of [360, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 }); await noOverflow(page, `Sign-in fits ${width}px`);
      if ([360, 1280].includes(width)) await shot(page, 'signin-' + width, true);
    }
    await page.getByRole('button', { name: 'Explore the synthetic demo' }).click();
    await page.waitForURL('**/workbench');
    await page.getByRole('heading', { name: 'Your evidence, in focus.' }).waitFor();
    check('Demo sign-in opens authenticated dashboard', page.url().endsWith('/workbench'));
    for (const width of [360, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 }); await page.waitForTimeout(200);
      await noOverflow(page, `Dashboard fits ${width}px`);
      check(`Synthetic disclosure remains visible at ${width}px`, await page.locator('.topbar .badge').isVisible());
      if ([360, 1280].includes(width)) await shot(page, 'dashboard-' + width, true);
    }
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.keyboard.press('Control+k');
    check('Real keyboard search shortcut', await page.getByRole('textbox', { name: 'Search experiments' }).evaluate(element => element === document.activeElement));
    await page.getByLabel('Execution status').selectOption('complete');
    check('Status filter updates', await page.getByLabel('Execution status').inputValue() === 'complete');
    await page.getByLabel('Quality metric').selectOption('rougeL');
    await page.locator('.quality-controls select').nth(1).selectOption('safety');
    await page.locator('.chart-table-alt summary').click();
    check('Metric and slice update chart table', (await page.locator('.chart-table-alt').innerText()).includes('ROUGE-L'));
    await page.getByRole('button', { name: 'Board', exact: true }).click();
    check('Workflow board is actionable without invented drag transitions', await page.locator('.workflow-card').count() > 0 && await page.locator('.workflow-card[draggable=true]').count() === 0);
    await page.getByRole('button', { name: 'Table', exact: true }).click();
    await page.locator('.dashboard-experiments .table-link').first().click();
    check('Drawer focuses its close control', await page.locator('#drawer-close').evaluate(element => element === document.activeElement));
    await page.keyboard.press('Escape');
    check('Real Escape closes drawer and restores focus', await page.locator('.evidence-drawer').count() === 0 && await page.evaluate(() => document.activeElement.id.startsWith('inspect-')));
    await page.getByRole('button', { name: 'Compare models', exact: true }).click();
    await page.getByRole('tab', { name: 'Case explorer', exact: false }).click();
    await page.keyboard.press('ArrowRight');
    check('Comparison tabs support arrow-key navigation', await page.getByRole('tab', { name: 'Evidence records', exact: true }).getAttribute('aria-selected') === 'true');

    const reducedContext = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
    const reduced = await reducedContext.newPage(); observe(reduced);
    await reduced.goto(base, { waitUntil: 'networkidle' });
    const reducedState = await reduced.evaluate(() => ({ matches: matchMedia('(prefers-reduced-motion: reduce)').matches, videos: document.querySelectorAll('video').length, beats: [...document.querySelectorAll('.hero-beat')].map(element => getComputedStyle(element).visibility), position: getComputedStyle(document.querySelector('.hero-sticky')).position }));
    check('Real reduced-motion emulation uses static readable chapters', reducedState.matches && reducedState.videos === 0 && reducedState.beats.every(value => value === 'visible') && reducedState.position !== 'sticky', reducedState);
    await shot(reduced, 'reduced-motion', true);
    await reducedContext.close();

    const missingContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await missingContext.route(/\/media\/.*\.(mp4|webm)$/, route => route.abort());
    const missing = await missingContext.newPage(); observe(missing);
    await missing.goto(base, { waitUntil: 'networkidle' });
    await missing.waitForFunction(() => !document.querySelector('.hero-sticky .media-layer.active video'));
    check('Blocked video retains poster and usable CTA', await missing.locator('.hero-sticky .media-layer.active img').evaluate(image => image.complete && image.naturalWidth > 0) && await missing.locator('.hero-actions .button').isVisible());
    await shot(missing, 'missing-video');
    await missingContext.close();

    const partialContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await partialContext.route(/\/media\/landing-1\.(mp4|webm)$/, route => route.abort());
    const partial = await partialContext.newPage(); observe(partial);
    await partial.goto(base, { waitUntil: 'networkidle' });
    await partial.waitForFunction(() => !document.querySelector('.hero-sticky video[data-index="0"]'));
    await partial.evaluate(() => window.scrollTo(0, (document.querySelector('.hero-story').offsetHeight - innerHeight) * .5));
    await partial.waitForFunction(() => { const video = document.querySelector('.hero-sticky .media-layer.active video'); return video?.dataset.index === '1' && !video.paused && video.currentTime > 0; });
    check('Later chapters still play after the first video fails', true);
    await partialContext.close();

    const perfContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    await perfContext.addInitScript(() => { window.__qaLcp = 0; window.__qaCls = 0; new PerformanceObserver(list => { for (const entry of list.getEntries()) window.__qaLcp = entry.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); new PerformanceObserver(list => { for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.__qaCls += entry.value; }).observe({ type: 'layout-shift', buffered: true }); });
    const perf = await perfContext.newPage(); observe(perf);
    await perf.goto(base, { waitUntil: 'networkidle' }); await perf.waitForTimeout(1500);
    results.performance.desktop = await perf.evaluate(() => ({ lcpMs: window.__qaLcp, cls: window.__qaCls }));
    check('Desktop LCP below 2.5 seconds', results.performance.desktop.lcpMs > 0 && results.performance.desktop.lcpMs < 2500, results.performance.desktop);
    const session = await perfContext.newCDPSession(perf);
    await session.send('Network.enable'); await session.send('Network.setCacheDisabled', { cacheDisabled: true });
    await session.send('Network.emulateNetworkConditions', { offline: false, latency: 400, downloadThroughput: 50 * 1024, uploadThroughput: 50 * 1024, connectionType: 'cellular3g' });
    await perf.reload({ waitUntil: 'domcontentloaded', timeout: 90000 });
    await perf.getByRole('heading', { level: 1 }).waitFor({ timeout: 90000 });
    await perf.waitForTimeout(1500);
    results.performance.slow3g = await perf.evaluate(() => ({ lcpMs: window.__qaLcp, cls: window.__qaCls, heading: document.querySelector('h1').textContent }));
    check('Slow 3G approximation keeps landing readable', !!results.performance.slow3g.heading, results.performance.slow3g);
    await shot(perf, 'slow-3g'); await perfContext.close();

    const recordingContext = await browser.newContext({ viewport: { width: 1280, height: 800 }, recordVideo: { dir: directory, size: { width: 1280, height: 800 } } });
    const recording = await recordingContext.newPage(); observe(recording);
    await recording.goto(base, { waitUntil: 'networkidle' });
    for (let step = 0; step < 16; step++) { await recording.mouse.wheel(0, 160); await recording.waitForTimeout(180); }
    await recording.waitForTimeout(700);
    const video = recording.video(); await recordingContext.close();
    await video.saveAs(path.join(directory, 'hero-scroll.webm')); results.recordings.push('hero-scroll.webm');
    check('No uncaught JavaScript errors', results.pageErrors.length === 0, results.pageErrors);
    await context.close();
  } finally {
    fs.writeFileSync(path.join(directory, 'results.json'), JSON.stringify(results, null, 2));
    await browser.close();
  }
  console.log(`PASS: ${results.checks.length} browser assertions; screenshots and scroll recording saved.`);
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
