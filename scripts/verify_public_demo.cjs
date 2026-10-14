const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const base = process.env.TOPPER_BASE_URL || 'http://localhost:3012';
(async () => {
 fs.mkdirSync('.cache/hosted',{recursive:true});
 const browser = await chromium.launch({channel:'chrome',headless:true});
 const checks = [];
 const check = (name, passed) => { checks.push({name,passed:!!passed}); assert(passed,name); };
 try {
  const page = await browser.newPage({viewport:{width:360,height:900}});
  await page.goto(base+'/sign-in',{waitUntil:'networkidle'});
  const health = await page.request.get(base+'/api/health');
  const settings = await health.json();
  check('Public demo is enabled without enabling development demo mode',settings.public_demo && (base.startsWith('https:') ? !settings.demo_mode : true));
  for (const language of ['en','ta','hi','te']) {
   const catalog = JSON.parse(fs.readFileSync(`lib/locales/${language}.json`,'utf8'));
   await page.getByTestId('language-selector').first().selectOption(language);
   await page.locator('#email').fill(''); await page.locator('#password').fill('');
   await page.getByRole('button',{name:catalog['Use demo account'],exact:true}).click();
   check(language+': button fills the demo email',await page.locator('#email').inputValue()===settings.demo_credentials.email);
   check(language+': button fills the demo password',await page.locator('#password').inputValue()===settings.demo_credentials.password);
   check(language+': filling credentials leaves sign-in under visitor control',new URL(page.url()).pathname==='/sign-in');
   await page.evaluate(()=>document.fonts.ready);
   check(language+': demo sign-in fits mobile',await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await page.getByTestId('language-selector').first().selectOption('en');
  await page.locator('button[type=submit]').click();
  await page.waitForURL('**/workbench'); await page.locator('.page-head h1').waitFor();
  check('Visitor can sign in and open the workbench',new URL(page.url()).pathname==='/workbench');
  const workspace = await (await page.request.get(base+'/api/workspace')).json();
  check('Visitor sees seeded synthetic demo data',workspace.demo_mode && workspace.datasets.some(item=>item.synthetic) && workspace.models.length>=2 && workspace.experiments.length>=1);
  const projects = await (await page.request.get(base+'/api/projects')).json();
  check('Visitor has access only to the public demo project',projects.projects.length===1 && projects.projects[0].id==='public-demo');
  await page.locator('.sidebar .nav-item').filter({hasText:'Projects & account'}).first().click();
  check('Shared-account password controls are hidden',await page.locator('input[name=current_password]').count()===0);
  check('Shared-workspace notice is visible',(await page.locator('#main').innerText()).includes('shared with all visitors'));
  await page.setViewportSize({width:1280,height:900});
  await page.locator('.sidebar .nav-item').filter({hasText:'Workspace settings'}).first().click();
  check('Demo member-management controls are hidden',await page.getByRole('button',{name:'Add member',exact:true}).count()===0);
  await page.setViewportSize({width:360,height:900});
  await page.screenshot({path:'.cache/hosted/public-demo-mobile.png',fullPage:true});
 } finally {
  fs.writeFileSync('.cache/hosted/public-demo-results.json',JSON.stringify({url:base,checks},null,2));
  await browser.close();
 }
 console.log('PASS:',checks.length,'public demo browser checks.');
})().catch(error=>{console.error(error.message);process.exitCode=1;});
