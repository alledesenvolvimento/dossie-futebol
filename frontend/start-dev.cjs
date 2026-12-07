const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

function readRootEnv() {
  const envPath = path.resolve(__dirname, '..', '.env');
  const values = {};
  if (!fs.existsSync(envPath)) {
    return values;
  }
  for (const rawLine of fs.readFileSync(envPath, 'utf-8').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#') || !line.includes('=')) {
      continue;
    }
    const idx = line.indexOf('=');
    values[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
  }
  return values;
}

const env = readRootEnv();
const port = env.FRONTEND_PORT;
if (!port) {
  console.error('FRONTEND_PORT não definida no .env na raiz.');
  process.exit(1);
}

const ngBin = path.resolve(__dirname, 'node_modules', '@angular', 'cli', 'bin', 'ng.js');
const child = spawn(
  process.execPath,
  [ngBin, 'serve', '--host', '127.0.0.1', '--port', port, '--proxy-config', 'proxy.conf.cjs'],
  { stdio: 'inherit', cwd: __dirname }
);
child.on('exit', (code) => process.exit(code ?? 0));
