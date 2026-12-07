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
    const key = line.slice(0, idx).trim();
    const val = line.slice(idx + 1).trim();
    values[key] = val;
  }
  return values;
}

const env = readRootEnv();
const apiHost = env.API_HOST || '127.0.0.1';
const apiPort = env.API_PORT;

module.exports = {
  '/api': {
    target: `http://${apiHost}:${apiPort}`,
    secure: false,
    changeOrigin: true,
  },
};
