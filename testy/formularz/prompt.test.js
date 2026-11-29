// Testy promptu startu projektu (formularz/prompt.js) na prawdziwym katalogu.
// Uruchom: node --test testy/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const FORMULARZ = path.join(__dirname, '..', '..', 'formularz');
const { zbudujPrompt, domyslnyStan } = require(path.join(FORMULARZ, 'prompt.js'));

function wczytajKatalog() {
  const okno = {};
  vm.runInNewContext(fs.readFileSync(path.join(FORMULARZ, 'katalog.js'), 'utf8'), { window: okno });
  return JSON.parse(JSON.stringify(okno.STARTER_CATALOG)); // tablice z tego samego świata co assert
}

const katalog = wczytajKatalog();
const praktyki = katalog.practiceGroups.flatMap(g => g.practices);
const PROJEKT = {
  name: 'mapa-mysli', path: '/home/osoba/sandbox/mapa-mysli', isolation: true,
  hadCode: false, hadClaudeMd: false, starterVersion: 'abc1234',
};

// Linie listy pod nagłówkiem „### <etykieta> (<id>)” aż do następnego nagłówka.
function praktykiWTrybie(prompt, tryb) {
  const linie = prompt.split('\n');
  const start = linie.findIndex(l => l.startsWith('### ') && l.endsWith(`(${tryb})`));
  assert.notStrictEqual(start, -1, `brak sekcji trybu ${tryb}`);
  const wynik = [];
  for (const l of linie.slice(start + 1)) {
    if (!l.startsWith('- ')) break;
    const id = l.match(/\[([^\]]+)\]/);
    if (id) wynik.push(id[1]);
  }
  return wynik;
}

function stan(zmiany = {}) {
  const s = domyslnyStan(katalog);
  Object.assign(s.answers, zmiany.answers || {});
  Object.assign(s.practiceModes, zmiany.practiceModes || {});
  Object.assign(s.groupNotes, zmiany.groupNotes || {});
  if (zmiany.path) s.settings.path = zmiany.path;
  return s;
}

test('prompt zaczyna się zdaniem o START.md, ma blok z wersją katalogu i koniec', () => {
  const p = zbudujPrompt(katalog, stan(), PROJEKT);
  const linie = p.split('\n');
  assert.strictEqual(linie[0], 'Przeczytaj `.starter/START.md` i poprowadź mnie według tych wyborów.');
  assert.ok(p.includes(`=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`));
  assert.strictEqual(linie.at(-1), '=== KONIEC WYBORÓW ===');
  assert.ok(p.includes('Ścieżka formularza: szybka'));
});

test('domyślnie każda praktyka raz, w polecanym trybie', () => {
  const p = zbudujPrompt(katalog, stan(), PROJEKT);
  const wszystkie = katalog.modes.flatMap(m => praktykiWTrybie(p, m.id));
  assert.deepStrictEqual([...wszystkie].sort(), praktyki.map(x => x.id).sort());
  for (const m of katalog.modes) {
    assert.deepStrictEqual(praktykiWTrybie(p, m.id), praktyki.filter(x => x.recommended === m.id).map(x => x.id));
  }
  assert.ok(!p.includes('zmienione'));
});

test('zmieniony tryb trafia do właściwej sekcji z polecanym obok', () => {
  const p = zbudujPrompt(katalog, stan({ practiceModes: { grilling: 'skip', handoff: 'always' }, path: 'full' }), PROJEKT);
  assert.ok(praktykiWTrybie(p, 'skip').includes('grilling'));
  assert.ok(praktykiWTrybie(p, 'always').includes('handoff'));
  assert.ok(p.includes('[grilling] (zmienione, polecane: Zawsze)'));
  assert.ok(p.includes('Ścieżka formularza: pełna'));
});

test('dane projektu i stan izolacji', () => {
  const z = zbudujPrompt(katalog, stan(), PROJEKT);
  assert.ok(z.includes('- Nazwa: mapa-mysli'));
  assert.ok(z.includes('- Folder: /home/osoba/sandbox/mapa-mysli'));
  assert.ok(z.includes('- Izolacja: włączona (isolation: true)'));
  assert.ok(z.includes('- Kod w folderze przed startem: nie (hadCode)'));
  assert.ok(z.includes('- Wersja startera: abc1234'));
  const bez = zbudujPrompt(katalog, stan(), { ...PROJEKT, isolation: false, hadCode: true });
  assert.ok(bez.includes('- Izolacja: wyłączona (isolation: false)'));
  assert.ok(bez.includes('- Kod w folderze przed startem: tak (hadCode)'));
  assert.ok(zbudujPrompt(katalog, stan(), null).includes('Brak danych projektu'));
});

test('odpowiedzi profilu z id pytania i wartością, pominięte jako brak', () => {
  const p = zbudujPrompt(katalog, stan({ answers: { experience: 'none', surface: ['terminal', 'vscode'] } }), PROJEKT);
  assert.match(p, /\[experience\]: Praktycznie żadne \(none\)/);
  assert.match(p, /\[understanding\]: \(brak odpowiedzi\)/);
  assert.match(p, /\[commits\]: Agent sam, po każdym sprawdzonym kroku \(agent\)/);
  assert.match(p, /\[surface\]: W terminalu \(terminal\), W VS Code \(vscode\)/);
  for (const q of katalog.profileQuestions) assert.ok(p.includes(`[${q.id}]`), q.id);
});

test('linie o rozmowie wynikają z profilu', () => {
  const rozmowa = s => {
    const p = zbudujPrompt(katalog, s, PROJEKT);
    return p.slice(p.indexOf('## Jak ze mną rozmawiać'), p.indexOf('## Projekt'));
  };
  assert.match(rozmowa(stan()), /po każdym sprawdzonym kroku robisz commit sam/);
  assert.match(rozmowa(stan({ answers: { commits: 'ask' } })), /przed każdym commitem pytasz/);
  assert.match(rozmowa(stan({ answers: { commits: 'none' } })), /nie robisz ich/);
  assert.match(rozmowa(stan()), /kartą decyzji \(AskUserQuestion/);
  assert.match(rozmowa(stan({ answers: { checkIns: 'irreversible' } })), /tylko o rzeczy nieodwracalne/);
  assert.match(rozmowa(stan({ practiceModes: { 'decision-cards': 'skip' } })), /ponumerowanym pytaniem/);
  assert.match(rozmowa(stan({ answers: { understanding: 'learn' } })), /tłumaczysz, jak działa/);
  assert.match(rozmowa(stan({ answers: { explanationStyle: 'example' } })), /na przykładzie z tego projektu/);
  assert.doesNotMatch(rozmowa(stan()), /oczekiwania/);
  assert.match(rozmowa(stan({ answers: { expectations: 'nie pokazuj kodu' } })), /oczekiwania \(niżej\) obowiązują od razu/);
});

test('oczekiwania i uwagi słowami użytkownika, także w kilku liniach', () => {
  const p = zbudujPrompt(katalog, stan({
    answers: { expectations: 'Nie pokazuj mi kodu.\nZawsze mów, ile to potrwa.' },
    groupNotes: { 'safety-net': 'Kopia na Codebergu' },
  }), PROJEKT);
  assert.ok(p.includes('## Oczekiwania (moimi słowami) [expectations]\nNie pokazuj mi kodu.\n  Zawsze mów, ile to potrwa.'));
  assert.ok(p.includes('- Siatka bezpieczeństwa [safety-net]: Kopia na Codebergu'));
  const pusty = zbudujPrompt(katalog, stan(), PROJEKT);
  assert.ok(pusty.includes('## Uwagi do sekcji (moimi słowami)\n- (brak)'));
  assert.ok(pusty.includes('[expectations]\n(brak odpowiedzi)'));
});

test('stan bez trybu praktyki (starsza wersja) przyjmuje polecany', () => {
  const s = stan();
  delete s.practiceModes.grilling;
  assert.ok(praktykiWTrybie(zbudujPrompt(katalog, s, PROJEKT), 'always').includes('grilling'));
});
