import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { canonical, parseStrict } from '../tools/verify-receipt.mjs';
import { replayIntervals, verifyIntervals } from '../tools/verify-intervals.mjs';

const fixture = JSON.parse(readFileSync('tests/fixtures/v2-inventory-oracle.json'));
const vectors = JSON.parse(readFileSync('tests/fixtures/v2-pinned-vectors.json'));
const source = { schema: 'comptext.delta.events.v2', events: fixture.events };
const bytes = (value) => Buffer.from(canonical(value) + '\n', 'ascii');
const demoHead = '9c41a8bb8f58b7f5fd5d04a013b28cd4ce53a7ca8375bb779da6c1df6a49f20a';
const example = 'examples/intervals.receipt.json';
const input = 'examples/intervals.json';
const ordered = (row) => ({ subject: row.subject, effective: row.effective, recorded: row.recorded });

test('all 14 frozen receipt hashes plus full human-specified results match', () => {
  assert.equal(vectors.length, 14);
  fixture.checks.forEach(({ label, ...expected }, i) => {
    const out = replayIntervals(source, ordered(expected));
    assert.deepEqual(out.result, expected, label);
    assert.deepEqual({ label, head: out.head,
      bytes_sha256: createHash('sha256').update(bytes(out)).digest('hex') }, vectors[i], label);
    assert.equal(verifyIntervals(bytes(out), vectors[i].head, bytes(source)).valid, true);
  });
});

test('direct byte comparison with Python for the 14 inventory queries', () => {
  const script = [
    'from pathlib import Path',
    'from comptext_delta.contracts import load,canonical',
    'from comptext_delta.intervals import replay,EVENTS_SCHEMA',
    'import sys',
    'f=load(Path("tests/fixtures/v2-inventory-oracle.json").read_bytes())',
    'for q in f["checks"]:',
    '    out=replay(dict(schema=EVENTS_SCHEMA,events=f["events"]),q["subject"],q["effective"],q["recorded"])',
    '    sys.stdout.buffer.write(canonical(out)+b"\\n")',
  ].join('\n');
  const py = spawnSync(process.env.PYTHON || 'python', ['-B', '-c', script]);
  assert.equal(py.status, 0, py.error?.message || py.stderr?.toString());
  const node = Buffer.concat(fixture.checks.map((row) => bytes(replayIntervals(source, ordered(row)))));
  assert.deepEqual(node, py.stdout);
});

test('strict V2 verification keeps V1 and mutated material out', () => {
  const pinned = readFileSync(example);
  const raw = readFileSync(input);
  const head = demoHead;
  const repaired = parseStrict(pinned);
  repaired.result.retractions = [];
  const doc = parseStrict(raw);
  doc.events.find((row) => row.id === 'withdraw-y').recorded = 10;
  assert.throws(() => verifyIntervals(bytes(repaired), head, raw));
  assert.throws(() => verifyIntervals(pinned, head, bytes(doc)));
  assert.throws(() => verifyIntervals(pinned, '', raw));
  assert.throws(() => verifyIntervals(readFileSync('examples/synthetic.receipt.json'), head, raw));
  assert.throws(() => verifyIntervals(pinned, head,
    Buffer.from(raw.toString().replace('"recorded": 1', '"recorded": 1, "recorded": 1'))));
  assert.throws(() => replayIntervals(source, { subject: 'stock:bin-a', effective: true, recorded: 1 }));
});

test('real Node CLI verifies the fixed example without invoking Python', () => {
  const pinned = readFileSync(example);
  const cli = (head) => spawnSync(process.execPath, [
    'tools/verify-intervals.mjs', example, input, '--head', head,
  ], { encoding: 'utf8' });
  const result = cli(demoHead);
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), { valid: true, head: demoHead, source_replayed: true });
  const rejected = cli('a'.repeat(64));
  assert.equal(rejected.status, 2);
  assert.equal(rejected.stdout, '');
});
