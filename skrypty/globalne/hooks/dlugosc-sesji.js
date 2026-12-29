// Przypomnienia o długiej rozmowie. Nie zatrzymują pracy agenta; przy każdym błędzie hook milczy.
// Stop: gdy kontekst przekroczy 150 tys. tokenów (i potem co 50 tys.), komunikat dla użytkownika.
// PostToolBatch i UserPromptSubmit: raz po przekroczeniu 200 tys. komunikat dla agenta, także w środku tury.
// Wgrywa go ./wgraj-ogolne do ~/.claude/hooks/ i wpisuje w ~/.claude/settings.json.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

const PROG = 150000;
const KROK = 50000;
const PROG_AGENTA = 200000;
const KONIEC_ZAPISU = 256 * 1024;

function kontekst(usage) {
  return ['input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'].reduce((s, k) => s + (usage[k] || 0), 0);
}

// Kontekst na końcu poprzedniej tury i kontekst ostatniej odpowiedzi w ogóle.
// Koniec tury to wpis Claude Code po hookach Stop. Wpisy „user” się nie nadają: w środku tury ma je też
// treść wczytanego skilla i przeglądu kodu.
function przedIPo(zapis) {
  let przed = 0,
    teraz = 0;
  for (const linia of zapis.split('\n')) {
    let wpis;
    try {
      wpis = JSON.parse(linia);
    } catch {
      continue;
    }
    if (wpis.type === 'system' && wpis.subtype === 'stop_hook_summary') przed = teraz;
    const usage = wpis.type === 'assistant' && wpis.message && wpis.message.usage;
    if (usage) teraz = kontekst(usage);
  }
  return [przed, teraz];
}

const przedzial = k => (k < PROG ? -1 : Math.floor((k - PROG) / KROK));

function komunikat(wejscie) {
  if (wejscie.stop_hook_active || !wejscie.transcript_path) return null;
  const [przed, teraz] = przedIPo(fs.readFileSync(wejscie.transcript_path, 'utf8'));
  if (przedzial(teraz) <= przedzial(przed)) return null;
  return (
    `Rozmowa ma już ${Math.round(teraz / 1000)} tys. tokenów kontekstu, więc każdy krok kosztuje kilka razy więcej niż na początku. ` +
    'Gdy zadanie jest zacommitowane i jest HANDOVER.md, zacznij nową sesję i napisz w niej „dalej”.'
  );
}

// Kontekst ostatniej odpowiedzi głównej rozmowy. Hook działa po każdej grupie narzędzi, a zapis bywa
// kilkudziesięciomegabajtowy, więc czyta koniec pliku i cofa się dalej tylko, gdy nie ma tam odpowiedzi.
function ostatniKontekst(sciezka) {
  const plik = fs.openSync(sciezka, 'r');
  try {
    const rozmiar = fs.fstatSync(plik).size;
    for (let ile = KONIEC_ZAPISU; ; ile *= 8) {
      const dlugosc = Math.min(ile, rozmiar);
      const bufor = Buffer.alloc(dlugosc);
      fs.readSync(plik, bufor, 0, dlugosc, rozmiar - dlugosc);
      const linie = bufor.toString('utf8').split('\n');
      for (let i = linie.length - 1; i >= 0; i--) {
        let wpis;
        try {
          wpis = JSON.parse(linie[i]);
        } catch {
          continue;
        }
        const usage = wpis && wpis.type === 'assistant' && !wpis.isSidechain && wpis.message && wpis.message.usage;
        // Odpowiedź z błędem API ma same zera i nic nie mówi o długości rozmowy.
        if (usage && kontekst(usage) > 0) return kontekst(usage);
      }
      if (dlugosc === rozmiar) return 0;
    }
  } finally {
    fs.closeSync(plik);
  }
}

// Znacznik „już powiedziane” leży w folderze tymczasowym. Skrócenie rozmowy (kompaktowanie) go kasuje.
function komunikatAgenta(wejscie) {
  if (wejscie.agent_id || !wejscie.transcript_path || !/^[\w-]+$/.test(wejscie.session_id || '')) return null;
  const teraz = ostatniKontekst(wejscie.transcript_path);
  const znacznik = path.join(os.tmpdir(), `claude-dlugosc-sesji-${wejscie.session_id}`);
  if (teraz < PROG_AGENTA) {
    if (teraz > 0) fs.rmSync(znacznik, { force: true });
    return null;
  }
  // „wx” nie nadpisuje: gdy znacznik już jest, zgłasza błąd i hook milczy.
  fs.writeFileSync(znacznik, '', { flag: 'wx' });
  return (
    `Rozmowa ma już ${Math.round(teraz / 1000)} tys. tokenów kontekstu. Zasada użytkownika na rozmowy powyżej ` +
    `${PROG_AGENTA / 1000} tys.: bieżący krok kończy się sprawdzeniem i commitem, potem powstaje HANDOVER.md ` +
    'skillem `przekazanie`, a następny krok zaczyna się dopiero w nowej sesji, którą agent poleca użytkownikowi („dalej”).'
  );
}

try {
  const wejscie = JSON.parse(fs.readFileSync(0, 'utf8'));
  const zdarzenie = wejscie.hook_event_name;
  if (zdarzenie === 'PostToolBatch' || zdarzenie === 'UserPromptSubmit') {
    const tekst = komunikatAgenta(wejscie);
    if (tekst) {
      process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: zdarzenie, additionalContext: tekst } }) + '\n');
    }
  } else {
    const tekst = komunikat(wejscie);
    if (tekst) process.stdout.write(JSON.stringify({ systemMessage: tekst }) + '\n');
  }
} catch {
  // Przypomnienie jest dodatkiem: błąd nie może przeszkodzić w pracy.
}
