// Assembles publish/: the artifact page (page.html with app.css inlined) plus the files it loads.
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const root = new URL("..", import.meta.url).pathname;
const dist = join(root, "dist");
const out = join(root, "publish");
const fontsSrc = join(root, "node_modules/@excalidraw/excalidraw/dist/prod/fonts");
const SKIP_FONTS = new Set(["Xiaolai"]); // CJK handwriting font: ~209 files / 12 MB

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

const css = readFileSync(join(dist, "app.css"), "utf8").replaceAll("</style", "<\\/style");
const page = readFileSync(join(root, "page.html"), "utf8").replace("/*APP_CSS*/", () => css);
writeFileSync(join(out, "page.html"), page);

cpSync(join(dist, "app.js"), join(out, "app.js"));
cpSync(join(dist, "chunks"), join(out, "chunks"), { recursive: true });
cpSync(join(dist, "assets"), join(out, "assets"), { recursive: true });
for (const family of readdirSync(fontsSrc)) {
  if (!SKIP_FONTS.has(family)) cpSync(join(fontsSrc, family), join(out, "fonts", family), { recursive: true });
}

const files = [];
const walk = (dir, rel = "") => {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const r = rel ? `${rel}/${e.name}` : e.name;
    if (e.isDirectory()) walk(join(dir, e.name), r);
    else if (r !== "page.html") files.push(r);
  }
};
walk(out);
writeFileSync(join(out, "files.json"), JSON.stringify(files, null, 0));
console.log(`publish/ ready: page.html + ${files.length} files`);
