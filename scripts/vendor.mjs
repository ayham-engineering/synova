// Copies the font files and the presentation animation library this tool serves out of node_modules into shell/static.
// Run `npm ci && npm run vendor` after changing package.json. The copied
// files are committed so the app needs no Node at run time and no network.
import { copyFileSync, mkdirSync, rmSync } from "node:fs";

const fonts = "node_modules/@fontsource-variable";
const files = [
  [`${fonts}/chivo/files/chivo-latin-wght-normal.woff2`, "shell/static/fonts/Chivo-latin.woff2"],
  [`${fonts}/chivo/files/chivo-latin-wght-italic.woff2`, "shell/static/fonts/Chivo-italic-latin.woff2"],
  [`${fonts}/chivo/LICENSE`, "shell/static/fonts/Chivo-OFL.txt"],
  [`${fonts}/source-code-pro/files/source-code-pro-latin-wght-normal.woff2`, "shell/static/fonts/SourceCodePro-latin.woff2"],
  [`${fonts}/source-code-pro/LICENSE`, "shell/static/fonts/SourceCodePro-OFL.txt"],
];
mkdirSync("shell/static/fonts", { recursive: true });
for (const [from, to] of files) copyFileSync(from, to);
// GSAP animates presentation mode only; every other page uses the Web
// Animations API. Its licence (GSAP standard no-charge licence) is named in
// the header of the minified file.
mkdirSync("shell/static/vendor", { recursive: true });
copyFileSync("node_modules/gsap/dist/gsap.min.js", "shell/static/vendor/gsap.min.js");
// Retired faces (the 2026-12 datasheet redesign replaced all three).
for (const old of [
  "Inter-OFL.txt", "InterVariable-latin.woff2",
  "Fraunces-latin.woff2", "Fraunces-OFL.txt",
  "SourceSerif4-latin.woff2", "SourceSerif4-italic-latin.woff2", "SourceSerif4-OFL.txt",
  "IBMPlexSans-latin.woff2", "IBMPlexSans-OFL.txt",
]) rmSync(`shell/static/fonts/${old}`, { force: true });
