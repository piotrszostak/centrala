// Hook Stop: gdy kontekst rozmowy przekroczy 150 tys. tokenów (i potem co 50 tys.), pokazuje użytkownikowi
// przypomnienie o nowej sesji po skończonym zadaniu. Nie zatrzymuje pracy agenta; przy każdym błędzie milczy.
// Wgrywa go ./wgraj-ogolne do ~/.claude/hooks/ i wpisuje w ~/.claude/settings.json.
'use strict';
const fs = require('fs');

const PROG = 150000;
const KROK = 50000;

function kontekst(usage) {
  return ['input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'].reduce((s, k) => s + (usage[k] || 0), 0);
}

function czyProsbaUzytkownika(wpis) {
  const tresc = wpis.message && wpis.message.content;
  if (typeof tresc === 'string') return true;
  return Array.isArray(tresc) && !tresc.some(c => c && c.type === 'tool_result');
}

// Kontekst ostatniej odpowiedzi przed ostatnią prośbą użytkownika i kontekst ostatniej odpowiedzi w ogóle.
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
    if (wpis.type === 'user' && czyProsbaUzytkownika(wpis)) przed = teraz;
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

try {
  const tekst = komunikat(JSON.parse(fs.readFileSync(0, 'utf8')));
  if (tekst) process.stdout.write(JSON.stringify({ systemMessage: tekst }) + '\n');
} catch {
  // Przypomnienie jest dodatkiem: błąd nie może przeszkodzić w pracy.
}
