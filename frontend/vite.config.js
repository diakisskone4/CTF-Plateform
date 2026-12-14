import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // Flask sert ce dossier : Node n'est pas nécessaire le jour du CTF.
  // Images en fichiers séparés : la politique de sécurité (CSP) refuse les images « data: ».
  build: { outDir: '../plateforme/web', emptyOutDir: true, assetsInlineLimit: 0 },
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
