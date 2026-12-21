import { defineConfig } from 'vite';

export default defineConfig({
  base: '/js/vendor/board-editor/',
  build: {
    outDir: 'frontend/js/vendor/board-editor', emptyOutDir: true, assetsDir: 'assets', cssCodeSplit: false,
    rollupOptions: { input: 'frontend/js/board-editor.jsx', output: { entryFileNames: 'editor.js', chunkFileNames: 'chunks/[name]-[hash].js', assetFileNames: (asset) => asset.name?.endsWith('.css') ? 'editor.css' : 'assets/[name]-[hash][extname]' } },
  },
});
