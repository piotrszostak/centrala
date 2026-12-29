// Zatrzymuje adb w postaci, której wyjątek z sandbox.excludedCommands nie wypuszcza poza sandbox (hook PreToolUse dla Bash).
// W sandboksie adb startuje własny serwer i nie widzi telefonu, a błąd wygląda jak odłączony kabel.
'use strict';
const fs = require('fs'),
  path = require('path');

const SLOWA_POWLOKI = new Set(['do', 'then', 'else', 'if', 'while', 'until', '{', '!']);

// Komendy z linii powłoki ({ slowa, zagniezdzona, poPotoku, ucieczka }) i cechy, które kierują całość do sandboksa.
function rozbierz(src) {
  const komendy = [],
    cechy = { potok: false, przekierowanie: false, podstawienie: false };
  let i = 0;
  function czytaj(stop, zagniezdzona) {
    let slowa = [],
      slowo = null,
      ucieczka = false,
      poPotoku = false,
      heredoki = [];
    const dodaj = x => (slowo = (slowo || '') + x);
    const koniecSlowa = () => {
      if (slowo !== null) slowa.push(slowo);
      slowo = null;
    };
    const koniecKomendy = potok => {
      koniecSlowa();
      if (slowa.length) komendy.push({ slowa, zagniezdzona, poPotoku, ucieczka });
      slowa = [];
      ucieczka = false;
      poPotoku = potok;
    };
    // $(…) albo `…`: true, gdy zaczyna się w tym miejscu
    const podstawienie = () => {
      const zamkniecie = src[i] === '`' ? '`' : src.startsWith('$(', i) ? ')' : '';
      if (!zamkniecie) return false;
      cechy.podstawienie = true;
      i += zamkniecie === ')' ? 2 : 1;
      czytaj(zamkniecie, true);
      dodaj('…');
      return true;
    };
    while (i < src.length) {
      const c = src[i];
      if (c === stop) {
        i++;
        break;
      }
      if (c === '\\') {
        if (src[i + 1] !== '\n') dodaj(src[i + 1] || '');
        i += 2;
      } else if (c === "'") {
        const e = src.indexOf("'", i + 1),
          koniec = e < 0 ? src.length : e;
        dodaj(src.slice(i + 1, koniec));
        i = koniec + 1;
      } else if (c === '"') {
        dodaj('');
        i++;
        while (i < src.length && src[i] !== '"') {
          if (src[i] === '\\') {
            if (src.startsWith('$(', i + 1)) ucieczka = true;
            dodaj(src[i + 1] || '');
            i += 2;
          } else if (!podstawienie()) dodaj(src[i++]);
        }
        i++;
      } else if (podstawienie()) {
        // przeczytane razem z zawartością
      } else if (c === '#' && slowo === null) {
        while (i < src.length && src[i] !== '\n') i++;
      } else if (src.startsWith('<<<', i)) {
        koniecSlowa();
        i += 3;
      } else if (src.startsWith('<<', i)) {
        koniecSlowa();
        const m = /^<<-?[ \t]*([^\s;&|()<>]*)/.exec(src.slice(i));
        heredoki.push(m[1].replace(/['"\\]/g, ''));
        i += m[0].length;
      } else if (c === '\n') {
        koniecKomendy(false);
        i++;
        for (const znacznik of heredoki)
          while (i < src.length) {
            const e = src.indexOf('\n', i),
              koniec = e < 0 ? src.length : e,
              linia = src.slice(i, koniec).replace(/^\t+/, '');
            i = koniec + 1;
            if (linia === znacznik) break;
          }
        heredoki = [];
      } else if (c === ' ' || c === '\t') {
        koniecSlowa();
        i++;
      } else if (c === '>' || (c === '&' && src[i + 1] === '>')) {
        cechy.przekierowanie = true;
        koniecSlowa();
        i += /^(&>>?|>>|>&|>\||>)/.exec(src.slice(i))[0].length;
      } else if (c === '|' && src[i + 1] !== '|') {
        cechy.potok = true;
        koniecKomendy(true);
        i += src[i + 1] === '&' ? 2 : 1;
      } else if (';&|()'.includes(c)) {
        koniecKomendy(false);
        i += c === '|' ? 2 : 1;
      } else {
        dodaj(c);
        i++;
      }
    }
    koniecKomendy(false);
  }
  czytaj('', false);
  return { komendy, cechy };
}

// Wzór z excludedCommands: „adb *” pasuje do samego „adb” i do „adb …”, wzór bez gwiazdki do dokładnej komendy.
function pasuje(wzor, komenda) {
  const re = wzor
    .replace(/[.+?^${}()|[\]\\]/g, '\\$&')
    .replace(/ \*$/, '( .*)?')
    .replace(/(?<!\.)\*/g, '.*');
  return new RegExp(`^${re}$`, 's').test(komenda);
}

function powody(src, wyjatki) {
  const { komendy, cechy } = rozbierz(src);
  const pozaSandboksem = slowa => wyjatki.some(w => pasuje(w, slowa.join(' ')));
  const adb = komendy.filter(k => {
    const od = k.slowa.findIndex(s => !SLOWA_POWLOKI.has(s));
    return k.slowa[od] === 'adb' && pozaSandboksem(k.slowa.slice(od));
  });
  if (!adb.length) return [];
  const inne = komendy
    .filter(k => !k.zagniezdzona && !k.poPotoku && !adb.includes(k) && !pozaSandboksem(k.slowa))
    .map(k => k.slowa.find(s => !/^[A-Za-z_]\w*=/.test(s)))
    .filter(Boolean);
  const out = [];
  if (inne.length) out.push(`inną komendę (${[...new Set(inne)].slice(0, 3).join(', ')})`);
  if (cechy.potok) out.push('potok (|)');
  if (cechy.przekierowanie) out.push('przekierowanie (>, 2>&1)');
  if (cechy.podstawienie) out.push('podstawienie $(…)');
  if (adb.some(k => k.ucieczka)) out.push('\\$(…) w cudzysłowie (też kieruje do sandboksa, choć wykonałby je telefon)');
  return out;
}

function wyjatkiProjektu() {
  try {
    const plik = path.join(process.env.CLAUDE_PROJECT_DIR || '.', '.claude', 'settings.json');
    const { sandbox } = JSON.parse(fs.readFileSync(plik, 'utf8'));
    return (sandbox && sandbox.enabled && sandbox.excludedCommands) || [];
  } catch (e) {
    return []; // bez czytelnych ustawień nie wiadomo, czy jest sandbox: hook milczy
  }
}

let input = '';
process.stdin.on('data', d => (input += d));
process.stdin.on('end', () => {
  let cmd = '';
  try {
    cmd = String(JSON.parse(input).tool_input.command || '');
  } catch (e) {
    process.exit(0);
  }
  const lista = powody(cmd, wyjatkiProjektu());
  if (lista.length)
    process.stdout.write(
      JSON.stringify({
        hookSpecificOutput: {
          hookEventName: 'PreToolUse',
          permissionDecision: 'deny',
          permissionDecisionReason:
            `Zatrzymane przez .claude/hooks/adb-poza-sandboksem.js: komenda z adb zawiera ${lista.join(', ')}, więc cała trafiłaby do sandboksa, w którym adb nie widzi telefonu. ` +
            'Uruchom samo adb w osobnym wywołaniu: `adb …` albo `adb … && adb …`. Łańcuch i filtr wykona telefon: `adb shell "…; … | grep …"`. ' +
            'Wynik tekstowy zapisz do pliku narzędziem Write, a zrzut ekranu zrób przez `adb shell screencap -p /sdcard/z.png && adb pull /sdcard/z.png <plik>`. ' +
            'Dłuższy scenariusz albo $(…): zapisz skrypt narzędziem Write, potem `adb push <skrypt> /data/local/tmp/s.sh` i `adb -s <serial> shell sh /data/local/tmp/s.sh`.',
        },
      }) + '\n'
    );
  process.exit(0);
});
