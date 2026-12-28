// Testy hooka Stop skrypty/globalne/hooks/dlugosc-sesji.js na sztucznych zapisach rozmów.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const HOOK = path.resolve(__dirname, '..', 'skrypty', 'globalne', 'hooks', 'dlugosc-sesji.js');

const prosba = tekst => ({ type: 'user', message: { role: 'user', content: tekst } });
const wynikNarzedzia = () => ({ type: 'user', message: { role: 'user', content: [{ type: 'tool_result', tool_use_id: 'x', content: 'ok' }] } });
// Tak Claude Code zapisuje w rozmowie koniec tury, po uruchomieniu hooków Stop.
const koniecTury = () => ({ type: 'system', subtype: 'stop_hook_summary', hookCount: 1 });
// Treść wczytanego skilla albo przeglądu kodu: wygląda jak wiadomość użytkownika, ale przychodzi w środku tury.
const trescSkilla = () => ({ type: 'user', isMeta: true, message: { role: 'user', content: [{ type: 'text', text: 'Base directory for this skill: …' }] } });
let licznik = 0;
const odpowiedz = kontekst => ({
  type: 'assistant',
  message: { id: `msg_${++licznik}`, usage: { input_tokens: 10, cache_read_input_tokens: kontekst - 110, cache_creation_input_tokens: 100, output_tokens: 50 } },
});

function uruchom(linie, dodatki = {}) {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'dlugosc-'));
  const zapis = path.join(folder, 'sesja.jsonl');
  fs.writeFileSync(zapis, linie.map(l => (typeof l === 'string' ? l : JSON.stringify(l))).join('\n') + '\n');
  const wejscie = JSON.stringify({ hook_event_name: 'Stop', transcript_path: zapis, stop_hook_active: false, ...dodatki });
  const r = spawnSync('node', [HOOK], { input: wejscie, encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout.trim() ? JSON.parse(r.stdout) : null;
}

test('krótka rozmowa: bez komunikatu', () => {
  assert.strictEqual(uruchom([prosba('dalej'), odpowiedz(70000), wynikNarzedzia(), odpowiedz(90000)]), null);
});

test('przekroczenie 150 tys. w tej turze: komunikat dla użytkownika, bez zatrzymywania pracy', () => {
  const w = uruchom([prosba('dalej'), odpowiedz(120000), wynikNarzedzia(), odpowiedz(155000)]);
  assert.match(w.systemMessage, /155 tys\./);
  assert.match(w.systemMessage, /nową sesję/);
  assert.strictEqual(w.decision, undefined);
  assert.strictEqual(w.continue, undefined);
});

test('kolejna tura w tym samym przedziale: bez powtórki', () => {
  assert.strictEqual(uruchom([prosba('a'), odpowiedz(155000), koniecTury(), prosba('b'), odpowiedz(160000), wynikNarzedzia(), odpowiedz(170000)]), null);
});

test('następny próg co 50 tys.: komunikat znowu', () => {
  const w = uruchom([prosba('a'), odpowiedz(180000), koniecTury(), prosba('b'), odpowiedz(190000), wynikNarzedzia(), odpowiedz(203000)]);
  assert.match(w.systemMessage, /203 tys\./);
});

test('skill wczytany w tej samej turze po przekroczeniu progu: komunikat zostaje', () => {
  const w = uruchom([prosba('dalej'), odpowiedz(90000), wynikNarzedzia(), odpowiedz(230000), trescSkilla(), odpowiedz(240000)]);
  assert.match(w.systemMessage, /240 tys\./);
});

test('wiadomość dopisana przez użytkownika w trakcie tury nie kasuje komunikatu', () => {
  assert.ok(uruchom([prosba('a'), odpowiedz(155000), prosba('i jeszcze to'), odpowiedz(160000)]));
});

test('wyniki narzędzi i powtórzone linie tej samej odpowiedzi nie są nową turą', () => {
  const a = odpowiedz(149000);
  assert.ok(uruchom([prosba('a'), a, a, wynikNarzedzia(), odpowiedz(151000)]));
});

test('hook dopiero co wznowiony przez inny hook Stop: milczy', () => {
  assert.strictEqual(uruchom([prosba('a'), odpowiedz(100000), odpowiedz(160000)], { stop_hook_active: true }), null);
});

test('zepsuta linia, brak pliku albo złe wejście: milczy i nie przeszkadza', () => {
  assert.strictEqual(uruchom(['{zepsute', prosba('a'), odpowiedz(80000)]), null);
  assert.strictEqual(uruchom([], { transcript_path: '/nie/ma/takiego.jsonl' }), null);
  const r = spawnSync('node', [HOOK], { input: 'nie json', encoding: 'utf8' });
  assert.strictEqual(r.status, 0);
  assert.strictEqual(r.stdout, '');
});
