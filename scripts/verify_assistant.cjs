const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const base = process.env.TOPPER_BASE_URL || 'http://localhost:3012';
const result = { url:base, checks:[], speechOutput:'Browser language dispatch tested with a speech-synthesis stub; physical playback requires device voices.' };
const check=(name,value)=>{result.checks.push({name,passed:!!value});assert(value,name);};
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+path.resolve('.cache/hosted/voice-fixture.wav')]});
 try{
  const context=await browser.newContext({permissions:['microphone'],viewport:{width:1280,height:900}});
  await context.addInitScript(()=>{
   window.__spokenLanguages=[];
   window.SpeechSynthesisUtterance=class { constructor(text){this.text=text;} };
   Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>['en-IN','ta-IN','hi-IN','te-IN'].map(lang=>({lang})),cancel:()=>{},speak:utterance=>{window.__spokenLanguages.push(utterance.lang);queueMicrotask(()=>utterance.onend?.());}}});
  });
  const page=await context.newPage();await page.goto(base+'/guide',{waitUntil:'networkidle'});
  await page.locator('.assistant-launcher').click();await page.locator('.assistant-panel').waitFor();
  const prompts={en:'How do I start comparing models in TOPPER?',ta:'TOPPER-ல் மாதிரிகளை ஒப்பிடத் தொடங்குவது எப்படி?',hi:'TOPPER में मॉडल की तुलना कैसे शुरू करूँ?',te:'TOPPERలో నమూనాల పోలికను ఎలా ప్రారంభించాలి?'};
  const scripts={en:/[a-zA-Z]/,ta:/[\u0b80-\u0bff]/,hi:/[\u0900-\u097f]/,te:/[\u0c00-\u0c7f]/};
  for(const language of ['en','ta','hi','te']){
   await page.locator('.assistant-language select').selectOption(language);
   let passed=false;
   for(let attempt=0;attempt<3;attempt++){
    await page.locator('.assistant-panel header button').first().click();
    await page.locator('#assistant-input').fill(prompts[language]);await page.locator('.assistant-actions .send').click();
    await page.waitForFunction(()=>document.querySelector('.assistant-source')||document.querySelector('.assistant-notice'),{},{timeout:70000});
    if(await page.locator('.assistant-source').count()){passed=true;break;}
    if(attempt<2)await page.waitForTimeout(30000);
   }
   check(language+': real Groq streamed reply',passed);
   const text=await page.locator('.assistant-message.assistant p').last().innerText();
   check(language+': reply uses expected script',scripts[language].test(text));
   check(language+': grounded guide citation',await page.locator('.assistant-source').last().getAttribute('href')==='/guide');
   await page.locator('.assistant-message.assistant .text-button').last().click();
   check(language+': speech language dispatch (stub)',(await page.evaluate(()=>window.__spokenLanguages)).at(-1)===language+'-IN');
  }
  await page.locator('.assistant-language select').selectOption('en');
  await page.locator('.assistant-panel header button').first().click();
  await page.locator('.assistant-actions button[type=button]').click();
  await page.waitForFunction(()=>document.querySelector('.assistant-actions button[aria-pressed=true]'));
  await page.waitForTimeout(4500);await page.locator('.assistant-actions button[aria-pressed=true]').click();
  await page.waitForFunction(()=>document.querySelector('#assistant-input').value.length>5,{},{timeout:70000});
  check('Chrome fixture microphone capture + real Groq transcription', (await page.locator('#assistant-input').inputValue()).length>5);
  check('Voice transcript waits for user review rather than auto-send',await page.locator('.assistant-message').count()===0);
  await page.screenshot({path:'docs/design-review/final/assistant-voice-1280.png'});
 }finally{fs.writeFileSync('docs/design-review/final/assistant-results.json',JSON.stringify(result,null,2));await browser.close();}
 console.log('PASS:',result.checks.length,'assistant integration checks.');
})().catch(error=>{console.error(error.message);process.exitCode=1;});
