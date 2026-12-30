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
  assert.strictEqual(uruchom([prosba('dalej'), odpowiedz(220000), wynikNarzedzia(), odpowiedz(240000)]), null);
});

test('przekroczenie 300 tys. w tej turze: komunikat dla użytkownika, bez zatrzymywania pracy', () => {
  const w = uruchom([prosba('dalej'), odpowiedz(270000), wynikNarzedzia(), odpowiedz(305000)]);
  assert.match(w.systemMessage, /305 tys\./);
  assert.match(w.systemMessage, /nową sesję/);
  assert.strictEqual(w.decision, undefined);
  assert.strictEqual(w.continue, undefined);
});

test('kolejna tura w tym samym przedziale: bez powtórki', () => {
  assert.strictEqual(uruchom([prosba('a'), odpowiedz(305000), koniecTury(), prosba('b'), odpowiedz(310000), wynikNarzedzia(), odpowiedz(320000)]), null);
});

test('następny próg co 50 tys.: komunikat znowu', () => {
  const w = uruchom([prosba('a'), odpowiedz(330000), koniecTury(), prosba('b'), odpowiedz(340000), wynikNarzedzia(), odpowiedz(353000)]);
  assert.match(w.systemMessage, /353 tys\./);
});

test('skill wczytany w tej samej turze po przekroczeniu progu: komunikat zostaje', () => {
  const w = uruchom([prosba('dalej'), odpowiedz(240000), wynikNarzedzia(), odpowiedz(380000), trescSkilla(), odpowiedz(390000)]);
  assert.match(w.systemMessage, /390 tys\./);
});

test('wiadomość dopisana przez użytkownika w trakcie tury nie kasuje komunikatu', () => {
  assert.ok(uruchom([prosba('a'), odpowiedz(305000), prosba('i jeszcze to'), odpowiedz(310000)]));
});

test('wyniki narzędzi i powtórzone linie tej samej odpowiedzi nie są nową turą', () => {
  const a = odpowiedz(299000);
  assert.ok(uruchom([prosba('a'), a, a, wynikNarzedzia(), odpowiedz(301000)]));
});

test('hook dopiero co wznowiony przez inny hook Stop: milczy', () => {
  assert.strictEqual(uruchom([prosba('a'), odpowiedz(250000), odpowiedz(310000)], { stop_hook_active: true }), null);
});

test('zepsuta linia, brak pliku albo złe wejście: milczy i nie przeszkadza', () => {
  assert.strictEqual(uruchom(['{zepsute', prosba('a'), odpowiedz(230000)]), null);
  assert.strictEqual(uruchom([], { transcript_path: '/nie/ma/takiego.jsonl' }), null);
  const r = spawnSync('node', [HOOK], { input: 'nie json', encoding: 'utf8' });
  assert.strictEqual(r.status, 0);
  assert.strictEqual(r.stdout, '');
});

// Komunikat dla agenta: każde wywołanie to osobny proces, jak w Claude Code; znacznik leży w TMPDIR testu.
function sesjaAgenta() {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'dlugosc-agent-'));
  const zapis = path.join(folder, 'sesja.jsonl');
  return (linie, dodatki = {}) => {
    fs.writeFileSync(zapis, linie.map(l => (typeof l === 'string' ? l : JSON.stringify(l))).join('\n') + '\n');
    const wejscie = { hook_event_name: 'PostToolBatch', session_id: 'abc-123', transcript_path: zapis, ...dodatki };
    const r = spawnSync('node', [HOOK], { input: JSON.stringify(wejscie), encoding: 'utf8', env: { ...process.env, TMPDIR: folder } });
    assert.strictEqual(r.status, 0, r.stderr);
    return r.stdout.trim() ? JSON.parse(r.stdout) : null;
  };
}

test('agent: poniżej 300 tys. cisza, po przekroczeniu jeden komunikat w środku tury, bez powtórek', () => {
  const hook = sesjaAgenta();
  assert.strictEqual(hook([prosba('dalej'), odpowiedz(299000)]), null);
  const w = hook([prosba('dalej'), odpowiedz(303000), wynikNarzedzia()]);
  assert.strictEqual(w.hookSpecificOutput.hookEventName, 'PostToolBatch');
  assert.match(w.hookSpecificOutput.additionalContext, /303 tys\..*HANDOVER\.md.*przekazanie.*nowej sesji/);
  assert.strictEqual(w.decision, undefined);
  assert.strictEqual(hook([odpowiedz(310000)]), null);
  assert.strictEqual(hook([odpowiedz(360000)], { hook_event_name: 'UserPromptSubmit' }), null);
});

test('agent: próg przekroczony w ostatniej odpowiedzi tury, komunikat przy następnej wiadomości', () => {
  const w = sesjaAgenta()([odpowiedz(305000), koniecTury()], { hook_event_name: 'UserPromptSubmit' });
  assert.strictEqual(w.hookSpecificOutput.hookEventName, 'UserPromptSubmit');
});

test('agent: po skróceniu rozmowy i ponownym przekroczeniu progu komunikat wraca', () => {
  const hook = sesjaAgenta();
  assert.ok(hook([odpowiedz(305000)]));
  assert.strictEqual(hook([odpowiedz(140000)]), null);
  assert.ok(hook([odpowiedz(301000)]));
});

test('agent: odpowiedź z błędem API nie kasuje znacznika', () => {
  const hook = sesjaAgenta();
  const blad = { type: 'assistant', isApiErrorMessage: true, message: { usage: { input_tokens: 0 } } };
  assert.ok(hook([odpowiedz(305000)]));
  assert.strictEqual(hook([odpowiedz(305000), blad]), null);
  assert.strictEqual(hook([odpowiedz(306000)]), null);
});

test('agent: duży wynik narzędzia na końcu zapisu nie zasłania ostatniej odpowiedzi', () => {
  const duzy = { type: 'user', message: { role: 'user', content: 'ż'.repeat(3 * 1024 * 1024) } };
  assert.ok(sesjaAgenta()([odpowiedz(305000), duzy]));
});

test('agent: podagent nie dostaje komunikatu, a zepsuty zapis albo wejście daje ciszę', () => {
  assert.strictEqual(sesjaAgenta()([odpowiedz(350000)], { agent_id: 'a1' }), null);
  assert.strictEqual(sesjaAgenta()([{ ...odpowiedz(350000), isSidechain: true }]), null);
  assert.strictEqual(sesjaAgenta()(['{zepsute', 'null']), null);
  assert.strictEqual(sesjaAgenta()([odpowiedz(350000)], { transcript_path: '/nie/ma/takiego.jsonl' }), null);
  assert.strictEqual(sesjaAgenta()([odpowiedz(350000)], { session_id: '../x' }), null);
});
