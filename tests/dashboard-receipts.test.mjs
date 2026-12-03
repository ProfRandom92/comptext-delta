import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { runInNewContext } from 'node:vm';

const html = readFileSync('dashboard/index.html', 'utf8');
const script = html.match(/<script>([\s\S]+?)<\/script>/)[1];
const v1 = readFileSync('examples/synthetic.receipt.json', 'utf8');
const v2 = readFileSync('examples/intervals.receipt.json', 'utf8');

class Element {
  constructor(tag='root') { this.tag=tag; this.children=[]; this.textContent=''; this.hidden=true; }
  append(child) { this.children.push(child); }
  replaceChildren() { this.children.length=0; }
  addEventListener(type, cb) { assert.equal(type,'change'); this.read=cb; }
  set innerHTML(_) { throw new Error('receipt must render as text'); }
  get visibleText() { return [this.textContent,...this.children.map(x=>x.visibleText)].join(' ').replace(/\s+/g,' ').trim(); }
}
function harness() {
  const elements=Object.fromEntries(['receipt','status','view'].map(id=>[id,new Element()]));
  runInNewContext(script,{document:{
    getElementById: id=>elements[id], createElement: tag=>new Element(tag),
  }});
  const pick = (...files) => { elements.receipt.files=files; return elements.receipt.read(); };
  return { elements, pick };
}
const fixture = (text,name='receipt.json') => ({name,size:Buffer.byteLength(text),text:async()=>text});

test('V1 remains readable with original evidence IDs and no V2 section', async()=>{
  const {elements,pick}=harness();
  await pick(fixture(v1,'v1.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/V1 erkannt, Integrität ungeprüft/);
  assert.match(elements.view.visibleText,/"ABSENT".*"e2".*Beleg-IDs.*e1 e2/);
  assert.match(elements.view.visibleText,/Flight Recorder.*3 Schritte/);
  assert.doesNotMatch(elements.view.visibleText,/Wirksame Widerrufe/);
});

test('V2 shows both clocks and the retracted assertion and retractor from the frozen example',async()=>{
  const {elements,pick}=harness();
  await pick(fixture(v2,'v2.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/V2 erkannt, Integrität ungeprüft/);
  assert.match(elements.view.visibleText,/Gültig am 5 Wissensstand 9/);
  assert.match(elements.view.visibleText,/"PRESENT".*"original".*Beleg-IDs.*original/);
  assert.match(elements.view.visibleText,/Wirksame Widerrufe.*corrected widerrufen durch.*withdraw-correction/);
  assert.match(elements.view.visibleText,/intervals\.resolved/);
});

test('V2 with no active removal shows an explicit empty section',async()=>{
  const r=JSON.parse(v2);
  r.result.retractions=[];
  const {elements,pick}=harness();
  await pick(fixture(JSON.stringify(r)));
  // A deliberately changed receipt is not authenticated by the UI.
  assert.match(elements.status.textContent,/Integrität ungeprüft/);
  assert.match(elements.view.visibleText,/Keine wirksamen Widerrufe/);
});

test('unknown or mislabeled schema, malformed pairs and size are rejected and hide the prior receipt',async()=>{
  const {elements,pick}=harness();
  const invalid=JSON.parse(v2); invalid.result.retractions=[{target:'corrected',by:'<img>'}];
  const unknown=JSON.parse(v1); unknown.schema='comptext.delta.receipt.v3';
  const mislabeled=JSON.parse(v1); mislabeled.schema='comptext.delta.receipt.v2'; mislabeled.result.retractions=[];
  await pick(fixture(v2));
  for (const bad of [invalid,unknown,mislabeled]) {
    await pick(fixture(JSON.stringify(bad)));
    assert.equal(elements.view.hidden,true);
    assert.equal(elements.view.children.length,0);
    assert.match(elements.status.textContent,/Nicht geladen/);
  }
  await pick({name:'oversize.json',size:2097153,text:async()=>assert.fail('read over size limit')});
  assert.match(elements.status.textContent,/größer als 2 MiB/);
});

test('a late read never replaces a newer pick, and V1 evidence is literal text',async()=>{
  const {elements,pick}=harness();
  let resolve;
  const slow=pick({name:'slow-v2.json',size:100,text:()=>new Promise(r=>{resolve=r})});
  const marker='<img src=x onerror=alert(1)>';
  const changed=JSON.parse(v1); changed.result.evidence_ids.push(marker);
  await pick(fixture(JSON.stringify(changed),'new-v1.json'));
  resolve(v2);
  await slow;
  assert.match(elements.status.textContent,/new-v1\.json.*V1/);
  assert.ok(elements.view.visibleText.includes(marker));
  assert.doesNotMatch(elements.view.visibleText,/Wirksame Widerrufe/);
});

test('receiver exports distinguish claimed source verification from a scoped projection',async()=>{
  const {elements,pick}=harness();
  const response={schema:'comptext.delta.scoped-result.v1',receipt_scope:'scoped_projection',
    origin_verified:false,receipt:JSON.parse(v2)};
  await pick(fixture(JSON.stringify(response)));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/Nur Paket-Replay/);
  assert.match(elements.status.textContent,/Integrit\u00e4t ungepr\u00fcft/);
  response.origin_verified=true;
  await pick(fixture(JSON.stringify(response)));
  assert.match(elements.status.textContent,/Quellenpr\u00fcfung laut Export/);
  assert.match(elements.status.textContent,/nicht unabh\u00e4ngig verifiziert/);
  assert.match(elements.view.visibleText,/Wirksame Widerrufe/);
});

test('invalid receiver exports show rejection and clear previously rendered data',async()=>{
  const {elements,pick}=harness();
  await pick(fixture(v2));
  for (const [origin,receipt] of [['true',JSON.parse(v2)],[true,JSON.parse(v1)]]) {
    const bad={schema:'comptext.delta.scoped-result.v1',receipt_scope:'scoped_projection',
      origin_verified:origin,receipt};
    await pick(fixture(JSON.stringify(bad)));
    assert.match(elements.status.textContent,/Abgelehnt/);
    assert.equal(elements.view.hidden,true);
    assert.equal(elements.view.children.length,0);
  }
});
