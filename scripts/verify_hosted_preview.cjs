const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const base = process.argv[2];
assert(base?.startsWith('https://'), 'Provide the HTTPS preview URL.');
const results = { url: base, checks: [], consoleErrors: [], pageErrors: [], apiRequests: [] };
const check = (name, pass) => { results.checks.push({ name, passed: !!pass }); assert(pass, name); };
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.on('console', message => { if (message.type() === 'error') results.consoleErrors.push(message.text()); });
    page.on('pageerror', error => results.pageErrors.push(error.message));
    page.on('request', request => { if (new URL(request.url()).pathname.startsWith('/api/')) results.apiRequests.push(request.url()); });
    const landing = await page.goto(base, { waitUntil: 'networkidle' });
    check('Published landing returns 200', landing.status() === 200);
    check('Landing headline is visible', await page.getByRole('heading', { level: 1 }).isVisible());
    check('Published poster loads', await page.locator('.hero-sticky .media-layer.active img').evaluate(image => image.complete && image.naturalWidth > 0));
    for (const route of ['/sign-in', '/workbench']) {
      const response = await page.goto(base + route, { waitUntil: 'networkidle' });
      await page.locator('.auth-preview').waitFor();
      check(route + ' returns 200 with explicit preview notice', response.status() === 200);
      check(route + ' cannot submit credentials', await page.getByRole('button', { name: 'Open workbench', exact: true }).isDisabled());
      check(route + ' hides unavailable demo login', await page.getByRole('button', { name: 'Explore the synthetic demo' }).count() === 0);
    }
    const access = await page.goto(base + '/sign-up', { waitUntil: 'networkidle' });
    check('Team access route returns 200', access.status() === 200);
    await page.setViewportSize({ width: 360, height: 900 });
    check('Mobile access page fits viewport', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    check('Preview makes no backend requests', results.apiRequests.length === 0);
    check('Published preview has no console errors', results.consoleErrors.length === 0);
    check('Published preview has no uncaught errors', results.pageErrors.length === 0);
  } finally {
    fs.mkdirSync('docs/design-review/final', { recursive: true });
    fs.writeFileSync('docs/design-review/final/hosted-results.json', JSON.stringify(results, null, 2));
    await browser.close();
  }
  console.log(`PASS: ${results.checks.length} hosted preview assertions.`);
})().catch(error => { console.error(error.message); process.exitCode = 1; });
