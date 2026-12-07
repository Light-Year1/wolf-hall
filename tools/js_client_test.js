/* Headless DOM test of the mobile web client using jsdom. */
'use strict';

const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.resolve(__dirname, '..');
const WEB = path.join(ROOT, 'android', 'gradle', 'app', 'src', 'main', 'assets');
const INDEX = path.join(WEB, 'index.html');

let failures = 0;
function check(cond, msg) {
  if (cond) {
    console.log('  ok  ' + msg);
  } else {
    failures++;
    console.log('  FAIL ' + msg);
  }
}
function sleep(ms) {
  return new Promise(function (r) { setTimeout(r, ms); });
}

function makeStub(win) {
  win.__sent = [];
  win.__conn = null;
  win.__voice = null;
  win.__hostArgs = null;
  return {
    prefs: function () { return JSON.stringify({ nick: '测试员', lang: 'zh', matches: [] }); },
    savePrefs: function () {},
    hasSpeech: function () { return false; },
    locale: function () { return 'zh-CN'; },
    setScreen: function (n) { win.__screen = n; },
    exitApp: function () {},
    toast: function () {},
    speech: function () {},
    voiceTalk: function () {},
    voiceStop: function () {},
    voiceStart: function (h, p, t) {
      win.__voice = { h: h, p: p, t: t };
      setTimeout(function () { win.WH.onVoice(true, ''); }, 0);
    },
    connect: function (host, port, hello) {
      win.__conn = { host: host, port: port, hello: JSON.parse(hello) };
      setTimeout(function () { win.WH.onLink('open', ''); }, 0);
    },
    send: function (line) { win.__sent.push(JSON.parse(line)); },
    disconnect: function () {},
    startHost: function (p, w, g) {
      win.__hostArgs = { p: p, w: w, g: g };
      setTimeout(function () {
        win.WH.onHostResult(JSON.stringify({
          ok: true, code: '2CWA-CF8J-EJ66', ip: '192.168.1.23', port: 51234, voice_port: 51235,
          config: { players: p, wolves: w, gods: g, villagers: p - w - g }
        }));
      }, 0);
    },
    stopHost: function () { win.__hostStopped = true; }
  };
}

async function main() {
  const dom = await JSDOM.fromFile(INDEX, {
    runScripts: 'dangerously',
    resources: 'usable',
    pretendToBeVisual: true,
    url: 'file:///' + INDEX.replace(/\\/g, '/'),
    beforeParse: function (win) { win.WH = makeStub(win); }
  });
  const win = dom.window;
  await new Promise(function (resolve) {
    if (win.document.readyState === 'complete') return resolve();
    win.addEventListener('load', function () { resolve(); });
  });
  for (let i = 0; i < 50 && typeof win.go !== 'function'; i++) await sleep(20);
  check(typeof win.go === 'function', 'app.js executed');
  const q = function (sel) { return win.document.querySelector(sel); };
  const text = function () { return win.document.getElementById('app').textContent; };

  win.go('menu');
  check(text().indexOf('测试员') >= 0, 'menu shows nickname');

  q('[data-a="nav"][data-s="play"]').click();
  check(text().indexOf('创建房间') >= 0, 'play screen shows create');
  q('[data-a="nav"][data-s="create"]').click();
  check(text().indexOf('神职数量') >= 0, 'create screen rendered');

  q('[data-a="create-room"]').click();
  await sleep(60);
  check(win.__hostArgs && win.__hostArgs.p === 12 && win.__hostArgs.g === 4, 'startHost called with 12/4/4');
  check(win.__conn && win.__conn.host === '127.0.0.1' && win.__conn.port === 51234, 'client connects to local host');

  const cfg = { players: 4, wolves: 1, gods: 2, villagers: 1 };
  win.WH.onNet(JSON.stringify({
    op: 'welcome', token: 't1', seat: 1, spectator: false, host: true, name: '测试员',
    code: '2CWA-CF8J-EJ66', ip: '192.168.1.23', port: 51234, voice_port: 51235, config: cfg, phase: 'lobby'
  }));
  win.WH.onNet(JSON.stringify({
    op: 'room', code: '2CWA-CF8J-EJ66', ip: '192.168.1.23', port: 51234, config: cfg, phase: 'lobby',
    players: [
      { seat: 1, name: '测试员', connected: true, host: true },
      { seat: 2, name: '好友A', connected: true, host: false },
      { seat: 3, name: '好友B', connected: true, host: false },
      { seat: 4, name: '好友C', connected: true, host: false }
    ],
    spectators: [{ seat: 1, name: '', connected: false }],
    can_start: true, you: 1, you_are_host: true
  }));
  await sleep(30);
  check(text().indexOf('2CWA-CF8J-EJ66') >= 0, 'lobby shows invite code');
  check(text().indexOf('开始游戏') >= 0, 'host sees start button');
  q('[data-a="start-game"]').click();
  check(win.__sent.some(function (m) { return m.op === 'start'; }), 'start request sent');

  win.go('join');
  q('#code').value = '2CWA-CF8J-EJ66';
  q('[data-a="join"]').click();
  await sleep(30);
  check(win.__conn && win.__conn.host === '192.168.1.23' && win.__conn.port === 51234, 'invite code decoded');

  const players = [];
  for (let i = 1; i <= 4; i++) {
    players.push({ seat: i, name: 'P' + i, alive: i !== 2, connected: true, host: i === 1, voted: false, votes: 0 });
  }
  win.WH.onNet(JSON.stringify({
    op: 'state',
    snap: {
      phase: 'wolf', round: 1, remaining: 20, over: false, winner: null, seat: 1, speaker: null,
      god_view: false, acted: [], dead_tonight: [], vote_result: null, mvp: null,
      players: players, log: [],
      me: { role: 'wolf', alive: true, can_vote: true, heal_left: 1, poison_left: 1, guard_last: null },
      teammates: [2],
      action: { kind: 'wolf', targets: [2, 3, 4], self: false }
    }
  }));
  await sleep(30);
  check(win.document.querySelectorAll('.pc').length === 4, 'game board rendered');
  q('[data-a="pick"][data-s="3"]').click();
  q('[data-a="confirm"]').click();
  check(win.__sent.some(function (m) { return m.op === 'action' && m.action && m.action.target === 3; }),
    'action sent with target');

  q('[data-a="role"]').click();
  await sleep(20);
  check(win.document.getElementById('sheet').textContent.indexOf('狼人') >= 0, 'role sheet opens');
  win.closeSheet();

  q('[data-a="open-chat"]').click();
  await sleep(20);
  q('[data-a="talk-toggle"]').click();
  await sleep(30);
  check(win.__voice && win.__voice.p === 51235, 'voice channel starts on demand');

  win.go('profile');
  check(text().indexOf('总场数') >= 0, 'profile renders');

  // host can leave even before the room is full (custom confirm dialog)
  win.go('lobby');
  win.WH.onNet(JSON.stringify({
    op: 'room', code: '2CWA-CF8J-EJ66', ip: '192.168.1.23', port: 51234,
    config: { players: 4, wolves: 1, gods: 2, villagers: 1 }, phase: 'lobby',
    players: [
      { seat: 1, name: '测试员', connected: true, host: true },
      { seat: 2, name: '好友A', connected: true, host: false },
      { seat: 3, name: '', connected: false, host: false },
      { seat: 4, name: '', connected: false, host: false }
    ],
    spectators: [], can_start: false, you: 1, you_are_host: true
  }));
  await sleep(40);
  win.__sent.length = 0;
  q('[data-a="leave-room"]').click();
  await sleep(20);
  var modal = win.document.querySelector('.modal');
  check(!!modal, 'leave confirm dialog opens');
  if (modal) modal.querySelector('[data-c="yes"]').click();
  await sleep(30);
  check(win.__sent.some(function (m) { return m.op === 'leave'; }), 'host leave request sent');

  // replay: result button, viewer, back, and history entry
  win.S.seat = 1;
  var replay = {
    version: 1, config: { players: 4, wolves: 1, gods: 2 }, winner: 'wolf', rounds: 1,
    players: [
      { seat: 1, name: '测试员', role: 'wolf' }, { seat: 2, name: '好友A', role: 'seer' },
      { seat: 3, name: '好友B', role: 'witch' }, { seat: 4, name: '好友C', role: 'villager' }
    ],
    events: [
      { kind: 'night', round: 1, n: 1 },
      { kind: 'wolf', round: 1, target: 4, votes: { '1': 4 } },
      { kind: 'seer', round: 1, seat: 2, target: 1, result: 'wolf' },
      { kind: 'deaths', round: 1, seats: [4] },
      { kind: 'end', round: 1, winner: 'wolf' }
    ]
  };
  win.WH.onNet(JSON.stringify({
    op: 'ended',
    results: {
      winner: 'wolf', mvp: 1, rounds: 1,
      rows: [
        { seat: 1, name: '测试员', role: 'wolf', side: 'wolf', alive: true, win: true, score: 88,
          dims: { win: 40, skill: 22, vote: 9, survive: 10, join: 4 } },
        { seat: 2, name: '好友A', role: 'seer', side: 'good', alive: false, win: false, score: 40,
          dims: { win: 0, skill: 20, vote: 8, survive: 6, join: 3 } }
      ],
      replay: replay
    }
  }));
  await sleep(50);
  check(win.S.screen === 'result', 'ended shows result screen');
  check(!!win.document.querySelector('[data-a="open-replay"]'), 'result shows replay button');
  q('[data-a="open-replay"]').click();
  await sleep(40);
  check(win.S.screen === 'replay', 'replay screen opens');
  check(win.document.querySelectorAll('.rp-card').length === 4, 'replay shows all seats');
  q('[data-a="rp-next"]').click();
  await sleep(20);
  check(win.S.rpIndex === 1, 'replay steps forward');
  q('[data-a="back"]').click();
  await sleep(30);
  check(win.S.screen === 'result', 'back returns to result');

  win.go('profile');
  check(win.document.body.textContent.indexOf('点击查看复盘') >= 0, 'profile marks replayable match');
  var hist = win.document.querySelector('.hist');
  hist.click();
  await sleep(40);
  check(win.S.screen === 'replay', 'history opens replay');

  // --- P2P mesh: hosting publishes a U/ code, joining one goes through the bridge
  win.WH.meshAvailable = function () { return true; };
  win.WH.startHostMesh = function (p, w, g, node, mapping, port) {
    win.__meshHost = { p: p, w: w, g: g, node: node, mapping: mapping };
    setTimeout(function () {
      win.WH.onHostResult(JSON.stringify({
        ok: true, code: 'U/AAAA-BBBB-CCCC-DDDD-EEEE', ip: '192.168.1.23', port: 51234,
        voice_port: 51235, config: { players: p, wolves: w, gods: g, villagers: p - w - g },
        mesh: true, mesh_code: 'U/AAAA-BBBB-CCCC-DDDD-EEEE', mesh_key: 'ABCD2345',
        mesh_node: 'wss://et.chinokou.cn'
      }));
    }, 0);
  };
  win.WH.joinMesh = function (code, node) {
    win.__meshJoin = { code: code, node: node };
    setTimeout(function () { win.WH.onMeshJoin(true, 40111, '', 'ABCD2345'); }, 0);
  };

  win.go('create');
  q('[data-a="create-room"]').click();
  await sleep(60);
  check(!!win.__meshHost, 'host uses the mesh bridge when P2P is on');
  check(win.__conn && win.__conn.hello && win.__conn.hello.key === 'ABCD2345',
    'host client also presents the room key');
  check(win.__meshHost && /^[a-z]+:\/\//.test(win.__meshHost.node), 'host passes a node uri');
  win.WH.onNet(JSON.stringify({
    op: 'room', code: 'U/AAAA-BBBB-CCCC-DDDD-EEEE', ip: '127.0.0.1', port: 51234,
    config: { players: 4, wolves: 1, gods: 2, villagers: 1 }, phase: 'lobby',
    players: [{ seat: 1, name: 'P1', connected: true, host: true }],
    spectators: [], can_start: false, you: 1, you_are_host: true
  }));
  await sleep(40);
  check(text().indexOf('U/AAAA-BBBB-CCCC-DDDD-EEEE') >= 0, 'lobby shows the mesh code');
  win.WH.onMesh('up', '');
  await sleep(20);
  check(text().indexOf('P2P') >= 0, 'lobby reports the mesh state');

  win.go('join');
  q('#code').value = 'U/AAAA-BBBB-CCCC-DDDD-EEEE';
  q('[data-a="join"]').click();
  await sleep(60);
  check(win.__meshJoin && win.__meshJoin.code.indexOf('U/') === 0, 'join hands the U/ code to the bridge');
  check(win.__conn && win.__conn.host === '127.0.0.1' && win.__conn.port === 40111,
    'mesh join dials the forwarded loopback port');
  check(win.__conn && win.__conn.hello && win.__conn.hello.key === 'ABCD2345',
    'mesh join presents the room key');

  console.log(failures === 0 ? '\nALL PASS' : '\n' + failures + ' FAILURES');
  dom.window.close();
  process.exit(failures === 0 ? 0 : 1);
}

main().catch(function (e) {
  console.error(e);
  process.exit(1);
});
