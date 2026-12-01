import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://eqerimi.github.io",
  base: "/future-proof-book",
  output: "static",
  outDir: "./dist",
  build: { format: "directory" },
});
