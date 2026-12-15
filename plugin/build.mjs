import * as esbuild from "esbuild";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.join(__dirname, "dist");
fs.mkdirSync(distDir, { recursive: true });

// 1. Bundle MCP Server (Node ESM)
await esbuild.build({
  entryPoints: [path.join(__dirname, "src", "server.ts")],
  outfile: path.join(distDir, "server.mjs"),
  bundle: true,
  format: "esm",
  platform: "node",
  target: "node20",
  packages: "external",
  sourcemap: false,
});

// 2. Bundle MCP App client script (browser IIFE) and inline into single HTML file
const appBundle = await esbuild.build({
  entryPoints: [path.join(__dirname, "src", "app.ts")],
  bundle: true,
  format: "iife",
  platform: "browser",
  target: "es2020",
  minify: true,
  write: false,
});

const jsCode = appBundle.outputFiles[0].text;
const cssCode = fs.readFileSync(path.join(__dirname, "src", "app.css"), "utf8");
const htmlTemplate = fs.readFileSync(path.join(__dirname, "src", "app.html"), "utf8");

// Prevent accidental </script> termination inside bundled JS
const safeJs = jsCode.replace(/<\/script>/gi, "<\\/script>");
const finalHtml = htmlTemplate
  .replace("/*__APP_CSS__*/", () => cssCode)
  .replace("/*__APP_JS__*/", () => safeJs);

fs.writeFileSync(path.join(distDir, "app.html"), finalHtml, "utf8");

const serverSize = (fs.statSync(path.join(distDir, "server.mjs")).size / 1024).toFixed(1);
const htmlSize = (fs.statSync(path.join(distDir, "app.html")).size / 1024).toFixed(1);
console.log(`Built dist/server.mjs (${serverSize} KB) and dist/app.html (${htmlSize} KB)`);
