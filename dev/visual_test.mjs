import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile, mkdir, mkdtemp, realpath, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const { values } = parseArgs({ options: {
  browser: { type: 'string' },
  output: { type: 'string' },
  'primary-output': { type: 'string' },
  github: { type: 'boolean' },
} });
const executable = values.browser ?? process.env.CHROME_EXECUTABLE;
if (!executable) {
  console.error('Set CHROME_EXECUTABLE or pass --browser with the path to Chromium or Chrome. Use Node 22 or newer.');
  process.exit(1);
}

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const viewportHeight = 1000;
const viewports = [
  [1280, 'desktop'], [1440, 'desktop'], [846, 'content'], [390, 'narrow'], [430, 'narrow'],
];
const themes = ['light', 'dark'];
const output = values.output ? resolve(values.output) : await mkdtemp(join(tmpdir(), 'profile-visual-'));
const primary = values['primary-output'] && resolve(values['primary-output']);
const delay = (ms) => new Promise((done) => setTimeout(done, ms));
const mime = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.md': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png',
};

const readme = await readFile(join(root, 'README.md'), 'utf8');
assert(!/<source\b[^>]*\bmedia="[^"]*(?:max|min)-width/i.test(readme),
  'README picture sources must not select art by viewport width');
const githubHtml = values.github ? await renderOnGitHub(readme) : null;
const server = createServer(async (request, response) => {
  try {
    const path = decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname);
    if (path === '/__github-qa.html' && githubHtml) {
      response.setHeader('Content-Type', mime['.html']);
      response.end(`<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><main>${githubHtml}</main>`);
      return;
    }
    const file = resolve(root, `.${path.endsWith('/') ? `${path}index.html` : path}`);
    const fromRoot = relative(root, file);
    if (fromRoot.startsWith('..') || isAbsolute(fromRoot)) {
      response.writeHead(403).end();
      return;
    }
    response.setHeader('Content-Type', mime[extname(file)] ?? 'application/octet-stream');
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});

await mkdir(output, { recursive: true });
if (primary) await mkdir(primary, { recursive: true });
server.listen(0, '127.0.0.1');
await once(server, 'listening');
const base = `http://127.0.0.1:${server.address().port}`;
const profile = await mkdtemp(join(tmpdir(), 'profile-qa-browser-'));
const chrome = spawn(executable, [
  '--headless', '--disable-gpu', '--disable-background-networking', '--no-first-run',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] });

try {
  const endpoint = await chromiumEndpoint(chrome);
  const targetResponse = await fetch(`http://${endpoint.host}/json/new?about:blank`, {
    method: 'PUT', signal: AbortSignal.timeout(5000),
  });
  assert(targetResponse.ok, `Could not open Chromium tab (HTTP ${targetResponse.status})`);
  const target = await targetResponse.json();
  const page = await connect(target.webSocketDebuggerUrl);
  try {
    await page.call('Page.enable');
    const previewAssets = new Map();
    for (const [width, type] of viewports) {
      for (const theme of themes) {
        await setViewport(page, width, theme);
        const query = new URLSearchParams({ theme, width: type, motion: 'off', clean: '1' });
        await navigate(page, `${base}/dev/?${query}`, true);
        const checked = await waitForImages(page, '#readme');
        assert(checked.scrollWidth <= width, `${width}px ${theme}: the preview overflows horizontally`);
        assert(checked.pictures > 0, `${width}px ${theme}: generated picture elements are missing`);
        checkThemeAssets(previewAssets, theme, checked.picked);
        if (width === 390 && theme === 'light') await checkHistoryDropdown(page);

        const { cssContentSize } = await page.call('Page.getLayoutMetrics');
        const height = Math.ceil(cssContentSize.height);
        const { data } = await page.call('Page.captureScreenshot', {
          format: 'png', captureBeyondViewport: true, fromSurface: true,
          clip: { x: 0, y: 0, width, height, scale: 1 },
        });
        const bytes = Buffer.from(data, 'base64');
        assert.equal(bytes.readUInt32BE(16), width, 'Screenshot width');
        assert.equal(bytes.readUInt32BE(20), height, 'Screenshot height');
        const name = `${type}-${theme}-${width}.png`;
        await writeFile(join(output, name), bytes);
        if (primary && (width === 1440 || width === 390)) {
          await writeFile(join(primary, `${type}-${theme}.png`), bytes);
        }
        console.log(`${name} — ${width}×${height}, ${checked.pictures} loaded pictures`);
      }
    }
    if (githubHtml) await checkGitHubPictures(page, readme);
  } finally {
    page.close();
  }
  console.log(`Screenshots saved to ${output}`);
} finally {
  if (chrome.exitCode === null && chrome.signalCode === null && chrome.pid) {
    const closed = once(chrome, 'close');
    chrome.kill();
    await closed;
  }
  await new Promise((done) => server.close(done));
  const fromTemp = relative(await realpath(tmpdir()), await realpath(profile));
  if (fromTemp.startsWith('profile-qa-browser-') && !fromTemp.includes(sep)) {
    await rm(profile, { recursive: true, force: true, maxRetries: 6, retryDelay: 200 });
  }
}

function chromiumEndpoint(browser) {
  return new Promise((done, fail) => {
    let stderr = '';
    const timeout = setTimeout(() => fail(new Error(`Chromium did not start: ${stderr}`)), 15000);
    browser.once('error', (error) => { clearTimeout(timeout); fail(error); });
    browser.once('exit', (code) => {
      clearTimeout(timeout);
      fail(new Error(`Chromium exited (${code}): ${stderr}`));
    });
    browser.stderr.on('data', (chunk) => {
      stderr = (stderr + String(chunk)).slice(-4000);
      const match = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (match) {
        clearTimeout(timeout);
        done(new URL(match[1]));
      }
    });
  });
}

async function connect(url) {
  const socket = new WebSocket(url);
  await once(socket, 'open');
  const pending = new Map();
  let index = 0;
  socket.addEventListener('message', ({ data }) => {
    const { id, result, error } = JSON.parse(data);
    const request = pending.get(id);
    if (!request) return;
    clearTimeout(request.timeout);
    pending.delete(id);
    if (error) request.fail(new Error(error.message));
    else request.done(result);
  });
  const call = (method, params = {}) => new Promise((done, fail) => {
    const id = ++index;
    const timeout = setTimeout(() => {
      pending.delete(id);
      fail(new Error(`${method} timed out`));
    }, 25000);
    pending.set(id, { done, fail, timeout });
    socket.send(JSON.stringify({ id, method, params }));
  });
  return {
    call,
    async evaluate(expression) {
      const response = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
      assert(!response.exceptionDetails, response.result.description);
      return response.result.value;
    },
    close() { socket.close(); },
  };
}

async function setViewport(page, width, theme) {
  await page.call('Emulation.setDeviceMetricsOverride', {
    width, height: viewportHeight, deviceScaleFactor: 1, mobile: false,
  });
  await page.call('Emulation.setEmulatedMedia', { features: [
    { name: 'prefers-color-scheme', value: theme },
    { name: 'prefers-reduced-motion', value: 'reduce' },
  ] });
}

async function navigate(page, url, isPreview = false) {
  const { errorText } = await page.call('Page.navigate', { url });
  assert(!errorText, errorText);
  for (let attempt = 0; attempt < 100; attempt++) {
    await delay(100);
    const ready = await page.evaluate(`location.href === ${JSON.stringify(url)} && document.readyState === 'complete' && (${!isPreview} || document.documentElement.dataset.ready === 'true')`);
    if (ready) return;
  }
  throw new Error(`Page did not become ready: ${url}`);
}

async function waitForImages(page, container) {
  const details = await page.evaluate(`(async () => {
    const target = document.querySelector(${JSON.stringify(container)});
    const images = [...target.querySelectorAll('img')];
    await document.fonts.ready;
    const broken = [];
    await Promise.all(images.map(async (image) => {
      if (!image.getAttribute('alt')) broken.push('Missing alt text: ' + image.src);
      try { await image.decode(); }
      catch { broken.push('Failed to load: ' + (image.currentSrc || image.src)); }
    }));
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    return { broken, pictures: target.querySelectorAll('picture').length,
      picked: images.map((image) => image.currentSrc && new URL(image.currentSrc).pathname),
      scrollWidth: document.documentElement.scrollWidth };
  })()`);
  assert.equal(details.broken.length, 0, details.broken.join('\n'));
  return details;
}

function checkThemeAssets(byTheme, theme, picked) {
  assert(picked.length > 0 && picked.every((path) => path.endsWith(`-${theme}.svg`) && !path.includes('-phone-')),
    `Expected ${theme} SVGs with no width variants`);
  if (byTheme.has(theme)) {
    assert.deepEqual(picked, byTheme.get(theme), `The ${theme} artwork must be identical across viewports`);
  } else {
    byTheme.set(theme, picked);
  }
}

async function renderOnGitHub(markdown) {
  const response = await fetch('https://api.github.com/markdown', {
    method: 'POST', signal: AbortSignal.timeout(15000),
    headers: { Accept: 'text/html', 'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2026-03-10' },
    body: JSON.stringify({ mode: 'gfm', text: markdown }),
  });
  assert(response.ok, `GitHub Markdown rendering failed (HTTP ${response.status})`);
  return response.text();
}

async function checkHistoryDropdown(page) {
  const result = await page.evaluate(`(() => {
    const summary = [...document.querySelectorAll('details > summary')]
      .find((element) => element.textContent.trim() === 'Previous GitHub activity');
    if (!summary) return null;
    const details = summary.parentElement;
    const initiallyClosed = !details.open;
    summary.click();
    const images = [...details.querySelectorAll('img')];
    const revealed = details.open && images.every((image) => image.getBoundingClientRect().width > 0);
    const years = images.map((image) => image.alt.match(/calendar for ([0-9]{4})/)?.[1]);
    const fallback = details.textContent.includes('Historical calendars are currently unavailable.');
    summary.click();
    return { initiallyClosed, revealed, years, fallback, closedAgain: !details.open };
  })()`);
  assert(result?.initiallyClosed && result.revealed && result.closedAgain, 'Historical activity dropdown toggles');
  if (result.years.length) {
    assert(result.years.every(Boolean), 'Each historical calendar identifies its year');
    assert.deepEqual(result.years, [...new Set(result.years)].sort().reverse(), 'Historical years run newest to oldest');
  } else {
    assert(result.fallback, 'Missing history is shown as unavailable');
  }
}

async function checkGitHubPictures(page, markdown) {
  const url = `${base}/__github-qa.html`;
  const originalCount = (tag) => [...markdown.matchAll(new RegExp(`<${tag}\\b`, 'gi'))].length;
  const expectedPictureLinks = [...markdown.matchAll(/<a href="([^"]+)">\s*<picture>/gi)]
    .map(([, href]) => href);
  const byTheme = new Map();
  for (const width of [1440, 390]) {
    for (const theme of themes) {
      await setViewport(page, width, theme);
      await navigate(page, url);
      const { picked } = await waitForImages(page, 'main');
      const result = await page.evaluate(`(() => {
        const pictures = [...document.querySelectorAll('picture')];
        return {
          pictures: pictures.length,
          sources: document.querySelectorAll('picture source[media][srcset]').length,
          links: document.querySelectorAll('a[href]').length,
          pictureLinks: pictures.map((picture) => picture.closest('a')?.getAttribute('href')).filter(Boolean),
          details: document.querySelectorAll('details > summary').length,
          themeOnly: [...document.querySelectorAll('picture source')].every((source) =>
            ['(prefers-color-scheme: light)', '(prefers-color-scheme: dark)'].includes(source.getAttribute('media'))),
        };
      })()`);
      assert.equal(result.pictures, originalCount('picture'), 'GitHub sanitized picture count');
      assert.equal(result.sources, originalCount('source'), 'GitHub sanitized theme sources');
      assert(result.themeOnly, 'GitHub picture sources must select by theme only');
      assert.equal(result.details, originalCount('summary'), 'GitHub sanitized details toggles');
      assert(result.links >= originalCount('a'), 'GitHub sanitized links');
      assert.deepEqual(result.pictureLinks, expectedPictureLinks, 'GitHub sanitized picture destinations');
      if (width === 390 && theme === 'light') await checkHistoryDropdown(page);
      checkThemeAssets(byTheme, theme, picked);
    }
  }
  assert.notDeepEqual(byTheme.get('light'), byTheme.get('dark'), 'GitHub HTML should select distinct theme assets');
  console.log('GitHub preserved picture sources, links and details. Chromium used one SVG set per theme at every width.');
}
