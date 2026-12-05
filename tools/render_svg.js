// SVG-Cover in PNG rendern: node tools/render_svg.js cover.svg cover.png 3000
// Braucht Playwright mit Chromium (npm i playwright && npx playwright install chromium).
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [svgPath, outPath, size] = [process.argv[2], process.argv[3], parseInt(process.argv[4] || '3000')];
  const svg = fs.readFileSync(svgPath, 'utf8');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1000, height: 1000 }, deviceScaleFactor: size / 1000 });
  await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await p.locator('svg').screenshot({ path: outPath });
  await b.close();
})();
