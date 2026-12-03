import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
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

test('real receiver CLI stdout feeds the offline view without upgrading trust', async t=>{
  const dir=mkdtempSync(join(tmpdir(),'delta-cli-dashboard-'));
  const packet=join(dir,'museum.packet.json');
  t.after(()=>{
    if(existsSync(packet))unlinkSync(packet);
    rmdirSync(dir);
  });
  const python=process.env.PYTHON||'python';
  const subject='museum:meteorite', source='examples/museum.json';
  // Fixed fixture anchor independent of the packet generated by this test.
  const hash='c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca';
  const run=(module,args)=>spawnSync(python,['-B','-m',module,...args],
    {encoding:'utf8',timeout:15000});
  const sent=run('comptext_delta.handoff',[source,'--subject',subject,
    '--effective','13','--through','7']);
  assert.equal(sent.status,0,sent.error?.message||sent.stderr);
  writeFileSync(packet,sent.stdout,'utf8');
  const receive=(day,args=[])=>run('comptext_delta.receive',[packet,'--subject',subject,
    '--effective','13','--recorded',day,'--show-status',...args]);
  const {elements,pick}=harness();
  const projection=receive('4');
  assert.equal(projection.status,0,projection.stderr);
  assert.match(projection.stderr,/status: projection_only/);
  await pick(fixture(projection.stdout,'projected.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/Nur Paket-Replay/);
  assert.match(elements.view.visibleText,/"ABSENT".*"gallery-service"/);
  const flags=['--require-origin','--origin-source',source,'--origin-head',hash];
  const verified=receive('7',flags);
  assert.equal(verified.status,0,verified.stderr);
  assert.match(verified.stderr,/status: origin_verified/);
  await pick(fixture(verified.stdout,'verified.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/Quellenpr\u00fcfung laut Export.*nicht unabh\u00e4ngig verifiziert/);
  assert.match(elements.view.visibleText,/"PRESENT".*"standard-hours"/);
  const denied=receive('8',flags);
  assert.equal(denied.status,2,denied.stderr);
  assert.match(denied.stderr,/status: rejected/);
  assert.equal(denied.stdout,'');
  await pick(fixture(denied.stdout,'empty-after-rejection.json'));
  assert.match(elements.status.textContent,/Abgelehnt/);
  assert.equal(elements.view.hidden,true);
  assert.equal(elements.view.children.length,0);
});

test('real verified MCP handoff reaches the offline dashboard', async t=>{
  const dir=mkdtempSync(join(tmpdir(),'delta-mcp-dashboard-'));
  const packet=join(dir,'museum.packet.json');
  t.after(()=>{
    if(existsSync(packet))unlinkSync(packet);
    rmdirSync(dir);
  });
  const python=process.env.PYTHON||'python';
  const subject='museum:meteorite', source='examples/museum.json';
  const anchor='c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca';
  const generated=spawnSync(python,['-B','-m','comptext_delta.handoff',source,
    '--subject',subject,'--effective','13','--through','7'],{encoding:'utf8',timeout:15000});
  assert.equal(generated.status,0,generated.error?.message||generated.stderr);
  writeFileSync(packet,generated.stdout,'utf8');
  const frames=[
    {id:1,method:'initialize',params:{protocolVersion:'2025-06-18',capabilities:{},
      clientInfo:{name:'dashboard-test',version:'1'}}},
    {method:'notifications/initialized'},
    {id:2,method:'tools/call',params:{name:'verified_handoff',arguments:{recorded:7}}},
  ].map(frame=>JSON.stringify({jsonrpc:'2.0',...frame})).join('\n')+'\n';
  const server=spawnSync(python,['-B','-m','comptext_delta.mcp_stdio','--scoped-packet',packet,
    '--origin-source',source,'--origin-head',anchor,'--subject',subject,'--effective','13',
    '--through','7'],{input:frames,encoding:'utf8',timeout:15000});
  assert.equal(server.status,0,server.error?.message||server.stderr);
  const [,reply]=server.stdout.trim().split('\n').map(line=>JSON.parse(line));
  assert.equal(reply.id,2);
  assert.equal(reply.result.structuredContent.origin_verified,true);
  const {elements,pick}=harness();
  await pick(fixture(reply.result.content[0].text,'verified-mcp.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/Quellenpr\u00fcfung laut Export.*nicht unabh\u00e4ngig verifiziert/);
  assert.match(elements.view.visibleText,/"PRESENT".*"standard-hours"/);
});

test('real strict window explains matching endpoints without claiming local verification', async t=>{
  const dir=mkdtempSync(join(tmpdir(),'delta-window-dashboard-'));
  const packet=join(dir,'museum.packet.json');
  t.after(()=>{if(existsSync(packet))unlinkSync(packet);rmdirSync(dir)});
  const python=process.env.PYTHON||'python';
  const source='examples/museum.json', scope=['--subject','museum:meteorite','--effective','13'];
  const anchor='c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca';
  const run=args=>spawnSync(python,['-B',...args],{encoding:'utf8',timeout:15000});
  const sent=run(['-m','comptext_delta.handoff',source,...scope,'--through','7']);
  assert.equal(sent.status,0,sent.error?.message||sent.stderr);
  writeFileSync(packet,sent.stdout,'utf8');
  const compare=(start,end)=>run(['-c',
    'from comptext_delta.receive import decision_main; raise SystemExit(decision_main())',
    packet,...scope,'--recorded-window',start,end,'--origin-source',source,'--origin-head',anchor]);

  const result=compare('2','7');
  assert.equal(result.status,0,result.stderr);
  const {elements,pick}=harness();
  await pick(fixture(result.stdout,'museum-window.json'));
  assert.equal(elements.view.hidden,false);
  assert.match(elements.status.textContent,/Zeitfenster.*Quellenpr\u00fcfung laut Export.*nicht unabh\u00e4ngig verifiziert/);
  assert.match(elements.view.visibleText,/Zustand unver\u00e4ndert.*Belege ge\u00e4ndert/);
  assert.match(elements.view.visibleText,/Vorher.*2.*PRESENT.*standard-hours.*Nachher.*7.*PRESENT.*standard-hours/);
  assert.match(elements.view.visibleText,/Tag 4.*Meldung.*gallery-service.*Tag 7.*Widerruf.*cancel-service.*gallery-service/);
  assert.match(elements.view.visibleText,/Quellhash laut Export/);
  assert.doesNotMatch(elements.view.visibleText,/Flight Recorder/);

  const same=compare('7','7');
  assert.equal(same.status,0,same.stderr);
  await pick(fixture(same.stdout));
  assert.match(elements.view.visibleText,/Keine Ereignisse in diesem Zeitfenster/);

  const changed=compare('4','7');
  assert.equal(changed.status,0,changed.stderr);
  await pick(fixture(changed.stdout));
  assert.match(elements.view.visibleText,/Zustand ge\u00e4ndert.*Vorher.*ABSENT.*Nachher.*PRESENT/);

  const long=JSON.parse(result.stdout);
  long.continuity.window_events=Array.from({length:101},(_,i)=>({
    recorded:4, kind:'assert', id:'change-'+String(i).padStart(3,'0'),
  }));
  await pick(fixture(JSON.stringify(long)));
  assert.match(elements.view.visibleText,/ersten 100 von 101/);
  assert.match(elements.view.visibleText,/change-099/);
  assert.doesNotMatch(elements.view.visibleText,/change-100/);

  const stale=compare('2','8');
  assert.equal(stale.status,2,stale.stderr);
  assert.equal(stale.stdout,'');
  for(const mutate of [
    w=>{w.origin_verified='true'},
    w=>{w.origin_sha256='0'.repeat(65)},
    w=>{w.continuity.window_events.reverse()},
    w=>{w.continuity.window_events[0].recorded=2},
    w=>{w.continuity.window_events[1].target='<img>'},
    w=>{w.continuity.change='state'},
  ]){
    await pick(fixture(result.stdout));
    const data=JSON.parse(result.stdout); mutate(data);
    await pick(fixture(JSON.stringify(data)));
    assert.match(elements.status.textContent,/Abgelehnt/);
    assert.equal(elements.view.hidden,true);
    assert.equal(elements.view.children.length,0);
  }
  await pick(fixture(stale.stdout));
  assert.match(elements.status.textContent,/Abgelehnt/);
});
