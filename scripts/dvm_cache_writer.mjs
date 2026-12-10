import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

/** Pass this as readBatch's onResult callback; each browser observation persists
 * through the same validated/locked/atomic store served by the local Python API.
 */
export function persistDvmResult(row) {
  return new Promise((resolve, reject) => {
    const child = spawn('python3', [fileURLToPath(new URL('./dvm_cache.py', import.meta.url)), '--import-file', '-'], { stdio: ['pipe', 'ignore', 'pipe'] });
    let error = '';
    child.stderr.on('data', chunk => { error += chunk; });
    child.on('error', reject);
    child.on('close', code => code === 0 ? resolve() : reject(new Error(error || 'DVM cache write failed')));
    child.stdin.on('error', reject);
    child.stdin.end(JSON.stringify([row]));
  });
}
