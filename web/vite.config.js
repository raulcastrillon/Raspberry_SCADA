import { defineConfig } from "vite";
import compression from 'vite-plugin-compression';
import { createHtmlPlugin } from 'vite-plugin-html';
import path from 'path';

export default defineConfig({
  resolve: {
    alias: {
      '@components': path.resolve(__dirname, 'src/components'),
      '@pages': path.resolve(__dirname, 'src/pages'),
      '@ui': path.resolve(__dirname, 'src/ui'), // otro ejemplo
      'react': path.resolve(__dirname, 'src/ui/microreact.js'), //alias para react
    }
  },
  esbuild: {
    jsxFactory: "React.createElement",
    jsxFragment: "React.Fragment", // Actualizado para usar Fragment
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
    outDir: '../data/www' // aquí defines el nuevo directorio
  },
  plugins: [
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
      deleteOriginFile: true,
    }),
  ],
  server: {
    proxy: {
      '/api/': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
});
