#!/usr/bin/env node
// SocialTaste installer: copies the skill folder into the skills directory of one or more AI
// coding agents, in this project or globally, and can install the Python renderer it needs.
import { cpSync, existsSync, lstatSync, mkdirSync, rmSync, readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = dirname(fileURLToPath(import.meta.url));
const SKILL_SRC = resolve(HERE, '..', 'skills', 'socialtaste');
const VERSION = JSON.parse(readFileSync(resolve(HERE, '..', 'package.json'), 'utf8')).version;

// [marker folder used to detect the agent, project skills folder, home skills folder, name]
const SHARED = '.agents/skills';
const TARGETS = {
  claude: ['.claude', '.claude/skills', '.claude/skills', 'Claude Code'],
  codex: ['.codex', SHARED, SHARED, 'Codex'],
  cursor: ['.cursor', SHARED, SHARED, 'Cursor'],
  gemini: ['.gemini', SHARED, SHARED, 'Gemini CLI'],
  antigravity: ['.antigravity', SHARED, '.gemini/config/skills', 'Antigravity'],
  agents: ['.agents', SHARED, SHARED, 'Any agent that reads .agents/skills'],
  opencode: ['.opencode', SHARED, SHARED, 'OpenCode'],
  windsurf: ['.windsurf', SHARED, SHARED, 'Windsurf'],
  droid: ['.factory', SHARED, SHARED, 'Factory Droid'],
  roocode: ['.roo', SHARED, SHARED, 'Roo Code'],
  kilocode: ['.kilocode', SHARED, SHARED, 'Kilo Code'],
  trae: ['.trae', '.trae/skills', '.trae/skills', 'Trae'],
  augment: ['.augment', SHARED, SHARED, 'Augment'],
  continue: ['.continue', '.continue/skills', '.continue/skills', 'Continue'],
  codebuddy: ['.codebuddy', '.codebuddy/skills', '.codebuddy/skills', 'CodeBuddy'],
  warp: ['.warp', SHARED, SHARED, 'Warp'],
};
const PYTHON = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const folder = (k, global) => TARGETS[k][global ? 2 : 1];

const HELP = `socialtaste ${VERSION}: install the SocialTaste carousel skill into your AI agent

Usage
  npx github:zaps-design/socialtaste init [--ai <agent>[,<agent>...]|all] [--global] [--deps] [--force] [--dry-run]
  npx github:zaps-design/socialtaste uninstall --ai <agent>|all [--global] [--dry-run]
  npx github:zaps-design/socialtaste agents          list supported agents and their skill folders

Options
  --ai       which agent(s); default: every agent whose folder already exists here, else claude
  --global   install into your home folder (all projects) instead of this project
  --deps     also run: python3 -m pip install -r requirements.txt && python3 -m playwright install chromium
             (set PYTHON to use another interpreter, for example a virtual environment's)
  --force    replace a copy that is already installed
  --dry-run  show what would happen, change nothing

Examples
  npx github:zaps-design/socialtaste init --ai claude
  npx github:zaps-design/socialtaste init --ai codex,cursor --global --deps`;

function parse(argv) {
  const a = { cmd: argv[0], ai: null, global: false, deps: false, force: false, dry: false };
  for (let i = 1; i < argv.length; i++) {
    const t = argv[i];
    if (t === '--ai') {
      a.ai = argv[++i];
      if (!a.ai || a.ai.startsWith('-')) { console.error('--ai needs a value, for example --ai claude,codex or --ai all'); process.exit(2); }
    }
    else if (t.startsWith('--ai=')) a.ai = t.slice(5);
    else if (t === '--global' || t === '-g') a.global = true;
    else if (t === '--deps') a.deps = true;
    else if (t === '--force') a.force = true;
    else if (t === '--dry-run') a.dry = true;
    else if (t === '-h' || t === '--help') a.cmd = 'help';
    else { console.error(`unknown option ${t}`); process.exit(2); }
  }
  return a;
}

function pick(a, base) {
  if (a.ai === 'all') return Object.keys(TARGETS);
  if (a.ai) {
    const list = a.ai.split(',').map(s => s.trim().toLowerCase()).filter(Boolean);
    for (const k of list) if (!TARGETS[k]) { console.error(`unknown agent "${k}"; run: npx github:zaps-design/socialtaste agents`); process.exit(2); }
    return list;
  }
  const found = Object.keys(TARGETS).filter(k => existsSync(join(base, TARGETS[k][0])));
  return found.length ? found : ['claude'];
}

function init(a) {
  const base = a.global ? homedir() : process.cwd();
  const done = new Set();
  for (const k of pick(a, base)) {
    const dest = join(base, folder(k, a.global), 'socialtaste');
    if (done.has(dest)) continue;
    done.add(dest);
    console.log(`${a.dry ? '[dry-run] ' : ''}${TARGETS[k][3].padEnd(36)} -> ${dest}`);
    if (lstatSync(dest, { throwIfNoEntry: false })) {
      if (!a.force) {
        console.error(`  already installed; add --force to replace it (your changes in that folder will be lost)`);
        process.exitCode = 1;
        continue;
      }
      if (!a.dry) rmSync(dest, { recursive: true, force: true });
    }
    if (a.dry) continue;
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(SKILL_SRC, dest, { recursive: true });
  }
  const req = join(SKILL_SRC, 'requirements.txt');
  if (a.deps && !a.dry) {
    for (const cmd of [[PYTHON, ['-m', 'pip', 'install', '-r', req]], [PYTHON, ['-m', 'playwright', 'install', 'chromium']]]) {
      console.log(`$ ${cmd[0]} ${cmd[1].join(' ')}`);
      const r = spawnSync(cmd[0], cmd[1], { stdio: 'inherit' });
      if (r.status !== 0) { console.error('dependency step failed; install them by hand (see README)'); process.exit(1); }
    }
  } else if (!a.dry) {
    console.log(`\nThe skill renders with Python. If you have not yet:\n  ${PYTHON} -m pip install playwright pillow numpy\n  ${PYTHON} -m playwright install chromium`);
  }
  if (!a.dry && !process.exitCode) console.log(`\nDone. Ask your agent: "Make an Instagram carousel for <your brand> about <topic>".`);
}

function uninstall(a) {
  const base = a.global ? homedir() : process.cwd();
  if (!a.ai) { console.error('uninstall needs --ai <agent> or --ai all'); process.exit(2); }
  const keys = pick(a, base);
  for (const k of keys) {
    const dest = join(base, folder(k, a.global), 'socialtaste');
    if (!lstatSync(dest, { throwIfNoEntry: false })) continue;
    if (!a.dry) rmSync(dest, { recursive: true, force: true });
    console.log(`${a.dry ? '[dry-run] would remove' : 'removed'} ${dest}`);
  }
}

const a = parse(process.argv.slice(2));
if (a.cmd === 'init' || a.cmd === 'install') init(a);
else if (a.cmd === 'uninstall' || a.cmd === 'remove') uninstall(a);
else if (a.cmd === 'agents') for (const [k, [, p, g, n]] of Object.entries(TARGETS)) console.log(`${k.padEnd(12)} ${n.padEnd(36)} ${p}/socialtaste${g === p ? '' : `   (--global: ~/${g}/socialtaste)`}`);
else if (a.cmd === '--version' || a.cmd === '-v') console.log(VERSION);
else console.log(HELP);
