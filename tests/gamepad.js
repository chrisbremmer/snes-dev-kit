// Exercise the actual page in an isolated context with only simulated browser APIs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const page = fs.readFileSync(__dirname + '/../tools/play.html', 'utf8');
const source = page.match(/<script>([\s\S]*?)<\/script>/)[1];
const elements = {
  canvas: {getContext: () => ({createImageData: () => ({})})},
  button: {}, '#controller': {checked: false}, '#pad-state': {}
};
let focused = true, polls = 0, frame, sent;
const buttons = Array.from({length: 17}, () => ({pressed: false}));
const pad = {mapping: 'standard', connected: true, buttons};
const browser = {
  document: {querySelector: sel => elements[sel], hasFocus: () => focused},
  navigator: {getGamepads: () => {
    polls++;
    return [null, {mapping: '', connected: true, buttons: []}, pad];
  }},
  location: {hash: '#mock'},
  requestAnimationFrame: cb => {frame = cb;},
  AudioContext: class {resume() {}},
  fetch: async (_, req) => {
    sent = req.body[0];
    return {ok: true, arrayBuffer: async () => new ArrayBuffer(0)};
  }
};
vm.runInNewContext(source, browser);

async function test() {
  const toggle = elements['#controller'];
  const read = (...indices) => {
    buttons.forEach((button, i) => {button.pressed = indices.includes(i);});
    return browser.controllerMask();
  };
  assert.equal(read(9), 0);
  assert.equal(polls, 0);
  toggle.checked = true;
  toggle.onchange();
  for (const [index, bit] of [[8,4],[9,8],[12,16],[13,32],[14,64],[15,128]]) {
    assert.equal(read(index), bit);
    assert.equal(read(), 0);
  }
  assert.equal(read(0, 1, 16), 0);
  assert.equal(read(12, 15), 144);
  browser.onkeydown({code: 'Enter', preventDefault() {}});
  browser.onkeyup({code: 'Enter'});
  await frame(100);
  assert.equal(sent, 152);
  await frame(120);
  assert.equal(sent, 144);
  focused = false;
  assert.equal(read(9), 0);
  focused = true;
  pad.connected = false;
  assert.equal(read(15), 0);
  pad.connected = true;
  pad.mapping = '';
  assert.equal(read(15), 0);
  browser.navigator.getGamepads = () => {throw Error('denied');};
  await frame(140);
  assert.equal(sent, 0);
  toggle.checked = false;
  toggle.onchange();
  assert.equal(elements['#pad-state'].textContent, '');
  console.log('Simulated preview controller checks passed');
}
test().catch(error => {console.error(error); process.exitCode = 1;});
