const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const out='docs/design-review/final';
const base=process.env.TOPPER_BASE_URL || 'http://localhost:3011';
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1280,height:900}});
 const result={checks:[],errors:[],responses:[]};
 page.on('pageerror',e=>result.errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error')result.responses.push({url:page.url(),text:m.text()})});
 const check=(name,pass)=>{result.checks.push({name,passed:!!pass});assert(pass,name)};
 try{
  await page.goto(base,{waitUntil:'networkidle'});
  check('Successful landing has zero console errors',result.responses.length===0);
  await page.keyboard.press('Tab');
  check('Landing navigation receives keyboard focus',await page.evaluate(()=>document.activeElement.tagName==='A'));
  await page.goto(base+'/sign-up',{waitUntil:'networkidle'});
  for(const width of [360,768,1280,1920]){await page.setViewportSize({width,height:900});check('Team access fits '+width+'px',await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));}
  await page.setViewportSize({width:1280,height:900});
  await page.screenshot({path:out+'/signup-1280.png'});
  await page.goto(base+'/sign-in',{waitUntil:'networkidle'});
  await page.screenshot({path:out+'/signin-clean-1280.png'});
  let found=false;
  for(let i=0;i<30;i++){await page.keyboard.press('Tab');if(await page.evaluate(()=>document.activeElement.textContent?.includes('Pause video'))){found=true;break;}}
  check('Auth video pause is keyboard reachable',found);
  await page.keyboard.press('Space');
  check('Keyboard pauses auth video',await page.getByRole('button',{name:'Resume video'}).getAttribute('aria-pressed')==='true');
  found=false;
  for(let i=0;i<30;i++){await page.keyboard.press('Tab');if(await page.evaluate(()=>document.activeElement.textContent?.includes('Explore the synthetic demo'))){found=true;break;}}
  check('Demo sign-in is keyboard reachable',found);
  await page.keyboard.press('Enter');await page.waitForURL('**/workbench');await page.getByRole('heading',{name:'Your evidence, in focus.'}).waitFor();
  check('Keyboard-only demo authentication succeeds',page.url().endsWith('/workbench'));
  result.responses=[];
  await page.reload({waitUntil:'networkidle'});
  await page.getByRole('heading',{name:'Your evidence, in focus.'}).waitFor();
  check('Authenticated dashboard has zero console errors',result.responses.length===0);
  check('No uncaught errors in supplementary run',result.errors.length===0);
 }finally{fs.writeFileSync(out+'/access-results.json',JSON.stringify(result,null,2));await browser.close()}
 console.log('PASS: '+result.checks.length+' supplementary assertions');
})().catch(e=>{console.error(e.message);process.exitCode=1});
