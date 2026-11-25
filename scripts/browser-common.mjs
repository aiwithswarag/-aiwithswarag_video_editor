import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import puppeteer from 'puppeteer-core';

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const request = () => JSON.parse(fs.readFileSync(process.argv[2], 'utf8').replace(/^\uFEFF/, ''));
export async function browserFor(config) {
  return puppeteer.launch({executablePath: config.chrome, headless: true,
    args: ['--force-color-profile=srgb', '--hide-scrollbars', '--disable-background-networking']});
}
export function assertNewOutput(output, source) {
  if (source && path.resolve(output).toLowerCase() === path.resolve(source).toLowerCase()) throw Error('Output would overwrite source');
  if (fs.existsSync(output)) throw Error('Output already exists: ' + output);
  fs.mkdirSync(path.dirname(output), {recursive: true});
}
