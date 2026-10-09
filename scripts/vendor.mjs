// Copies the font files this tool serves out of node_modules into shell/static.
// Run `npm ci && npm run vendor` after changing package.json. The copied
// files are committed so the app needs no Node at run time and no network.
import { copyFileSync, mkdirSync, rmSync } from "node:fs";

const fonts = "node_modules/@fontsource-variable";
const files = [
  [`${fonts}/fraunces/files/fraunces-latin-opsz-normal.woff2`, "shell/static/fonts/Fraunces-latin.woff2"],
  [`${fonts}/fraunces/LICENSE`, "shell/static/fonts/Fraunces-OFL.txt"],
  [`${fonts}/source-serif-4/files/source-serif-4-latin-opsz-normal.woff2`, "shell/static/fonts/SourceSerif4-latin.woff2"],
  [`${fonts}/source-serif-4/files/source-serif-4-latin-opsz-italic.woff2`, "shell/static/fonts/SourceSerif4-italic-latin.woff2"],
  [`${fonts}/source-serif-4/LICENSE`, "shell/static/fonts/SourceSerif4-OFL.txt"],
  [`${fonts}/ibm-plex-sans/files/ibm-plex-sans-latin-wght-normal.woff2`, "shell/static/fonts/IBMPlexSans-latin.woff2"],
  [`${fonts}/ibm-plex-sans/LICENSE`, "shell/static/fonts/IBMPlexSans-OFL.txt"],
];
mkdirSync("shell/static/fonts", { recursive: true });
for (const [from, to] of files) copyFileSync(from, to);
// Retired: the animation library (motion is the Web Animations API now) and a face.
rmSync("shell/static/vendor", { recursive: true, force: true });
// Retired face.
for (const old of ["Inter-OFL.txt", "InterVariable-latin.woff2"]) rmSync(`shell/static/fonts/${old}`, { force: true });
