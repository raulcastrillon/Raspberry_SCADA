import { defineConfig } from "vite";
import compression from "vite-plugin-compression";
import { createHtmlPlugin } from "vite-plugin-html";
import preact from "@preact/preset-vite";
import path from "path";

export default defineConfig({
  resolve: {
    alias: {
      "@components": path.resolve(__dirname, "src/components"),
      "@pages": path.resolve(__dirname, "src/pages"),
    },
  },
  build: {
    minify: "terser", // Usa Terser, más potente que esbuild para minificar
    terserOptions: {
      compress: {
        drop_console: true, // elimina console.log
        drop_debugger: true, // elimina debugger
        passes: 5, // más pasadas = más compresión
      },
      mangle: true, // renombra variables
      format: {
        comments: false, // elimina comentarios
      },
    },
    outDir: "../build/firmware/data/www", // aquí defines el nuevo directorio
    target: "esnext", // target esnext para usar las últimas características de JS
  },
  plugins: [
    preact(),
    createHtmlPlugin({
      minify: {
        collapseWhitespace: true,
        removeComments: true,
        removeRedundantAttributes: true,
        removeScriptTypeAttributes: true,
        removeStyleLinkTypeAttributes: true,
        useShortDoctype: true,
        minifyCSS: true,
        minifyJS: true,
      },
    }),
    compression({
      algorithm: "gzip",
      ext: ".gz",
      threshold: 0, // todo se comprime
      deleteOriginFile: true, // elimina el archivo original
    }),
  ],
  server: {
    proxy: {
      "/api/": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
