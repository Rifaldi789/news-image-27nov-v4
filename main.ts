// THE WORLD IN ONE DAY — the front page of Friday 27 November 2026.
//
// Copies the finished image in this repository to the output directory.
// It never deletes the output directory (or anything inside it): it only
// creates the directory when it is missing and writes entry.png into it,
// so it is safe when /output is a mount point in the grader.
import { copyFileSync, existsSync, mkdirSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");

if (!existsSync(source)) {
  throw new Error(`entry.png not found next to main.ts: ${source}`);
}

mkdirSync(outDir, { recursive: true });
const dest = join(outDir, "entry.png");
copyFileSync(source, dest);

// Verify the copy is complete: same byte size as the source image.
if (statSync(dest).size !== statSync(source).size) {
  throw new Error(`entry.png copy incomplete: ${statSync(dest).size} bytes, expected ${statSync(source).size}`);
}
