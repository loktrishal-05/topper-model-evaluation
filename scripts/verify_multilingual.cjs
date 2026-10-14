const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const base = process.env.TOPPER_BASE_URL || 'http://localhost:3012';
const out = 'docs/design-review/final';
const result = { url: base, checks: [], pageErrors: [], voiceLanguages: [] };
const catalogs = Object.fromEntries(['en','ta','hi','te'].map(language => [language, JSON.parse(fs.readFileSync(`lib/locales/${language}.json`, 'utf8'))]));
const check = (name, value) => { result.checks.push({ name, passed: !!value }); assert(value, name); };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.on('pageerror', error => result.pageErrors.push(error.message));
    for (const language of ['en','ta','hi','te']) {
      await page.goto(base, { waitUntil: 'networkidle' });
      await page.getByTestId('language-selector').first().selectOption(language);
      await page.waitForFunction(language => document.documentElement.lang === language, language);
      await page.evaluate(()=>document.fonts.ready);
      await page.waitForTimeout(900);
      check(language + ': landing headline translated', await page.locator('.hero-intro h1').innerText() === catalogs[language]['Make your next model decision defensible.']);
      for (const width of [360,768,1280,1920]) {
        await page.setViewportSize({ width, height: 900 });
        check(language + ': landing fits ' + width, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      }
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.screenshot({ path: `${out}/locale-${language}-landing.png` });
      await page.goto(base + '/sign-in', { waitUntil: 'networkidle' });
      await page.waitForFunction(language => document.documentElement.lang === language, language);
      check(language + ': preference survives navigation', await page.locator('#auth-title').innerText() === catalogs[language]['Welcome back.']);
      await page.setViewportSize({ width: 360, height: 900 });
      check(language + ': auth fits mobile', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.goto(base + '/guide', { waitUntil: 'networkidle' });
      await page.waitForFunction(language => document.documentElement.lang === language, language);
      check(language + ': guide caption default', await page.locator(`track[srclang=${language}]`).getAttribute('default') !== null);
      check(language + ': guide is not autoplayed', await page.locator('video').evaluate(video => !video.autoplay && video.paused));
      check(language + ': guide fits mobile', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.setViewportSize({ width:1280,height:900 });
    await page.goto(base + '/sign-in', { waitUntil: 'networkidle' });
    await page.getByTestId('language-selector').first().selectOption('en');
    let credentials = { BOOTSTRAP_EMAIL: 'demo@topper.local', BOOTSTRAP_PASSWORD: 'topper-demo-2026' };
    if (base.startsWith('https://')) credentials = JSON.parse(fs.readFileSync('.cache/hosted/backend-environment.json','utf8'));
    await page.locator('#email').fill(credentials.BOOTSTRAP_EMAIL);
    await page.locator('#password').fill(credentials.BOOTSTRAP_PASSWORD);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/workbench');
    await page.locator('.page-head h1').waitFor();
    for (const language of ['en','ta','hi','te']) {
      await page.getByTestId('language-selector').first().selectOption(language);
      check(language + ': dashboard heading translated', await page.locator('.page-head h1').innerText() === catalogs[language]['Your evidence, in focus.']);
      await page.setViewportSize({ width:360,height:900 });
      await page.waitForFunction(language => document.documentElement.lang === language, language);
      await page.evaluate(()=>document.fonts.ready);
      await page.waitForTimeout(300);
      check(language + ': dashboard fits mobile', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.setViewportSize({ width:1280,height:900 });
    }
    await page.screenshot({ path: `${out}/locale-te-dashboard.png`, fullPage:true });
    await page.getByTestId('language-selector').first().selectOption('ta');
    for (const label of ['Datasets','Model registry','Artifact vault','Human review','Release reports','Activity','Workspace settings','Projects & account','Runtime & jobs','Compare models','Experiments']) {
      await page.locator('.sidebar .nav-item').filter({hasText:catalogs.ta[label] || label}).first().click();
      await page.waitForTimeout(250);
      check('Tamil workspace view: ' + label, await page.locator('#main').innerText().then(text => text.length > 0));
    }
    await page.getByRole('button',{name:catalogs.ta['Open TOPPER assistant'],exact:true}).click();
    await page.locator('.assistant-panel').waitFor();
    check('Assistant is localized', await page.locator('.assistant-panel header strong').innerText() === catalogs.ta['TOPPER assistant']);
    check('Assistant discloses Groq data use', await page.locator('.assistant-privacy').innerText() === catalogs.ta['Messages and microphone recordings are sent to Groq. Private workspace evidence is not shared automatically.']);
    await page.keyboard.press('Escape');
    check('Escape closes assistant and restores focus', await page.locator('.assistant-panel').count() === 0 && await page.locator('.assistant-launcher').evaluate(element=>element===document.activeElement));
    result.voiceLanguages = await page.evaluate(()=>window.speechSynthesis?.getVoices().map(voice=>voice.lang) || []);
    check('No uncaught browser errors', result.pageErrors.length === 0);
  } finally {
    fs.writeFileSync(`${out}/multilingual-results.json`,JSON.stringify(result,null,2));
    await browser.close();
  }
  console.log('PASS:',result.checks.length,'multilingual browser checks.');
})().catch(error=>{console.error(error.message);process.exitCode=1;});
