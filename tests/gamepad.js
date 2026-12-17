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
    sent = Array.from(req.body);
    assert.equal(req.headers['X-Session'], 'mock');
    assert.equal(req.headers['X-Pad'], sent.length === 2 ? 'snes12' : undefined);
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
  for (const [index, bit] of [[0,1],[1,256],[2,2],[3,512],[4,1024],[5,2048],[8,4],[9,8],[12,16],[13,32],[14,64],[15,128]]) {
    assert.equal(read(index), bit);
    assert.equal(read(), 0);
  }
  assert.equal(read(6, 7, 10, 11, 16), 0);
  let time = 0;
  const send = async (...expected) => {
    await frame(time += 20);
    assert.deepEqual(sent, expected);
  };
  assert.equal(read(0,1,2,3,4,5,8,9,12,13,14,15), 4095);
  await send(255, 15);
  assert.equal(read(12, 15), 144);
  browser.onkeydown({code: 'Enter', preventDefault() {}});
  browser.onkeyup({code: 'Enter'});
  await send(152);
  await send(144);
  read();
  const down = code => browser.onkeydown({code, preventDefault() {}});
  const up = code => browser.onkeyup({code});
  for (const [code, bytes] of Object.entries({
    KeyZ:[1], KeyA:[2], KeyR:[4], Enter:[8], ArrowUp:[16], ArrowDown:[32],
    ArrowLeft:[64], ArrowRight:[128], KeyX:[0,1], KeyS:[0,2], KeyQ:[0,4], KeyW:[0,8]
  })) {
    down(code);
    await send(...bytes);
    up(code);
    await send(0);
  }
  browser.onkeydown({code: 'KeyW', metaKey: true, preventDefault() {assert.fail();}});
  await send(0);
  read(0, 4);
  down('ArrowRight');
  down('KeyS');
  up('KeyS');
  await send(129, 6);
  await send(129, 4);
  read();
  await send(128);
  down('KeyQ');
  browser.onblur();
  focused = false;
  await send(0);
  assert.equal(read(9), 0);
  focused = true;
  pad.connected = false;
  assert.equal(read(15), 0);
  pad.connected = true;
  pad.mapping = '';
  assert.equal(read(15), 0);
  browser.navigator.getGamepads = () => {throw Error('denied');};
  await send(0);
  toggle.checked = false;
  toggle.onchange();
  assert.equal(elements['#pad-state'].textContent, '');
  console.log('Simulated preview controller checks passed');
}
test().catch(error => {console.error(error); process.exitCode = 1;});
