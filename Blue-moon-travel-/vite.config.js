import { defineConfig } from 'vite';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  root: path.resolve(projectRoot, 'src'),
  envDir: projectRoot,
  publicDir: path.resolve(projectRoot, 'assets'),
  esbuild: {
    jsx: 'automatic'
  },
  build: {
    outDir: path.resolve(projectRoot, 'dist'),
    emptyOutDir: true
  }
});
