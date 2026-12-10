// Design preview without Tauri: file paths are served by Vite instead of Tauri's asset protocol.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@tauri-apps/api/core": fileURLToPath(new URL("./src/preview-tauri.ts", import.meta.url)) } },
  optimizeDeps: { entries: ["preview.html"] },
  server: { port: 1430, fs: { allow: [root] } },
  define: {
    "import.meta.env.VITE_PREVIEW_DATA": JSON.stringify(`${root}app/preview-data`),
    "import.meta.env.VITE_PREVIEW_VIDEO": JSON.stringify(`${root}spike/videos/OaHaOdCxDXw.mp4`),
  },
});
