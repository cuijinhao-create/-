import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,        // 👈 强制指定端口为 5173
    strictPort: true,  // 👈 设为 true，如果 5173 被占用直接报错退出，不再自动顺延
  }
})
