import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    include: ["tests/**/*.{test,spec}.{ts,tsx}"],
    setupFiles: ["./tests/setup.ts"],
    // Keep the class names as written, so tests can look for them.
    css: { modules: { classNameStrategy: "non-scoped" } },
  },
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
});
