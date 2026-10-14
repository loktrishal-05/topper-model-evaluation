const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const base = process.argv[2];
assert(base?.startsWith('https://'), 'Provide the HTTPS app URL.');
const credentials = JSON.parse(fs.readFileSync('.cache/hosted/backend-environment.json', 'utf8'));
const results = { url: base, checks: [], consoleErrors: [], pageErrors: [], failedResponses: [] };
const check = (name, pass) => { results.checks.push({ name, passed: !!pass }); assert(pass, name); };
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.on('console', message => { if (message.type() === 'error') results.consoleErrors.push(message.text()); });
    page.on('pageerror', error => results.pageErrors.push(error.message));
    page.on('response', response => { if (response.status() >= 400) results.failedResponses.push({ path: new URL(response.url()).pathname, status: response.status() }); });
    const response = await page.goto(base, { waitUntil: 'networkidle' });
    check('Hosted landing returns 200', response.status() === 200);
    check('Landing has no console errors', results.consoleErrors.length === 0);
    for (const width of [360, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      check('Landing fits ' + width + 'px', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(base + '/sign-in', { waitUntil: 'networkidle' });
    results.loggedOutSessionProbeMessages = [...results.consoleErrors];
    results.loggedOutSessionProbeResponses = [...results.failedResponses];
    check('Logged-out session probe has no unexpected errors', results.consoleErrors.every(message => message === 'Failed to load resource: the server responded with a status of 401 ()') && results.failedResponses.every(response => response.path === '/api/auth/me' && response.status === 401));
    results.consoleErrors = [];
    results.failedResponses = [];
    check('Sign-in is enabled', await page.locator('#email').isEnabled());
    check('Local demo credentials are unavailable', await page.getByRole('button', { name: 'Explore the synthetic demo' }).count() === 0);
    await page.locator('#email').fill(credentials.BOOTSTRAP_EMAIL);
    await page.locator('#password').fill(credentials.BOOTSTRAP_PASSWORD);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/workbench', { timeout: 60000 });
    await page.getByRole('heading', { name: 'Your evidence, in focus.' }).waitFor({ timeout: 60000 });
    check('Owner authentication opens dashboard', page.url().endsWith('/workbench'));
    check('Secure HTTP-only session cookie is set', (await page.context().cookies()).some(c => c.name === 'topper_session' && c.secure && c.httpOnly));
    await page.reload({ waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Your evidence, in focus.' }).waitFor();
    check('Session survives reload', true);
    for (const width of [360, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      check('Dashboard fits ' + width + 'px', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.screenshot({ path: 'docs/design-review/final/hosted-dashboard-1280.png', fullPage: true });
    check('Successful authentication and dashboard have no console errors', results.consoleErrors.length === 0 && results.failedResponses.length === 0);
    check('No uncaught browser errors', results.pageErrors.length === 0);
  } finally {
    fs.mkdirSync('docs/design-review/final', { recursive: true });
    fs.writeFileSync('docs/design-review/final/hosted-app-results.json', JSON.stringify(results, null, 2));
    await browser.close();
  }
  console.log('PASS: ' + results.checks.length + ' hosted app assertions.');
})().catch(error => { console.error(error.message); process.exitCode = 1; });
