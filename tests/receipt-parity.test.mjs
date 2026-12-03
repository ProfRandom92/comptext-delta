import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { canonical, parseStrict, replay, verify } from '../tools/verify-receipt.mjs';

const fixture = readFileSync('examples/synthetic.json');
const anchor = '567972544dd78fe9bfabe403dbc18955da0f394a7417a004086033edc74a8ce6';
const query = { subject: 'x', effective: 5, recorded: 9 };
const asBytes = (doc) => Buffer.from(canonical(doc) + '\n', 'ascii');
const python = process.env.PYTHON || 'python';

function receipt() { return replay(parseStrict(fixture), query); }

test('trusted fixed vector, withdrawal, unknown, input order independence', () => {
  const valid = receipt();
  assert.equal(valid.head, anchor);
  assert.equal(valid.result.witness, 'e2');
  assert.equal(verify(asBytes(valid), anchor, fixture).source_replayed, true);
  assert.equal(replay(parseStrict(fixture), { ...query, recorded: 12 }).result.state, 'WITHDRAWN');
  assert.equal(replay(parseStrict(fixture), { ...query, effective: -1 }).result.state, 'UNKNOWN');
  const reordered = parseStrict(fixture);
  reordered.events.reverse();
  assert.equal(verify(asBytes(valid), anchor, asBytes(reordered)).valid, true);
});

test('rejects altered receipt, wrong trusted head and changed source', () => {
  const original = receipt();
  const tampered = structuredClone(original);
  tampered.result.state = 'PRESENT';
  const changed = parseStrict(fixture);
  changed.events[0].recorded = 3;
  for (const [body, head, source] of [
    [asBytes(tampered), anchor, fixture],
    [asBytes(original), 'a'.repeat(64), fixture],
    [asBytes(original), anchor, asBytes(changed)],
    [Buffer.from(' ' + canonical(original)), anchor, fixture],
    [Buffer.from('{"schema":"wrong",' + canonical(original).slice(1)), anchor, fixture],
  ]) assert.throws(() => verify(body, head, source));
});

test('rejects bad input contracts and malformed JSON', () => {
  const body = fixture.toString();
  for (const bad of [
    body.replace('"id": "e1"', '"id": "e1", "\\u0069d": "e1"'),
    body.replace('"effective": 2', '"effective": 2.0'),
    body.replace('"effective": 2', '"effective": true'),
    body.replace('"effective": 2', '"effective": 2147483648'),
    body.replace('"id": "e1"', '"id": "e2"'),
    body.replace('"recorded": 12', '"recorded": 9'),
    body.replace('"state": "ABSENT"', '"state": "OTHER"'),
    body.replace('"id": "e1"', '"id": "e1\\n"'),
    '\ufeff' + body,
    '['.repeat(15) + ']'.repeat(15),
  ]) assert.throws(() => replay(parseStrict(Buffer.from(bad)), query));
  assert.throws(() => parseStrict(Buffer.from([0xff])));
  assert.throws(() => parseStrict(Buffer.alloc(2_000_001)));
});

test('75 byte-exact receipt comparisons with Python plus 2 integer-edge vectors', () => {
  const requests = [];
  for (const subject of ['x', 'y', 'none']) {
    for (const effective of [-2, 2, 4, 5, 8]) {
      for (const recorded of [-1, 2, 4, 9, 12]) {
        requests.push({ subject, effective, recorded });
      }
    }
  }
  requests.push(
    { subject: 'x', effective: -2147483647, recorded: 2147483647 },
    { subject: 'x', effective: 2147483647, recorded: -2147483647 },
  );
  const script = [
    'import json,sys',
    'from pathlib import Path',
    'from comptext_delta.contracts import canonical,load',
    'from comptext_delta.replay import replay',
    'src = load(Path("examples/synthetic.json").read_bytes())',
    'for q in json.load(sys.stdin):',
    '    sys.stdout.buffer.write(canonical(replay(src, **q)) + b"\\n")',
  ].join('\n');
  const proc = spawnSync(python, ['-B', '-c', script], {
    input: JSON.stringify(requests), encoding: 'utf8',
  });
  assert.equal(proc.status, 0, proc.error?.message || proc.stderr);
  const vectors = proc.stdout.trimEnd().split('\n');
  assert.equal(vectors.length, requests.length);
  const source = parseStrict(fixture);
  requests.forEach((q, i) => assert.equal(canonical(replay(source, q)), vectors[i]));
});

test('standalone Node CLI exercises real Python output and a pinned head', () => {
  const dir = mkdtempSync(join(tmpdir(), 'delta-receipt-'));
  const output = join(dir, 'receipt.json');
  try {
    const produced = spawnSync(python, ['-B', '-m', 'comptext_delta', 'replay',
      'examples/synthetic.json', '--subject', 'x', '--effective', '5', '--recorded', '9']);
    assert.equal(produced.status, 0, produced.stderr?.toString());
    writeFileSync(output, produced.stdout);
    const check = (head) => spawnSync(process.execPath, ['tools/verify-receipt.mjs',
      output, 'examples/synthetic.json', '--head', head], { encoding: 'utf8' });
    assert.equal(check(anchor).status, 0);
    assert.deepEqual(JSON.parse(check(anchor).stdout),
      { valid: true, source_replayed: true, head: anchor });
    assert.equal(check('b'.repeat(64)).status, 2);
    assert.equal(check('b'.repeat(64)).stdout, '');
  } finally { try { unlinkSync(output); } catch (error) { if (error.code !== 'ENOENT') throw error; }
    rmdirSync(dir); }
});
