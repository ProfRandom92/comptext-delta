// Independent CompText Delta v1 source replay. Node built-ins only.
import { createHash } from 'node:crypto';
import { closeSync, fstatSync, openSync, readSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const LIMIT = 2_000_000;
const EVENTS = 5000;
const SCHEMA = 'comptext.delta.receipt.v1';
const ZERO = '0'.repeat(64);
const STATES = new Set(['PRESENT', 'ABSENT', 'WITHDRAWN']);
const ID = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}(?![\s\S])/;
const SHA = /^[a-f0-9]{64}(?![\s\S])/;
const fail = (message) => { throw new Error(message); };

export function readBounded(path) {
  const fd = openSync(path, 'r');
  try {
    if (!fstatSync(fd).isFile()) fail('expected a regular file');
    const data = Buffer.alloc(LIMIT + 1);
    let used = 0;
    while (used < data.length) {
      const n = readSync(fd, data, used, data.length - used, null);
      if (n === 0) return data.subarray(0, used);
      used += n;
    }
    fail('input size limit');
  } finally { closeSync(fd); }
}

// Node JSON.parse alone collapses duplicate object keys. Use it only to
// decode individual string tokens, then check decoded member names.
export function parseStrict(bytes) {
  if (!Buffer.isBuffer(bytes) || bytes.length > LIMIT) fail('input size or type');
  const src = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
  const ws = /[ \t\r\n]*/y;
  const atom = /"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4}))*"|-?(?:0|[1-9][0-9]*)|null|true|false/y;
  let i = 0;
  function space() { ws.lastIndex = i; ws.exec(src); i = ws.lastIndex; }
  function token() {
    atom.lastIndex = i;
    const match = atom.exec(src);
    if (!match) fail('invalid or unsupported JSON token');
    i = atom.lastIndex;
    const result = JSON.parse(match[0]);
    if (typeof result === 'number' && !Number.isSafeInteger(result)) fail('integer out of range');
    return result;
  }
  function consume(ch) { space(); if (src[i] !== ch) return false; i++; return true; }
  function value(depth) {
    if (depth > 12) fail('JSON nesting limit');
    if (consume('{')) {
      const result = Object.create(null);
      if (consume('}')) return result;
      do {
        space();
        if (src[i] !== '"') fail('invalid member name');
        const name = token();
        if (Object.hasOwn(result, name)) fail('duplicate JSON member');
        if (!consume(':')) fail('missing colon');
        result[name] = value(depth + 1);
      } while (consume(','));
      if (!consume('}')) fail('missing object close');
      return result;
    }
    if (consume('[')) {
      const result = [];
      if (consume(']')) return result;
      do { result.push(value(depth + 1)); } while (consume(','));
      if (!consume(']')) fail('missing array close');
      return result;
    }
    return token();
  }
  const doc = value(0);
  space();
  if (i !== src.length) fail('extra JSON input');
  return doc;
}

function fields(object, names) {
  if (!object || typeof object !== 'object' || Array.isArray(object)
    || Object.keys(object).length !== names.length || names.some(k => !Object.hasOwn(object, k))) {
    fail('unexpected fields');
  }
}
function identifier(value) {
  if (typeof value !== 'string' || !ID.test(value)) fail('invalid identifier');
}
function day(value) {
  if (!Number.isInteger(value) || Math.abs(value) > 2_147_483_647) fail('invalid time');
}
const cmp = (a, b) => a < b ? -1 : a > b ? 1 : 0;
// Only called on validated v1 ASCII fields and bounded integer values.
export function canonical(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  return '{' + Object.keys(value).sort().map(k => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
}
const hash = (value) => createHash('sha256').update(canonical(value), 'ascii').digest('hex');

export function replay(source, query) {
  fields(query, ['subject', 'effective', 'recorded']);
  identifier(query.subject);
  day(query.effective);
  day(query.recorded);
  fields(source, ['schema', 'events']);
  if (source.schema !== 'comptext.delta.events.v1' || !Array.isArray(source.events)
    || source.events.length > EVENTS) fail('invalid event envelope');
  const ids = new Set(), ranks = new Set();
  for (const e of source.events) {
    fields(e, ['id', 'subject', 'effective', 'recorded', 'state']);
    identifier(e.id);
    identifier(e.subject);
    day(e.effective);
    day(e.recorded);
    const rank = [e.subject, e.effective, e.recorded].join('|');
    if (!STATES.has(e.state) || ids.has(e.id) || ranks.has(rank)) fail('ambiguous or invalid event');
    ids.add(e.id);
    ranks.add(rank);
  }
  const events = [...source.events].sort((a, b) => cmp(a.id, b.id));
  const eligible = events.filter(e => e.subject === query.subject
    && e.effective <= query.effective && e.recorded <= query.recorded)
    .sort((a, b) => a.effective - b.effective || a.recorded - b.recorded);
  const winner = eligible.at(-1);
  const evidence_ids = eligible.map(e => e.id);
  const result = { ...query, state: winner?.state ?? 'UNKNOWN', witness: winner?.id ?? null, evidence_ids };
  let head = ZERO;
  const trace = [
    ['validated', { source_sha256: hash(events), events: events.length }],
    ['selected', { query, evidence_ids }],
    ['resolved', result],
  ].map(([stage, data]) => {
    const frame = { stage, data, prev: head };
    head = hash(frame);
    return { ...frame, hash: head };
  });
  return { schema: SCHEMA, trace, result, head };
}

export function verify(receipt, expected, source) {
  if (typeof expected !== 'string' || !SHA.test(expected)) fail('independent SHA-256 head required');
  const doc = parseStrict(receipt);
  const query = doc?.trace?.[1]?.data?.query;
  const actual = replay(parseStrict(source), query);
  if (actual.head !== expected) fail('trusted head mismatch');
  const bytes = Buffer.from(canonical(actual), 'ascii');
  const clean = receipt.at(-1) === 10 ? receipt.subarray(0, -1) : receipt;
  if (!bytes.equals(clean)) fail('receipt differs from canonical source replay');
  return { valid: true, head: actual.head, source_replayed: true };
}

function main(args) {
  if (args.length !== 4 || args[2] !== '--head') {
    fail('usage: node tools/verify-receipt.mjs RECEIPT SOURCE --head EXPECTED');
  }
  const result = verify(readBounded(args[0]), args[3], readBounded(args[1]));
  process.stdout.write(canonical(result) + '\n');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { main(process.argv.slice(2)); }
  catch { process.stderr.write('comptext-delta: input or receipt verification failed\n'); process.exitCode = 2; }
}
