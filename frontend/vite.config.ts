import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// Em dev e `preview`, `/api` é proxy para o FastAPI (evita CORS local).
// Porta do backend: `VITE_DEV_PROXY_TARGET` (ex.: http://127.0.0.1:8000) no `.env` da pasta frontend.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const target = (env.VITE_DEV_PROXY_TARGET || "http://127.0.0.1:8000").replace(
    /\/$/u,
    "",
  );
  const proxy = {
    "/api": {
      target,
      changeOrigin: true,
    },
  } as const;
  return {
    plugins: [react()],
    server: { port: 5173, proxy },
    // `npm run preview` não herda `server.proxy` — manter o mesmo mapeamento.
    preview: { port: 4173, proxy },
  };
});
