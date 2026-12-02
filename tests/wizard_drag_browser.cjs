'use strict';
// Exercise Chromium's file drag protocol, including the browser's file payload.
// Run with a local server at 127.0.0.1:8010 and a video path as argv[2].
const assert = require('node:assert/strict');
const path = require('node:path');
const puppeteer = require('puppeteer');

(async () => {
  const video = path.resolve(process.argv[2]);
  const browser = await puppeteer.launch({
    executablePath: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    headless: true,
    args: ['--disable-gpu', '--disable-gpu-compositing', '--no-first-run'],
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:8010/', { waitUntil: 'networkidle0' });
    const zone = await page.$('#upload-dropzone');
    const box = await zone.boundingBox();
    assert.ok(box, 'upload zone is visible');
    const client = await page.createCDPSession();
    const data = { items: [], files: [video], dragOperationsMask: 1 };
    const x = box.x + 15, y = box.y + 15;
    for (const type of ['dragEnter', 'dragOver', 'drop']) {
      await client.send('Input.dispatchDragEvent', { type, x, y, data });
    }
    await page.waitForFunction(name => document.querySelector('#file-details').textContent.includes(name), {}, path.basename(video));
    assert.equal(await page.$eval('#video-file', input => input.files[0]?.name), path.basename(video));
    assert.deepEqual(errors, []);
    console.log('Browser drag accepted the video file.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
