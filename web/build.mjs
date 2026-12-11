// 20261210_kpopmodder: 로컬 WebView2 문서로 번들링하여 사용 시 CDN이나 Node 서버가 필요 없게 한다.
import { build } from 'esbuild';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const target = path.resolve(root, '../autoscore/desktop/assets');
const compiled = await build({
  absWorkingDir: root, entryPoints: ['src/main.tsx'], outfile: 'app.js',
  platform: 'browser', target: 'edge110', bundle: true, write: false,
  minify: true, legalComments: 'inline', format: 'iife', metafile: true,
  define: {'process.env.NODE_ENV': '"production"'},
  loader: {'.svg': 'dataurl', '.woff2': 'dataurl', '.woff': 'dataurl'},
});
const script = compiled.outputFiles.find(file => file.path.endsWith('.js')).text;
const style = compiled.outputFiles.find(file => file.path.endsWith('.css'))?.text ?? '';
let page = await readFile(path.join(root, 'index.html'), 'utf8');
const entry = /<script\b[^>]*\bsrc=["'][^"']*src\/main\.tsx["'][^>]*>\s*<\/script>/i;
if (!entry.test(page)) throw new Error('Missing TypeScript entry in index.html');
page = page.replace(entry, () => '')
  .replace('</head>', () => `<style>${style.replace(/<\/style/gi, '<\\/style')}</style></head>`)
  .replace('</body>', () => `<script>${script.replace(/<\/script/gi, '<\\/script')}</script></body>`);
if (Buffer.byteLength(page) >= 2 * 1024 * 1024) throw new Error('WebView2 inline document exceeds 2 MB');
await mkdir(target, {recursive: true});
await writeFile(path.join(target, 'index.html'), page);

// 실제로 번들에 코드가 들어간 패키지의 저작권·라이선스를 함께 배포한다.
const owners = new Set();
for (const [input, info] of Object.entries(compiled.metafile.outputs['app.js'].inputs)) {
  if (!info.bytesInOutput) continue;
  const match = input.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//);
  if (match) owners.add(match[1]);
}
const notices = [];
for (const owner of [...owners].sort()) {
  const dir = path.join(root, owner);
  const pkg = JSON.parse(await readFile(path.join(dir, 'package.json'), 'utf8'));
  const files = (await readdir(dir)).filter(n => /^(license|licence|copying|notice)(\..*)?$/i.test(n));
  notices.push(`\n${pkg.name} ${pkg.version} — ${pkg.license ?? 'see license'}\n`);
  // 아이콘 npm 배포물은 라이선스 파일을 생략하므로 공식 저장소의 원문을 동봉한다.
  if (!files.length && pkg.name === '@fluentui/react-icons') {
    notices.push(await readFile(path.join(root, 'licenses/fluentui-system-icons-MIT.txt'), 'utf8'));
  } else if (!files.length) {
    throw new Error(`Missing distributed license: ${owner}`);
  }
  for (const file of files) notices.push(await readFile(path.join(dir, file), 'utf8'));
}
await writeFile(path.join(target, 'THIRD_PARTY_NOTICES.txt'), notices.join('\n'));
console.log(`Bundled ${Buffer.byteLength(page)} bytes, ${owners.size} runtime license records.`);
