// Caption artwork adapted from Vibha Ramprakash's MIT caption engine; see vendor/captions/LICENSE.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {root, request, browserFor, assertNewOutput} from './browser-common.mjs';

const c = request();
assertNewOutput(c.output, c.input);
let browser, encoder;
const partial = c.output + '.partial.mp4';
try {
  browser = await browserFor(c);
  const page = await browser.newPage();
  await page.setViewport({width: c.width, height: c.height, deviceScaleFactor: 1});
  await page.setRequestInterception(true);
  page.on('request', r => /^(file:|data:|blob:)/.test(r.url()) ? r.continue() : r.abort());
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await page.goto(pathToFileURL(path.join(root, 'vendor/captions/render.html')).href, {waitUntil: 'load'});
  const info = await page.evaluate(cfg => window.setup(cfg), c);
  if (!info.lines) throw Error('No caption lines to render');
  const session = await page.target().createCDPSession();
  await session.send('Emulation.setDefaultBackgroundColorOverride', {color: {r: 0, g: 0, b: 0, a: 0}});
  encoder = spawn(c.ffmpeg, ['-hide_banner', '-nostdin', '-y', '-v', 'error', '-i', c.input,
    '-f', 'image2pipe', '-framerate', String(c.fps), '-c:v', 'png', '-i', '-', '-filter_complex',
    '[0:v][1:v]overlay=0:0:shortest=1:format=auto,scale=out_range=tv,format=yuv420p[v]', '-map', '[v]', '-map', '0:a?',
    '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-c:a', 'aac', '-b:a', '192k',
    '-pix_fmt','yuv420p','-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
    '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:fullrange=off',
    '-t', String(c.duration), '-movflags', '+faststart', partial], {windowsHide: true, stdio: ['pipe', 'ignore', 'pipe']});
  let errors = '';
  encoder.stderr.on('data', b => errors = (errors + b).slice(-6000));
  encoder.stdin.on('error', () => {});
  const finished = new Promise((resolve, reject) => {
    encoder.on('error', reject);
    encoder.on('close', code => code === 0 ? resolve() : reject(Error(errors || `Caption encoder exited ${code}`)));
  });
  finished.catch(() => {});
  for (let frame = 0; frame < Math.ceil(c.duration * c.fps); frame++) {
    if (encoder.exitCode !== null) throw Error(errors || 'Caption encoder stopped');
    await page.evaluate(t => {
      window.frame(t);
      // Measure rendered lines; animations may scatter glyphs, but their base text must fit mobile-safe bounds.
      document.querySelectorAll('.cs-t').forEach(e => {
        const limit = innerWidth * .84;
        if (e.scrollWidth > limit) e.style.fontSize = `${parseFloat(getComputedStyle(e).fontSize) * limit / e.scrollWidth}px`;
      });
    }, frame / c.fps);
    const shot = await session.send('Page.captureScreenshot', {format: 'png', fromSurface: true});
    if (!encoder.stdin.write(Buffer.from(shot.data, 'base64'))) await Promise.race([once(encoder.stdin, 'drain'), finished.then(() => {throw Error('Encoder ended early');})]);
  }
  encoder.stdin.end();
  await finished;
  if (pageErrors.length) throw Error(pageErrors.join('\n'));
  fs.renameSync(partial, c.output);
  console.log(JSON.stringify({output: c.output, style: c.style, lines: info.lines, local: true}));
} finally {
  if (encoder && encoder.exitCode === null) encoder.kill();
  if (browser) await browser.close();
  if (fs.existsSync(partial)) fs.unlinkSync(partial);
}
