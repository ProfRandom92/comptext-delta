// Independent Node replay of the V2 interval/retraction contract.
import { createHash, timingSafeEqual } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { canonical, parseStrict, readBounded } from './verify-receipt.mjs';

const SCHEMA = 'comptext.delta.events.v2';
const RECEIPT = 'comptext.delta.receipt.v2';
const ID = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}(?![\s\S])/;
const SHA = /^[a-f0-9]{64}(?![\s\S])/;
const STATES = new Set(['PRESENT', 'ABSENT', 'WITHDRAWN']);
const fail = (message) => { throw new Error(message); };
const hash = (data) => createHash('sha256').update(canonical(data), 'ascii').digest('hex');
const rank = (a, b) => a.start - b.start || a.recorded - b.recorded;
const plain = (obj) => obj !== null && typeof obj === 'object' && !Array.isArray(obj);
const exact = (obj, names) => plain(obj) && Object.keys(obj).length === names.length
  && names.every((name) => Object.hasOwn(obj, name));
const id = (value) => typeof value === 'string' && ID.test(value);
const tick = (value) => Number.isInteger(value) && Math.abs(value) <= 2_147_483_647;

function index(source) {
  if (!exact(source, ['schema', 'events']) || source.schema !== SCHEMA
    || !Array.isArray(source.events) || source.events.length > 5000) fail('invalid V2 envelope');
  const assertions = new Map(), withdrawals = new Map(), identifiers = new Set(), ranks = new Set();
  for (const row of source.events) {
    if (!plain(row) || !id(row.id) || !tick(row.recorded) || identifiers.has(row.id)) {
      fail('invalid or duplicate event');
    }
    identifiers.add(row.id);
    switch (row.kind) {
      case 'assert': {
        if (!exact(row, ['kind', 'id', 'subject', 'start', 'end', 'recorded', 'state'])
          || !id(row.subject) || !tick(row.start) || !STATES.has(row.state)
          || (row.end !== null && (!tick(row.end) || row.end <= row.start))) {
          fail('invalid assertion');
        }
        const key = canonical([row.subject, row.start, row.recorded]);
        if (ranks.has(key)) fail('ambiguous assertion rank');
        ranks.add(key);
        assertions.set(row.id, row);
        break;
      }
      case 'retract':
        if (!exact(row, ['kind', 'id', 'target', 'recorded'])
          || !id(row.target) || withdrawals.has(row.target)) fail('invalid retraction');
        withdrawals.set(row.target, row);
        break;
      default:
        fail('unknown event kind');
    }
  }
  for (const [target, row] of withdrawals) {
    const prior = assertions.get(target);
    if (!prior || prior.recorded >= row.recorded) fail('retraction requires earlier target');
  }
  return { assertions, withdrawals };
}

export function replayIntervals(source, query) {
  if (!exact(query, ['subject', 'effective', 'recorded']) || !id(query.subject)
    || !tick(query.effective) || !tick(query.recorded)) fail('invalid query');

  const { assertions, withdrawals } = index(source);
  const known = new Map([...withdrawals].filter(([, row]) => row.recorded <= query.recorded));
  const candidates = [...assertions.values()].filter((row) =>
    row.subject === query.subject && row.recorded <= query.recorded
      && row.start <= query.effective && (row.end === null || query.effective < row.end),
  ).sort(rank);
  const remaining = candidates.filter((row) => !known.has(row.id));
  const retractions = candidates.filter((row) => known.has(row.id))
    .map((row) => ({ target: row.id, by: known.get(row.id).id }));
  const evidence_ids = remaining.map((row) => row.id);
  const winner = remaining.at(-1);
  const result = { ...query, state: winner?.state ?? 'UNKNOWN',
    witness: winner?.id ?? null, evidence_ids, retractions };

  const rows = [...source.events].sort((a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  let head = '0'.repeat(64);
  const trace = [
    ['intervals.validated', { source_sha256: hash(rows), events: rows.length }],
    ['intervals.filtered', { query, evidence_ids, retractions }],
    ['intervals.resolved', result],
  ].map(([stage, data]) => {
    const frame = { stage, data, prev: head };
    head = hash(frame);
    return { ...frame, hash: head };
  });
  return { schema: RECEIPT, head, trace, result };
}

function checkHead(expected) {
  if (typeof expected !== 'string' || !SHA.test(expected)) fail('trusted head must be SHA-256');
}

export function verifyIntervals(receipt, expected, source) {
  checkHead(expected);
  const parsed = parseStrict(receipt);
  if (!exact(parsed, ['schema', 'head', 'trace', 'result']) || parsed.schema !== RECEIPT
    || !plain(parsed.result)) fail('invalid V2 receipt');
  const { subject, effective, recorded } = parsed.result;
  const replayed = replayIntervals(parseStrict(source), { subject, effective, recorded });
  if (!timingSafeEqual(Buffer.from(replayed.head, 'hex'), Buffer.from(expected, 'hex'))) {
    fail('trusted head mismatch');
  }
  const normalized = receipt.at(-1) === 10 ? receipt.subarray(0, -1) : receipt;
  if (!Buffer.from(canonical(replayed), 'ascii').equals(normalized)) {
    fail('V2 receipt differs from source replay');
  }
  return { valid: true, head: expected, source_replayed: true };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  try {
    if (args.length !== 4 || args[2] !== '--head') {
      fail('usage: node tools/verify-intervals.mjs RECEIPT SOURCE --head EXPECTED');
    }
    checkHead(args[3]);
    const result = verifyIntervals(readBounded(args[0]), args[3], readBounded(args[1]));
    process.stdout.write(canonical(result) + '\n');
  } catch {
    process.stderr.write('comptext-delta: V2 input or receipt verification failed\n');
    process.exitCode = 2;
  }
}
