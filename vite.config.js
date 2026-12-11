import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [tailwindcss()],
  build: {
    outDir: 'static/react',
    emptyOutDir: false,
    rollupOptions: {
      input: { app: 'frontend/main.jsx', maintenance: 'frontend/maintenance.jsx', walkthrough: 'frontend/walkthrough.jsx' },
      output: { entryFileNames: '[name].js', assetFileNames: '[name][extname]' },
    },
  },
});
