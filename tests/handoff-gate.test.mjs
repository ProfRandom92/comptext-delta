import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import test from 'node:test';
import { checkHandoff } from '../tools/verify-handoff.mjs';

const revision = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'ascii' }).trim();
const head = '567972544dd78fe9bfabe403dbc18955da0f394a7417a004086033edc74a8ce6';
const receipt = 'examples/synthetic.receipt.json';
const source = 'examples/synthetic.json';
const config = { revision, head, receipt, source };
const stale = '9cccb5f40d2e0fecdc391e62a5dd566f007b197e';

test('missing anchor stops before Git or evidence reads', async () => {
  const calls = [];
  const stop = (what) => () => { calls.push(what); };
  for (const bad of [undefined, '', '0'.repeat(63), 'f'.repeat(63) + '\n']) {
    await assert.rejects(checkHandoff({ ...config, head: bad }, {
      head: stop('git'), blob: stop('blob'), verify: stop('verify'),
    }), { code: 'independent-head-required' });
  }
  assert.deepEqual(calls, []);
});

test('wrong revision only inspects local HEAD', async () => {
  const calls = [];
  await assert.rejects(checkHandoff(config, {
    head: () => { calls.push('git'); return '0'.repeat(40); },
    blob: () => calls.push('blob'), verify: () => calls.push('verify'),
  }), { code: 'revision-mismatch' });
  assert.deepEqual(calls, ['git']);
});

test('rejects out-of-repo or non-JSON artifact references without Git', async () => {
  for (const path of ['../synthetic.json', '/tmp/receipt.json', '.git/config', 'a:foo.json']) {
    await assert.rejects(checkHandoff({ ...config, receipt: path }, {}),
      { code: 'invalid-artifact-path' });
  }
});

test('real CLI accepts the pinned committed synthetic proof', () => {
  const run = cli(config);
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.stderr, '');
  assert.deepEqual(JSON.parse(run.stdout), { valid: true, head, source_replayed: true, revision });
});

test('real CLI declines missing head, stale revision, missing blob and false head', () => {
  for (const [changes, code] of [
    [{ head: undefined }, 'independent-head-required'],
    [{ revision: revision === stale ? '0'.repeat(40) : stale }, 'revision-mismatch'],
    [{ source: 'examples/not-committed.json' }, 'committed-artifact-unavailable'],
    [{ head: 'a'.repeat(64) }, 'receipt-verification-failed'],
  ]) {
    const result = cli({ ...config, ...changes });
    assert.equal(result.status, 2, result.stderr);
    assert.equal(result.stdout, '');
    assert.equal(result.stderr.trim(), 'comptext-delta handoff: ' + code);
  }
});

function cli(args) {
  const flags = Object.entries(args).flatMap(([k, v]) => v === undefined ? [] : ['--' + k, v]);
  return spawnSync(process.execPath, ['tools/verify-handoff.mjs', ...flags], { encoding: 'utf8' });
}
