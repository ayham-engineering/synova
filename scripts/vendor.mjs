// Copies the font files this tool serves out of node_modules into shell/static.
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
// Retired: the animation library (motion is the Web Animations API now) and a face.
rmSync("shell/static/vendor", { recursive: true, force: true });
// Retired faces (the 2026-12 datasheet redesign replaced all three).
for (const old of [
  "Inter-OFL.txt", "InterVariable-latin.woff2",
  "Fraunces-latin.woff2", "Fraunces-OFL.txt",
  "SourceSerif4-latin.woff2", "SourceSerif4-italic-latin.woff2", "SourceSerif4-OFL.txt",
  "IBMPlexSans-latin.woff2", "IBMPlexSans-OFL.txt",
]) rmSync(`shell/static/fonts/${old}`, { force: true });
