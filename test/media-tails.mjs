import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import media from '../src/sources/media.js';

const input = mkdtempSync(join(tmpdir(), 'media-tails-'));
try {
  writeFileSync(join(input, 'lead.wav'), '');
  let args;
  const ctx = {
    ws: { reports: input, datasets: input },
    lastJson: JSON.parse,
    runPy: async (_, argv) => {
      args = argv;
      return { ok: true, stdout: '{"built":2,"tail_stats":{"n":2},"cut_tail":["one"]}' };
    },
  };
  const result = await media.build(ctx, { input, minSec: 3, maxSec: 10, sampleRate: 44100, tailPad: 0 });
  assert.equal(args[args.indexOf('--tail-pad') + 1], '0');
  assert(!args.includes('--trim-tail'));
  assert.equal(result.tailStats.n, 2);
  assert.deepEqual(result.cutTail, ['one']);
  await media.build(ctx, { input, minSec: 3, maxSec: 10, sampleRate: 44100, trimTail: true });
  assert(args.includes('--trim-tail') && !args.includes('--tail-pad'));
  console.log('Media directory build forwards tail options and returns tail diagnostics.');
} finally {
  rmSync(input, { recursive: true, force: true });
}
