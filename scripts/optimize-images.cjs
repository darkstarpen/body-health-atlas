// Re-encode for web delivery; preserve the original illustrations and their grids.
const sharp = require('sharp');
const fs = require('node:fs/promises');
const path = require('node:path');
const root = path.resolve(__dirname, '..');

(async () => {
  const symptomDir = path.join(root, 'assets', 'symptoms');
  const files = [path.join(root, 'assets', 'anatomy.png'),
    ...(await fs.readdir(symptomDir)).filter(f => f.endsWith('.png')).map(f => path.join(symptomDir, f))];
  let original = 0, optimized = 0;
  for (const file of files) {
    const relative = path.relative(root, file).replace(/\.png$/, '.webp');
    const target = path.join(root, 'docs', relative);
    await fs.mkdir(path.dirname(target), { recursive: true });
    await sharp(file).webp({ quality: 88, effort: 6 }).toFile(target);
    original += (await fs.stat(file)).size;
    optimized += (await fs.stat(target)).size;
  }
  console.log(`Images: ${files.length}; ${(original/1024/1024).toFixed(2)} MiB → ${(optimized/1024/1024).toFixed(2)} MiB (${Math.round((1-optimized/original)*100)}% smaller)`);
})().catch(error => { console.error(error.message); process.exitCode = 1; });
