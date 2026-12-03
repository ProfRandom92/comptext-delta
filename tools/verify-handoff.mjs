// Read-only handoff check. Run from the trusted Delta repository root.
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const OPTIONS = new Set(['revision', 'head', 'receipt', 'source']);
const fullHex = (value, n) => typeof value === 'string'
  && value.length === n && ! /[^0-9a-f]/.test(value);
const stop = (code) => { throw Object.assign(new Error(code), { code }); };
const validPath = (path) => typeof path === 'string' && path.length <= 192
  && path.endsWith('.json') && path.split('/').every((part) =>
    /^[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(part) && !/[\r\n]|\.$/.test(part));

function git(args, maxBuffer) {
  return execFileSync('git', ['--no-replace-objects', ...args], {
    windowsHide: true, timeout: 5000, maxBuffer, stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, GIT_NO_LAZY_FETCH: '1', GIT_TERMINAL_PROMPT: '0' },
  });
}

export async function checkHandoff({ revision, head, receipt, source }, io = {
  head: () => git(['rev-parse', '--verify', 'HEAD^{commit}'], 4096).toString('ascii').trim(),
  blob: (rev, path) => git(['cat-file', 'blob', rev + ':' + path], 2_000_000),
  verify: async (bytes, trust, original) =>
    (await import('./verify-receipt.mjs')).verify(bytes, trust, original),
}) {
  if (!fullHex(head, 64)) stop('independent-head-required');
  if (!fullHex(revision, 40)) stop('full-revision-required');
  if (!validPath(receipt) || !validPath(source) || receipt === source) stop('invalid-artifact-path');
  let actual;
  try { actual = io.head(); }
  catch { stop('revision-unavailable'); }
  if (actual !== revision) stop('revision-mismatch');
  let input, evidence;
  try {
    input = io.blob(revision, source);
    evidence = io.blob(revision, receipt);
  } catch { stop('committed-artifact-unavailable'); }
  let result;
  try { result = await io.verify(evidence, head, input); }
  catch { stop('receipt-verification-failed'); }
  return { ...result, revision };
}

function options(argv) {
  const values = Object.create(null);
  for (let i = 0; i < argv.length; i += 2) {
    const flag = argv[i];
    const name = flag.slice(2);
    if (!flag.startsWith('--') || !OPTIONS.has(name) || Object.hasOwn(values, name)
      || argv[i + 1] === undefined || argv[i + 1].startsWith('--')) stop('invalid-arguments');
    values[name] = argv[i + 1];
  }
  return values;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const result = await checkHandoff(options(process.argv.slice(2)));
    process.stdout.write(JSON.stringify(result) + '\n');
  } catch (error) {
    process.stderr.write('comptext-delta handoff: ' + (error.code ?? 'unexpected-error') + '\n');
    process.exitCode = 2;
  }
}
