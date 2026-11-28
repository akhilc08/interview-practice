// Excalidraw loads its fonts from EXCALIDRAW_ASSET_PATH + "fonts/...". Point it at the folder this script is
// served from (the fonts ship beside app.js), instead of its CDN, which the artifact page blocks.
// Kept in a module (no inline <script>) so a strict CSP can't block it. Must be imported before Excalidraw.
const here = import.meta.url;
window.EXCALIDRAW_ASSET_PATH = new URL("./", here).href;
