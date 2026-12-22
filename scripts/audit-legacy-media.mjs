import fs from 'node:fs/promises';

const root = new URL('../../', import.meta.url);
const input = await fs.readFile(new URL('WebProject_V1/отчёты/AOKB_URL_INVENTORY.csv', root), 'utf8');
const urls = [...new Set(input.match(/https:\/\/aokb28\.su\/[^;\r\n"]*/g) || [])].map(x => x.replace(/"$/, ''));
const found = new Map();
const failures = [];
const mediaRe = /\.(?:pdf|docx?|xlsx?|pptx?|rtf|odt|ods|jpg|jpeg|png|gif|webp|svg|bmp|tiff?|avif|ico|mp4|webm|mov|avi|mp3|wav|ogg)(?:$|[?#])/i;
let index = 0;
async function worker() {
  while (index < urls.length) {
    const page = urls[index++];
    try {
      const response = await fetch(page, {signal: AbortSignal.timeout(15000)});
      if (!response.ok) { failures.push([page, response.status]); continue; }
      const html = await response.text();
      const candidates = [...html.matchAll(/(?:src|href|data-src|data-original|poster)\s*=\s*["']([^"']+)["']/gi)].map(m => m[1]);
      for (const raw of candidates) {
        try {
          const asset = new URL(raw.replaceAll('&amp;', '&'), page);
          if (asset.hostname !== 'aokb28.su' || !mediaRe.test(asset.pathname)) continue;
          const key = asset.href;
          if (!found.has(key)) found.set(key, new Set());
          found.get(key).add(page);
        } catch {}
      }
    } catch (error) { failures.push([page, String(error)]); }
  }
}
await Promise.all(Array.from({length: 12}, worker));
const rows = [...found].sort(([a],[b]) => a.localeCompare(b)).map(([url,pages]) => ({url, pages:[...pages]}));
await fs.writeFile(new URL('WebProject_V1/отчёты/AOKB_MEDIA_AUDIT.json', root), JSON.stringify({scanned:urls.length, failures, assets:rows}, null, 2));
console.log(JSON.stringify({scanned:urls.length, failures:failures.length, assets:rows.length}));
