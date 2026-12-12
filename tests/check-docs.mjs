// Run from the repository root. Parse local docs only, without fetching external URLs.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join, normalize } from 'node:path';
import { JSDOM } from 'jsdom';
import GithubSlugger from 'github-slugger';
import { lint } from 'markdownlint/promise';

const files = new Set(execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean));
const docs = [...files].filter(f => f.endsWith('.md'));
const anchors = new Map();
const links = [];
const dom = new JSDOM('<body></body>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
const { default: mermaid } = await import('mermaid');
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
let diagrams = 0;
for (const file of docs) {
  const source = readFileSync(file, 'utf8');
  const slugger = new GithubSlugger();
  const prose = source.replace(/^```(\w*)[^\n]*\n([\s\S]*?)^```\s*$/gm, '');
  const fences = source.match(/^```/gm) ?? [];
  if (fences.length % 2) throw Error(file + ': unclosed fenced block');
  const headings = [...prose.matchAll(/^#{1,6} +(.+)$/gm)];
  anchors.set(file, new Set(headings.map(([, heading]) =>
    slugger.slug(heading.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replaceAll('`', '')))));
  for (const [, url] of prose.matchAll(/\]\(([^)]+)\)/g)) {
    if (/^(https?:|mailto:)/i.test(url)) continue;
    const [path, anchor] = decodeURIComponent(url).split('#');
    links.push([file, path ? normalize(join(dirname(file), path)) : file, anchor]);
  }
  for (const [, graph] of source.matchAll(/^```mermaid\s*\n([\s\S]*?)^```/gm)) {
    await mermaid.parse(graph);
    diagrams++;
  }
}
for (const [file, target, anchor] of links) {
  if (!files.has(target) || (anchor && !anchors.get(target)?.has(anchor))) {
    throw Error(file + ': broken link to ' + target + (anchor ? '#' + anchor : ''));
  }
}
const errors = await lint({ files: docs, config: {
  default: false, MD001: true, MD009: true, MD011: true, MD018: true, MD019: true,
  MD023: true, MD031: true, MD040: true, MD042: true, MD045: true,
}});
if (errors.toString()) throw Error(errors.toString());
console.log('Checked', docs.length, 'Markdown files,', links.length, 'local links and', diagrams, 'diagrams');
