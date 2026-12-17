'use strict';
// node bench/application/tokens.cjs    Requires js-tiktoken 1.0.21.
// Compare authored game sources for The Last Berth, encoding each file separately.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {getEncoding} = require('js-tiktoken');
const base = path.join(__dirname, '../../demos/last-berth');
const port = path.join(base, 'app');
const read = (dir, name) => fs.readFileSync(path.join(dir, name), 'utf8');
const files = (dir, names) => Object.fromEntries(names.map(name => [name, read(dir, name)]));
const kernels = files(base, ['rules.rk', 'pigment.rk']);

const c = files(base, ['voyage.h','live.h','art.h','watercolor.h','ui.h','ocean.h','deck.h']);
const ra = files(port, fs.readdirSync(port).filter(f => f.endsWith('.ra')).sort());
assert(Object.keys(ra).length);
const sea = read(base, 'sea.c');
const launch = sea.search(/^void launch\(/m);
assert(launch >= 0);
c['sea.c:API'] = sea.slice(launch,sea.lastIndexOf('#endif'));
c['ui.h'] = c['ui.h'].replace('#include "format.h"\n','');
// Lexical control for these sources. Protect quoted text,
// escapes, pp-numbers and operators, including boundaries such as "- -".
// Keep directives on their own lines and retain object/function macro spacing.
const pattern = /(?:u8|[LuU])?"(?:\\.|[^"\\\n])*"|(?:[LuU])?'(?:\\.|[^'\\\n])*'|\/\/[^\n]*|\/\*[\s\S]*?\*\/|\s+|[A-Za-z_]\w*|(?:\d|\.\d)(?:[eEpP][+-]|[\w.])*|>>=|<<=|\.\.\.|\+\+|--|->|&&|\|\||<<|>>|[+\-*\/%&|^<>=!]=|##|<:|:>|<%|%>|%:|./g;
const lex = text => (text.match(pattern) || []).filter(t => !/^(?:\s|\/\/|\/\*)/.test(t));
function compact(input, joinLines) {
  assert(!/\\\r?\n/.test(input), 'line splices unsupported in game files');
  const clean = input.replace(pattern, t => /^\/(?:\/|\*)/.test(t) ? ' ' + t.replace(/[^\n]/g, '') : t);
  let out = '', prev = '';
  for (const line of clean.split('\n')) {
    const parts = lex(line);
    if (!parts.length) continue;
    const directive = parts[0] === '#';
    if (directive && prev) { out += '\n'; prev = ''; }
    for (const [i,t] of parts.entries()) {
      const macro = directive && i === 3 && /^\s*#\s*define\s+\w+\s+\(/.test(line);
      if (prev && (macro || lex(prev + t)[0] !== prev || prev+t === '/*')) out += ' ';
      out += t;
      prev = t;
    }
    if (directive || !joinLines) { out += '\n'; prev = ''; }
  }
  if (prev) out += '\n';
  assert.deepEqual(lex(out), lex(input), 'minification changed a lexical token');
  return out;
}
const map = (obj, fn) => Object.fromEntries(Object.entries(obj).map(([k,v]) => [k,fn(v)]));
const enc = ['o200k_base','cl100k_base'].map(name => getEncoding(name));
const count = src => [Buffer.byteLength(src), ...enc.map(e => e.encode(src).length)];
const add = (a,b) => a.map((n,i) => n + b[i]);
const totals = {};
function row(label, values) {
  console.log(label.padEnd(27), ...values.map(n => String(n).padStart(12)));
}
function group(label, sources, show = true) {
  const values = map(sources, count);
  if (show) for (const [f,n] of Object.entries(values)) row('  '+f, n);
  totals[label] = Object.values(values).reduce(add);
  row(label, totals[label]);
}
console.log('Game sources per file. C ui.h excludes fmt and <stdarg.h>. sea.c starts at launch.');
console.log('Compact preserves nonempty lines. Joined removes further newlines except at directives.');
row('Game scope', ['UTF8 bytes','o200k_base','cl100k_base']);
group('Shared kernels', kernels);
for (const [name,src] of [['C',c], ['Rill',ra]]) {
  for (const mode of ['raw','compact','joined']) {
    const text = mode === 'raw' ? src : map(src, s => compact(s, mode === 'joined'));
    group(name + ' ' + mode, text, mode !== 'joined');
    row('  including kernels', add(totals[name + ' ' + mode], totals['Shared kernels']));
  }
}
console.log('\nSavings vs C, including identical kernels');
for (const [a,b] of [['raw','raw'],['compact','raw'],['compact','compact'],['joined','joined']]) {
  const ref = add(totals['C '+a], totals['Shared kernels']);
  const dest = add(totals['Rill '+b], totals['Shared kernels']);
  row('C '+a+' → Rill '+b, ref.map((n,i) => ((n-dest[i])*100/n).toFixed(2)+'%'));
}
console.log('\nExcluded host inventory, both targets, excluding tests and generated code');
group('Shared host sources', {...files(base,['linux.c','format.h','rows.h']), 'sea.c:prefix':sea.slice(0,launch)});
group('App guide', files(path.join(base,'../../skills/rillasm'),['APP.md']));
