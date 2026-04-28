/**
 * Gera ícones PWA a partir de public/pwa-icon.svg.
 * - any: pwa-180.png, pwa-192.png, pwa-512.png
 * - maskable: pwa-192-maskable.png, pwa-512-maskable.png
 * Executar: npm run generate-icons
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const __dirname = dirname(fileURLToPath(import.meta.url));
const publicDir = join(__dirname, "..", "public");
const svgPath = join(publicDir, "pwa-icon.svg");
const svg = readFileSync(svgPath);

const bg = "#f1f5f9";

async function writeIcon(size, { filename = `pwa-${size}.png`, innerRatio = 0.72 } = {}) {
  const inner = Math.round(size * innerRatio);
  const resized = await sharp(svg, { density: 300 })
    .resize(inner, inner, { fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .png()
    .toBuffer();

  await sharp({
    create: {
      width: size,
      height: size,
      channels: 4,
      background: bg,
    },
  })
    .composite([{ input: resized, gravity: "center" }])
    .png()
    .toFile(join(publicDir, filename));

  console.log(`Wrote ${filename}`);
}

await writeIcon(180);
await writeIcon(192);
await writeIcon(512);
await writeIcon(192, { filename: "pwa-192-maskable.png", innerRatio: 0.84 });
await writeIcon(512, { filename: "pwa-512-maskable.png", innerRatio: 0.84 });
console.log("Done.");
