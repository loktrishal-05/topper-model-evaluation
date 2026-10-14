const fs = require('node:fs');
const assert = require('node:assert/strict');
const english = JSON.parse(fs.readFileSync('lib/locales/en.json', 'utf8'));
const placeholders = value => (value.match(/\{\d+\}/g) || []).sort();
for (const locale of ['ta', 'hi', 'te']) {
  const translated = JSON.parse(fs.readFileSync(`lib/locales/${locale}.json`, 'utf8'));
  assert.deepEqual(Object.keys(translated).sort(), Object.keys(english).sort(), locale + ' must have every interface key');
  for (const [key, text] of Object.entries(translated)) {
    assert(typeof text === 'string' && text.trim(), locale + ': empty translation');
    assert.deepEqual(placeholders(text), placeholders(english[key]), locale + ': placeholder mismatch for ' + key);
  }
  const track = fs.readFileSync(`public/media/guide-${locale}.vtt`, 'utf8').replace(/\r\n/g, '\n');
  assert(track.startsWith('WEBVTT\n\n'), locale + ': valid caption header');
  assert.equal((track.match(/ --> /g) || []).length, 103, locale + ': complete guide caption track');
  console.log('PASS:', locale, Object.keys(translated).length, 'interface keys and 103 captions.');
}
// Localization must never replace machine values or decision comparisons.
const models = fs.readFileSync('components/workspace-views.tsx', 'utf8');
for (const provider of ['Imported','huggingface-text','huggingface-image']) assert(models.includes(`value="${provider}"`));
assert(!fs.readFileSync('components/comparison.tsx','utf8').includes('=== strings.s088'));
console.log('PASS: machine provider values and release-state comparison are invariant.');
