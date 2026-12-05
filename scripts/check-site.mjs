#!/usr/bin/env node
/**
 * Post-build checks for the Prima reference site.
 *
 * Guards the failure modes that matter for an auto-generated docs site:
 *   - manifest <-> source pages <-> built routes all agree (no orphan or stale page);
 *   - every page has a title and description, and exactly one <h1>;
 *   - every internal link and asset in `dist/` resolves to a built file;
 *   - the landing page advertises the current version and every module/class;
 *   - the theme's text/background token pairs meet WCAG AA contrast;
 *   - the `prima` grammar is wired into the highlighter and source links exist.
 *
 * Run after `astro build`: `bun run check:site`.
 */

import { readFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';

const ROOT = new URL('..', import.meta.url).pathname;
const DIST = join(ROOT, 'dist');
const BASE = '/prima-docs/';

const errors = [];
const fail = (message) => errors.push(message);

/* ---------------------------------------------------------------------------
 * Manifest
 * ------------------------------------------------------------------------ */
const manifestPath = join(ROOT, 'src/data/stdlib.json');
if (!existsSync(manifestPath)) {
	console.error('✗ src/data/stdlib.json is missing — run scripts/generate.sh');
	process.exit(1);
}
const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'));

if (!/^v\d+(\.\d+)+$/.test(manifest.version)) {
	fail(`manifest version is not vX.Y.Z: ${JSON.stringify(manifest.version)}`);
}
for (const kind of ['modules', 'classes']) {
	if (!Array.isArray(manifest[kind]) || manifest[kind].length === 0) {
		fail(`manifest.${kind} is empty`);
	}
	for (const entry of manifest[kind] ?? []) {
		for (const field of ['slug', 'title', 'description', 'source']) {
			if (typeof entry[field] !== 'string' || entry[field].length === 0) {
				fail(`manifest.${kind} entry missing ${field}: ${JSON.stringify(entry)}`);
			}
		}
		if (!entry.source?.endsWith('.pra')) {
			fail(`manifest source is not a .pra file: ${entry.source}`);
		}
	}
}
const moduleSlugs = new Set((manifest.modules ?? []).map((entry) => entry.slug));
const classSlugs = new Set((manifest.classes ?? []).map((entry) => entry.slug));
if (moduleSlugs.size !== (manifest.modules ?? []).length) fail('duplicate module slug in manifest');
if (classSlugs.size !== (manifest.classes ?? []).length) fail('duplicate class slug in manifest');

/* ---------------------------------------------------------------------------
 * Source pages match the manifest
 * ------------------------------------------------------------------------ */
const expectPages = [
	['src/content/docs/stdlib', moduleSlugs, 'module'],
	['src/content/docs/classes', classSlugs, 'class'],
];
for (const [dir, slugs, kind] of expectPages) {
	const absDir = join(ROOT, dir);
	if (!existsSync(absDir)) {
		fail(`${dir} is missing`);
		continue;
	}
	const files = readdirSync(absDir).filter((name) => name.endsWith('.md'));
	for (const slug of slugs) {
		if (!files.includes(`${slug}.md`)) fail(`${dir}/${slug}.md is missing (${kind})`);
	}
	for (const file of files) {
		if (!slugs.has(file.replace(/\.md$/, ''))) fail(`${dir}/${file} is not in the manifest`);
	}
}

/* ---------------------------------------------------------------------------
 * Built routes
 * ------------------------------------------------------------------------ */
const requireDist = (path) => {
	if (!existsSync(join(DIST, path))) fail(`dist/${path} is missing`);
};
const urlToFile = (urlPath) => {
	const clean = urlPath.replace(/^\?.*$/, '').replace(/#.*$/, '');
	const candidates = [
		join(DIST, clean),
		join(DIST, clean, 'index.html'),
		join(DIST, clean.replace(/\/$/, ''), 'index.html'),
		join(DIST, `${clean.replace(/\/$/, '')}.html`),
	];
	return candidates.some((candidate) => existsSync(candidate) && statSync(candidate).isFile());
};

requireDist('index.html');
requireDist('404.html');
requireDist('og.png');
requireDist('robots.txt');
requireDist('sitemap-index.xml');
requireDist('favicon.svg');
requireDist(join('stdlib', 'index.html'));
requireDist(join('classes', 'index.html'));
for (const slug of moduleSlugs) requireDist(join('stdlib', slug, 'index.html'));
for (const slug of classSlugs) requireDist(join('classes', slug, 'index.html'));

/* ---------------------------------------------------------------------------
 * Landing page: current version + every entry
 * ------------------------------------------------------------------------ */
if (existsSync(join(DIST, 'index.html'))) {
	const landing = readFileSync(join(DIST, 'index.html'), 'utf8');
	if (!landing.includes(manifest.version)) fail(`landing does not mention ${manifest.version}`);
	for (const slug of moduleSlugs) {
		if (!landing.includes(`${BASE}stdlib/${slug}/`)) fail(`landing does not link module ${slug}`);
	}
	for (const slug of classSlugs) {
		if (!landing.includes(`${BASE}classes/${slug}/`)) fail(`landing does not link class ${slug}`);
	}
	if (!landing.includes('data-language="prima"')) {
		fail('landing has no highlighted `prima` code block — grammar not registered?');
	}
}

/* ---------------------------------------------------------------------------
 * Every page: title, description, single h1, generated pages have a source link
 * ------------------------------------------------------------------------ */
const htmlFiles = [];
const walk = (dir) => {
	for (const entry of readdirSync(dir, { withFileTypes: true })) {
		if (entry.name === 'pagefind') continue;
		const abs = join(dir, entry.name);
		if (entry.isDirectory()) walk(abs);
		else if (entry.name.endsWith('.html')) htmlFiles.push(abs);
	}
};
if (existsSync(DIST)) walk(DIST);

for (const file of htmlFiles) {
	const rel = relative(join(ROOT, 'dist'), file);
	const html = readFileSync(file, 'utf8');
	if (!/<title>[^<]+<\/title>/.test(html)) fail(`${rel}: missing <title>`);
	if (!/<meta name="description" content="[^"]+"/.test(html)) fail(`${rel}: missing meta description`);
	const h1Count = (html.match(/<h1[\s>]/g) ?? []).length;
	if (rel !== '404.html' && h1Count !== 1) fail(`${rel}: expected exactly one <h1>, found ${h1Count}`);

	const slug = rel.match(/^stdlib\/(\w+)\/index\.html$/)?.[1] ?? rel.match(/^classes\/(\w+)\/index\.html$/)?.[1];
	if (slug) {
		if (!manifest.modules.concat(manifest.classes).some((entry) => entry.slug === slug)) {
			fail(`${rel}: built page has no manifest entry`);
		}
		if (!html.includes('View source')) fail(`${rel}: missing "View source" link`);
	}
}

/* ---------------------------------------------------------------------------
 * Internal links and assets resolve
 * ------------------------------------------------------------------------ */
const attrRe = /(?:href|src)="([^"]+)"/g;
for (const file of htmlFiles) {
	const rel = relative(join(ROOT, 'dist'), file);
	const pageUrl = `${BASE}${rel.replace(/\.html$/, '').replace(/index$/, '')}`;
	const html = readFileSync(file, 'utf8');
	for (const match of html.matchAll(attrRe)) {
		const raw = match[1].replace(/&amp;/g, '&');
		if (!raw || raw.startsWith('#') || raw.startsWith('mailto:') || raw.startsWith('javascript:')) continue;
		if (raw.startsWith('data:')) continue;

		let target;
		try {
			target = new URL(raw, `https://tickpoints.github.io${pageUrl}`);
		} catch {
			fail(`${rel}: unparseable link ${raw}`);
			continue;
		}
		const isInternalOrigin = target.origin === 'https://tickpoints.github.io';
		const hasBase = target.pathname.startsWith(BASE) || target.pathname === BASE.replace(/\/$/, '');
		if (!isInternalOrigin && !raw.startsWith('/') && !raw.startsWith('.')) continue; // external
		if (!hasBase) {
			fail(`${rel}: internal link escapes the site base: ${raw}`);
			continue;
		}
		const localPath = target.pathname.slice(BASE.length) || '';
		if (!urlToFile(localPath)) fail(`${rel}: broken link ${raw}`);
	}
}

/* ---------------------------------------------------------------------------
 * Token contrast (WCAG 2.2 AA)
 * ------------------------------------------------------------------------ */
const css = readFileSync(join(ROOT, 'src/styles/custom.css'), 'utf8');
const tokens = (selector) => {
	const start = css.indexOf(selector);
	if (start === -1) return null;
	const open = css.indexOf('{', start);
	const close = css.indexOf('}', open);
	const decls = {};
	for (const [, name, value] of css.slice(open, close).matchAll(/(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{6})/g)) {
		decls[name] = value;
	}
	return decls;
};

const luminance = (hex) => {
	const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
	const linear = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
	return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
};
const contrast = (a, b) => {
	const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
	return (hi + 0.05) / (lo + 0.05);
};

const dark = tokens(':root {');
const light = tokens(':root[data-theme=\'light\']');
const pairs = [
	['dark text', dark, '--sl-color-gray-2', '--sl-color-black', 4.5],
	['dark muted', dark, '--sl-color-gray-3', '--sl-color-black', 4.5],
	['dark links', dark, '--sl-color-accent-high', '--sl-color-gray-6', 4.5],
	['dark module chip', dark, '--chip-module-fg', '--chip-module-bg', 4.5],
	['dark class chip', dark, '--chip-class-fg', '--chip-class-bg', 4.5],
	['light text', light, '--sl-color-gray-2', '--sl-color-black', 4.5],
	['light muted', light, '--sl-color-gray-3', '--sl-color-black', 4.5],
	['light links', light, '--sl-color-accent', '--sl-color-black', 4.5],
	['light module chip', light, '--chip-module-fg', '--chip-module-bg', 4.5],
	['light class chip', light, '--chip-class-fg', '--chip-class-bg', 4.5],
];
for (const [label, palette, fg, bg, minimum] of pairs) {
	if (!palette?.[fg] || !palette?.[bg]) {
		fail(`contrast: can't find ${fg} / ${bg} for ${label}`);
		continue;
	}
	const ratio = contrast(palette[fg], palette[bg]);
	if (ratio < minimum) {
		fail(`contrast: ${label} is ${ratio.toFixed(2)}:1, needs ${minimum}:1 (${palette[fg]} on ${palette[bg]})`);
	}
}

/* ---------------------------------------------------------------------------
 * Theme tokens must be unlayered
 * ---------------------------------------------------------------------------
 * Starlight bundles its own token defaults after customCss, inside
 * `@layer starlight.base`. A custom override wrapped in any layer therefore
 * loses to the default (e.g. Starlight's blue accent instead of the brand
 * violet). Unlayered declarations always win over layered ones.
 * ------------------------------------------------------------------------ */
const customCss = readFileSync(join(ROOT, 'src/styles/custom.css'), 'utf8');

const isLayered = (css, index) => {
	const stack = [];
	let boundary = 0;
	for (let i = 0; i < index; i += 1) {
		const ch = css[i];
		if (ch === '{') {
			stack.push(/@layer\s+[^{}]*$/.test(css.slice(boundary, i)));
			boundary = i + 1;
		} else if (ch === '}') {
			stack.pop();
			boundary = i + 1;
		} else if (ch === ';') {
			boundary = i + 1;
		}
	}
	return stack.some(Boolean);
};

const tokenIndex = customCss.indexOf('--prima-violet:');
if (tokenIndex === -1) {
	fail('theme: --prima-violet missing from custom.css');
} else if (isLayered(customCss, tokenIndex)) {
	fail('theme: palette tokens are inside an @layer, so Starlight defaults would win');
}

for (const file of readdirSync(join(DIST, '_astro')).filter((name) => name.endsWith('.css'))) {
	const built = readFileSync(join(DIST, '_astro', file), 'utf8');
	for (const marker of ['--prima-violet:#', '--sl-color-accent:#8b7bff']) {
		const index = built.indexOf(marker);
		if (index !== -1 && isLayered(built, index)) {
			fail(`theme: ${file} ships ${marker} inside an @layer (defaults would win)`);
		}
	}
}

/* ---------------------------------------------------------------------------
 * Report
 * ------------------------------------------------------------------------ */
if (errors.length > 0) {
	console.error(`✗ ${errors.length} check(s) failed:`);
	for (const error of errors) console.error(`  - ${error}`);
	process.exit(1);
}

console.log(
	`✓ site OK — ${manifest.version}, ${moduleSlugs.size} modules, ${classSlugs.size} classes, ` +
		`${htmlFiles.length} pages, links + contrast verified`,
);
