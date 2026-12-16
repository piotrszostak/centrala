// Testy promptu startu projektu (formularz/prompt.js) na prawdziwym katalogu.
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const FORMULARZ = path.join(__dirname, '..', '..', 'formularz');
const { zbudujPrompt, domyslnyStan, scalZapis, czytajZapis, poziomProjektu } = require(path.join(FORMULARZ, 'prompt.js'));

function wczytajKatalog() {
  const okno = {};
  vm.runInNewContext(fs.readFileSync(path.join(FORMULARZ, 'katalog.js'), 'utf8'), { window: okno });
  return JSON.parse(JSON.stringify(okno.CENTRALA_CATALOG)); // tablice z tego samego świata co assert
}

const katalog = wczytajKatalog();
const praktyki = katalog.practiceGroups.flatMap(g => g.practices);
const PROJEKT = {
  name: 'mapa-mysli', path: '/home/osoba/sandbox/mapa-mysli', isolation: true,
  hadCode: false, hadClaudeMd: false, centralaVersion: 'abc1234',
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
  Object.assign(s.answerNotes, zmiany.answerNotes || {});
  if (zmiany.path) s.settings.path = zmiany.path;
  return s;
}

test('prompt zaczyna się zdaniem o START.md, ma blok z wersją katalogu i koniec', () => {
  const p = zbudujPrompt(katalog, stan(), PROJEKT);
  const linie = p.split('\n');
  assert.strictEqual(linie[0], 'Przeczytaj `.centrala/START.md` i poprowadź mnie według tych wyborów.');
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
  assert.ok(z.includes('- Wersja centrali: abc1234'));
  const bez = zbudujPrompt(katalog, stan(), { ...PROJEKT, isolation: false, hadCode: true });
  assert.ok(bez.includes('- Izolacja: wyłączona (isolation: false)'));
  assert.ok(bez.includes('- Kod w folderze przed startem: tak (hadCode)'));
  assert.ok(zbudujPrompt(katalog, stan(), null).includes('Brak danych projektu'));
});

test('poziom wpływu na komputer z danych projektu', () => {
  const kontener = { ...PROJEKT, isolation: false, level: 'kontener', levelName: 'Kontener' };
  const p = zbudujPrompt(katalog, stan(), kontener);
  assert.ok(p.includes('- Poziom wpływu na komputer: Kontener (level: kontener)'));
  assert.ok(p.includes('- Izolacja: wyłączona (isolation: false)'));
  assert.deepStrictEqual(poziomProjektu(kontener), { id: 'kontener', nazwa: 'Kontener' });
});

test('stare dane projektu bez poziomu: poziom z izolacji', () => {
  assert.strictEqual(poziomProjektu(PROJEKT).id, 'izolacja');
  assert.strictEqual(poziomProjektu({ ...PROJEKT, isolation: false }).id, 'pytania');
  assert.ok(zbudujPrompt(katalog, stan(), PROJEKT).includes('(level: izolacja)'));
  assert.strictEqual(poziomProjektu(null), null);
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

test('dopisek pod odpowiedzią wyboru, słowami użytkownika, także w kilku liniach', () => {
  const p = zbudujPrompt(katalog, stan({
    answers: { explanationStyle: 'short' },
    answerNotes: { explanationStyle: '  krótko, ale przy błędach szerzej ', surface: 'Zed\nna laptopie' },
  }), PROJEKT);
  assert.ok(p.includes('[explanationStyle]: Krótko i konkretnie (short)\n  Dopowiedziane: krótko, ale przy błędach szerzej\n'));
  assert.ok(p.includes('Dopowiedziane: Zed\n    na laptopie'));
  assert.equal((p.match(/Dopowiedziane:/g) || []).length, 2);
});

test('dopisek do ścieżki formularza', () => {
  const p = zbudujPrompt(katalog, stan({ path: 'full', answerNotes: { path: 'pełna, ale praktyki pobieżnie' } }), PROJEKT);
  assert.ok(p.includes('Ścieżka formularza: pełna\n  Dopowiedziane: pełna, ale praktyki pobieżnie\n'));
});

test('pusty albo biały dopisek nic nie dodaje; dopiski obowiązują od pierwszej wiadomości', () => {
  const rozmowa = p => p.slice(p.indexOf('## Jak ze mną rozmawiać'), p.indexOf('## Projekt'));
  const pusty = zbudujPrompt(katalog, stan({ answerNotes: { commits: '   ', path: '' } }), PROJEKT);
  assert.doesNotMatch(pusty, /Dopowiedziane|dopiski/);
  const z = zbudujPrompt(katalog, stan({ answerNotes: { commits: 'commit po każdym pliku' } }), PROJEKT);
  assert.match(rozmowa(z), /dopiski do odpowiedzi \(w „O mnie”\) obowiązują od razu/);
});

// Stały przykład zapisu w przeglądarce sprzed dopisków (format do 2026-12-01).
const STARY_ZAPIS = {
  catalogVersion: null, settings: { path: 'full' },
  answers: { experience: 'scripts', surface: ['terminal'], expectations: 'bez żargonu' },
  practiceModes: { grilling: 'skip' }, groupNotes: { 'safety-net': 'Codeberg' },
};

test('stary zapis z przeglądarki wczytuje się bez zmian, z pustymi dopiskami', () => {
  const zapis = { ...JSON.parse(JSON.stringify(STARY_ZAPIS)), catalogVersion: katalog.version };
  const s = scalZapis(katalog, zapis);
  assert.strictEqual(s.settings.path, 'full');
  assert.strictEqual(s.answers.experience, 'scripts');
  assert.deepStrictEqual(s.answers.surface, ['terminal']);
  assert.strictEqual(s.answers.expectations, 'bez żargonu');
  assert.strictEqual(s.practiceModes.grilling, 'skip');
  assert.strictEqual(s.groupNotes['safety-net'], 'Codeberg');
  assert.ok(Object.values(s.answerNotes).every(n => n === ''));
  assert.ok('path' in s.answerNotes && 'commits' in s.answerNotes);
  assert.doesNotThrow(() => zbudujPrompt(katalog, s, PROJEKT));
});

test('zapis z dopiskami wraca; zły albo z innej wersji katalogu: start od polecanych', () => {
  const zapis = { ...domyslnyStan(katalog), answerNotes: { commits: 'mój dopisek' } };
  assert.strictEqual(scalZapis(katalog, JSON.parse(JSON.stringify(zapis))).answerNotes.commits, 'mój dopisek');
  assert.strictEqual(scalZapis(katalog, { ...zapis, catalogVersion: 'inna' }), null);
  assert.strictEqual(scalZapis(katalog, null), null);
  assert.strictEqual(scalZapis(katalog, { catalogVersion: katalog.version }), null);
});

// Pamięć przeglądarki z interfejsem localStorage (getItem zwraca null dla braku klucza).
function pamiec(wpisy) {
  return { getItem: k => (k in wpisy ? wpisy[k] : null) };
}

test('zapis pod dawnym kluczem „starter-formularz” wczytuje się; nowy klucz ma pierwszeństwo', () => {
  const stary = JSON.stringify({ ...STARY_ZAPIS, catalogVersion: katalog.version });
  assert.strictEqual(czytajZapis(katalog, pamiec({ 'starter-formularz': stary })).answers.experience, 'scripts');
  const nowy = JSON.stringify({ ...domyslnyStan(katalog), answerNotes: { commits: 'nowy' } });
  const s = czytajZapis(katalog, pamiec({ 'starter-formularz': stary, 'centrala-formularz': nowy }));
  assert.strictEqual(s.answerNotes.commits, 'nowy');
  assert.strictEqual(czytajZapis(katalog, pamiec({})), null);
});

test('pominięte pytanie dodatkowe opisane jako nieobowiązkowe, zwykłe jako brak', () => {
  const szybka = zbudujPrompt(katalog, stan({ answers: { explanationStyle: '', surface: [] } }), PROJEKT);
  assert.match(szybka, /\[explanationStyle\]: \(pominięte; pytanie dodatkowe, na ścieżce szybkiej zwinięte\)/);
  assert.match(szybka, /\[surface\]: \(pominięte; pytanie dodatkowe, na ścieżce szybkiej zwinięte\)/);
  assert.match(szybka, /\[experience\]: \(brak odpowiedzi\)/);
  const pelna = zbudujPrompt(katalog, stan({ path: 'full', answers: { surface: [] } }), PROJEKT);
  assert.match(pelna, /\[surface\]: \(pominięte; pytanie dodatkowe\)/);
});

test('zasada o drobiazgach technicznych w rozmowie najwyżej raz', () => {
  const rozmowa = s => {
    const p = zbudujPrompt(katalog, s, PROJEKT);
    return p.slice(p.indexOf('## Jak ze mną rozmawiać'), p.indexOf('## Projekt'));
  };
  for (const checkIns of ['product', 'irreversible', 'often', '']) {
    for (const understanding of ['result', 'learn', '']) {
      const r = rozmowa(stan({ answers: { checkIns, understanding } }));
      const ile = (r.match(/rozstrzygasz sam/g) || []).length;
      assert.ok(ile <= 1, `${checkIns}/${understanding}: ${ile}`);
      if (understanding === 'result' || checkIns !== 'often' && checkIns !== '') assert.strictEqual(ile, 1, `${checkIns}/${understanding}`);
    }
  }
});

test('bez formularza: krótki prompt z danymi projektu, pytania na czacie', () => {
  const { zbudujPromptCzatu } = require(path.join(FORMULARZ, 'prompt.js'));
  const p = zbudujPromptCzatu(katalog, PROJEKT);
  assert.match(p, /^Przeczytaj `\.centrala\/START\.md`/);
  assert.match(p, /„Bez formularza”/);
  assert.ok(p.includes(`=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`));
  assert.ok(p.includes('Ścieżka formularza: bez formularza (pytania na czacie)'));
  assert.ok(p.includes('mapa-mysli'));
  assert.ok(p.trimEnd().endsWith('=== KONIEC WYBORÓW ==='));
  assert.ok(!p.includes('## Praktyki') && !p.includes('## O mnie'), 'wybory zbiera agent na czacie');
});
