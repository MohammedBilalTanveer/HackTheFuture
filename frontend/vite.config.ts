import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv, type Plugin } from "vite";
import { defineConfig } from "vitest/config";

/** Opens the connection to the API while the page loads (same URL and fallback as `lib/http.ts`). */
function preconnectApi(apiUrl: string): Plugin {
  const origin = new URL(apiUrl).origin;
  return {
    name: "preconnect-api",
    transformIndexHtml: () => [{ tag: "link", attrs: { rel: "preconnect", href: origin, crossorigin: "" }, injectTo: "head" }],
  };
}

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss(), preconnectApi(loadEnv(mode, process.cwd(), "VITE_").VITE_API_BASE_URL || "http://localhost:8000")],
  server: { port: 5173, strictPort: true },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: false,
    include: ["src/**/*.test.{ts,tsx}"],
  },
}));
