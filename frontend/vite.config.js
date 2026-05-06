import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { resolve } from 'path'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, __dirname, 'VITE_')

  function getBaseUrl() {
    const baseUrl = mode === 'production' ? env.VITE_BASE_URL : '/static/dist/'
    return baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`
  }

  return {
    plugins: [vue(), tailwindcss()],
    resolve: {
      alias: {
        '@': resolve(__dirname, 'src'),
      },
    },
    base: getBaseUrl(),
    build: {
      outDir: resolve(__dirname, '../website/static/dist'),
      emptyOutDir: true,
      manifest: true,
      rollupOptions: {
        input: {
          landing: resolve(__dirname, 'src/landing/main.js'),
          app: resolve(__dirname, 'src/app/main.js'),
        },
      },
    },
    server: {
      origin: 'http://localhost:5173',
    },
  }
})