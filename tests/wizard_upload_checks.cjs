const assert = require('node:assert/strict');
const { formatBackgroundUploadStatus, isCurrentUpload } = require('../web/app_wizard.js');
const fs = require('node:fs');
const vm = require('node:vm');

// Exercise the real registered drop handlers with a local file and with a URL.
{
  const source = fs.readFileSync(require.resolve('../web/app_wizard.js'), 'utf8');
  const section = source.slice(source.indexOf("  const dropzone = $('#upload-dropzone');"), source.indexOf("  $('#reset-points').addEventListener"));
  const handlers = {};
  const classes = new Set();
  const zone = {
    addEventListener: (name, handler) => { handlers[name] = handler; },
    classList: { add: name => classes.add(name), remove: name => classes.delete(name) },
    contains: () => false,
  };
  let selected = null, feedback = '';
  vm.runInNewContext(section, {
    $: selector => selector === '#upload-dropzone' ? zone : {},
    chooseFile: async file => { selected = file; },
    message: text => { feedback = text; },
  });
  const file = { name: 'practice.mp4' };
  const transfer = { files: [file] };
  handlers.dragover({ preventDefault() {}, dataTransfer: transfer });
  assert.equal(transfer.dropEffect, 'copy');
  assert.ok(classes.has('is-dragover'));
  handlers.drop({ preventDefault() {}, dataTransfer: transfer });
  assert.equal(selected, file);
  assert.ok(!classes.has('is-dragover'));
  handlers.drop({ preventDefault() {}, dataTransfer: { files: [] } });
  assert.ok(feedback.includes('קובץ וידאו'));
}

const controller = new AbortController();
const uploadState = { sessionId: 'session', uploadController: controller, generation: 1 };
assert.equal(isCurrentUpload(uploadState, 'session', controller), true);
uploadState.generation++;
assert.equal(isCurrentUpload(uploadState, 'session', controller), true, 'calibration and analysis do not cancel the upload');
assert.equal(isCurrentUpload(uploadState, 'other', controller), false);
controller.abort();
assert.equal(isCurrentUpload(uploadState, 'session', controller), false);

assert.equal(formatBackgroundUploadStatus(0, 0, false, null), '', 'Returns empty string when totalBytes is 0');
assert.equal(formatBackgroundUploadStatus(1024, null, false, null), '', 'Returns empty string when totalBytes is null');
assert.equal(formatBackgroundUploadStatus(40 * 1024 * 1024, 40 * 1024 * 1024, true, null), '', 'Returns empty string when uploadComplete is true');
assert.equal(formatBackgroundUploadStatus(0, 40 * 1024 * 1024, true, null), '', 'Returns empty string when uploadComplete is true regardless of bytes');

const half = formatBackgroundUploadStatus(20 * 1024 * 1024, 40 * 1024 * 1024, false, null);
assert.equal(half, 'מעלה וידאו ברקע: 50% (20.0 / 40.0 MB)');

const start = formatBackgroundUploadStatus(4 * 1024 * 1024, 40 * 1024 * 1024, false, null);
assert.equal(start, 'מעלה וידאו ברקע: 10% (4.0 / 40.0 MB)');

const clamped = formatBackgroundUploadStatus(50 * 1024 * 1024, 40 * 1024 * 1024, false, null);
assert.equal(clamped, 'מעלה וידאו ברקע: 100% (40.0 / 40.0 MB)');

const errMsg = formatBackgroundUploadStatus(8 * 1024 * 1024, 40 * 1024 * 1024, false, 'חיבור הרשת נותק');
assert.ok(errMsg.includes('חיבור הרשת נותק'), 'Error message includes uploadError');
assert.ok(errMsg.length > 'חיבור הרשת נותק'.length, 'Error message has Hebrew prefix');

console.log('Wizard upload status checks passed.');

// Run the real background loop while calibration and analysis invalidate the
// separate UI generation. Every chunk must still reach the server.
(async () => {
  const source = fs.readFileSync(require.resolve('../web/app_wizard.js'), 'utf8');
  const body = source.slice(source.indexOf('  async function continueChunkedUpload('), source.indexOf('  async function upload()'));
  const activeController = new AbortController();
  const state = { sessionId: 'test', uploadController: activeController, generation: 0, uploadingBackground: true };
  const offsets = [];
  const context = {
    state, isCurrentUpload, CHUNK_SIZE: 4, setTimeout, clearTimeout, DOMException,
    sendChunk: async (_session, file, offset) => {
      offsets.push(offset);
      state.generation++; // save calibration / start analysis
      return { uploaded_bytes: Math.min(offset + 4, file.size), upload_complete: offset + 4 >= file.size };
    },
    renderBackgroundUploadStatus() {}, persist() {}, updateActions() {},
    message() { throw new Error('Unexpected upload failure'); },
    fetch() { throw new Error('Unexpected upload deletion'); },
  };
  vm.createContext(context);
  await vm.runInContext(body + '\ncontinueChunkedUpload({size: 13}, 4, state.uploadController)', context);
  assert.deepEqual(offsets, [4, 8, 12]);
  assert.equal(state.uploadComplete, true);
  assert.equal(state.uploadedBytes, 13);
  console.log('Background upload continues during calibration and analysis.');
})().catch(error => { console.error(error); process.exitCode = 1; });
