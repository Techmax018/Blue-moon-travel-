import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';

const scriptDirectory = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(scriptDirectory, '..');
dotenv.config({ path: path.join(projectRoot, '.env') });

const virtualEnvPython = process.platform === 'win32'
  ? path.join(projectRoot, '.venv', 'Scripts', 'python.exe')
  : path.join(projectRoot, '.venv', 'bin', 'python');
const python = process.env.PYTHON
  || (existsSync(virtualEnvPython) ? virtualEnvPython : process.platform === 'win32' ? 'python' : 'python3');
const args = [
  '-m',
  'uvicorn',
  'app.main:app',
  '--app-dir',
  'backend',
  '--host',
  '0.0.0.0',
  '--port',
  process.env.PORT || '5000'
];

if (process.argv.includes('--reload')) args.push('--reload');

const server = spawn(python, args, {
  cwd: projectRoot,
  env: process.env,
  stdio: 'inherit'
});

server.on('error', (error) => {
  console.error(`Unable to start the API with "${python}": ${error.message}`);
  process.exitCode = 1;
});

server.on('exit', (code) => {
  process.exitCode = code ?? 1;
});

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => server.kill(signal));
}
