// Testy logiki startu projektu (formularz/prompt.js) na prawdziwym katalogu.
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const FORMULARZ = path.join(__dirname, '..', '..', 'formularz');
const { wywiad } = require(path.join(FORMULARZ, 'prompt.js'));

function wczytajKatalog() {
  const okno = {};
  vm.runInNewContext(fs.readFileSync(path.join(FORMULARZ, 'katalog.js'), 'utf8'), { window: okno });
  return JSON.parse(JSON.stringify(okno.CENTRALA_CATALOG)); // tablice z tego samego świata co assert
}

const katalog = wczytajKatalog();
const W = wywiad(katalog);
const pytania = katalog.chapters.flatMap(r => r.questions);
const praktyki = katalog.practiceGroups.flatMap(g => g.practices);
const praktyka = id => praktyki.find(p => p.id === id);
const PROJEKT = {
  name: 'mapa-mysli', path: '/home/osoba/sandbox/mapa-mysli', isolation: true,
  hadCode: false, hadClaudeMd: false, centralaVersion: 'abc1234',
};
const KONTENER = { ...PROJEKT, isolation: false, level: 'kontener', levelName: 'Kontener' };
// Odpowiedź na każde pytanie wpisana wprost: edytor może zmienić polecane w katalogu.
const ODPOWIEDZI = {
  idea: 'Mapa myśli', firstVersion: 'Jedna mapa', audience: 'me', materials: ['none'],
  platform: ['web'], offline: 'yes', phone: 'android',
  storage: 'device', sync: 'no', sensitive: 'no',
  look: 'given', theme: 'both', uiLanguage: 'pl',
  tech: 'cards', tools: 'system', publish: 'local',
  talk: 'result', checkIns: 'product', commits: 'agent', expectations: '',
};

function stan(zmiany = {}) {
  return { ...W.domyslnyStan(), ...zmiany, answers: { ...ODPOWIEDZI, ...zmiany.answers } };
}

// Od nagłówka „## …” do następnego takiego nagłówka.
function czesc(prompt, naglowek) {
  const start = prompt.indexOf(`\n## ${naglowek}`);
  assert.notStrictEqual(start, -1, `brak części ${naglowek}`);
  const koniec = prompt.indexOf('\n## ', start + 1);
  return prompt.slice(start, koniec === -1 ? undefined : koniec);
}

const rozmowa = s => czesc(W.zbudujPrompt(s, PROJEKT), 'Jak ze mną rozmawiać');

// Odpowiedź pytania w prompcie: tekst po „[id]: ” z wciętymi liniami pod spodem.
function odpowiedz(prompt, id) {
  const linie = prompt.split('\n');
  const i = linie.findIndex(l => l.startsWith('- ') && l.includes(` [${id}]: `));
  assert.notStrictEqual(i, -1, `brak pytania ${id}`);
  const dalsze = linie.slice(i + 1);
  const koniec = dalsze.findIndex(l => !l.startsWith('  '));
  return [linie[i].split(`[${id}]: `)[1], ...dalsze.slice(0, koniec)].join('\n');
}

// Linie listy pod nagłówkiem „### <etykieta> (<tryb>)” aż do następnego nagłówka: { id: cała linia }.
function praktykiWTrybie(prompt, tryb) {
  const linie = prompt.split('\n');
  const start = linie.findIndex(l => l.startsWith('### ') && l.endsWith(`(${tryb})`));
  assert.notStrictEqual(start, -1, `brak sekcji trybu ${tryb}`);
  const wynik = {};
  for (const l of linie.slice(start + 1)) {
    if (!l.startsWith('- ')) break;
    const id = l.match(/\[([^\]]+)\]/);
    if (id) wynik[id[1]] = l;
  }
  return wynik;
}

// --- blok ---

test('prompt zaczyna się zdaniem o START.md, ma blok z wersją katalogu i koniec', () => {
  const linie = W.zbudujPrompt(stan(), PROJEKT).split('\n');
  assert.strictEqual(linie[0], 'Przeczytaj `.centrala/START.md` i poprowadź mnie według tych wyborów.');
  assert.ok(linie.includes(`=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`));
  assert.strictEqual(linie.at(-1), '=== KONIEC WYBORÓW ===');
});

test('każde pytanie jest w prompcie raz, z etykietą i wartością odpowiedzi', () => {
  const p = W.zbudujPrompt(stan({ answers: { materials: ['mockups', 'data'] } }), PROJEKT);
  for (const q of pytania) assert.strictEqual(p.split(` [${q.id}]: `).length, 2, q.id);
  assert.match(odpowiedz(p, 'commits'), /^Claude, po każdym sprawdzonym kroku \(agent\)$/);
  assert.match(odpowiedz(p, 'materials'), /\(mockups\), .*\(data\)$/);
  assert.strictEqual(odpowiedz(p, 'expectations'), '(nic)');
  assert.ok(!czesc(p, 'Aplikacja').includes('[talk]') && czesc(p, 'Współpraca').includes('[talk]'));
});

test('prompt bez żadnej zmiany też powstaje, a brak odpowiedzi jest nazwany', () => {
  const p = W.zbudujPrompt(W.domyslnyStan(), PROJEKT);
  assert.strictEqual(odpowiedz(p, 'idea'), '(brak odpowiedzi)');
  assert.strictEqual(odpowiedz(p, 'materials'), '(brak odpowiedzi)');
});

// --- praktyki ---

test('domyślnie każda praktyka dokładnie raz, w polecanym trybie albo w trybie z odpowiedzi', () => {
  const s = W.domyslnyStan();
  const p = W.zbudujPrompt(s, PROJEKT);
  const z = W.zOdpowiedzi(s);
  const wszystkie = [];
  for (const m of katalog.modes) {
    const wTrybie = Object.keys(praktykiWTrybie(p, m.id));
    assert.deepStrictEqual(wTrybie, praktyki.filter(x => (z[x.id] ? z[x.id].tryb : x.recommended) === m.id).map(x => x.id));
    wszystkie.push(...wTrybie);
  }
  assert.deepStrictEqual(wszystkie.sort(), praktyki.map(x => x.id).sort());
  assert.ok(!p.includes('zmienione przeze mnie'));
});

test('ręczna zmiana wygrywa z odpowiedzią, a odpowiedź z polecanym; prompt mówi, skąd tryb', () => {
  const zOdpowiedzi = W.zbudujPrompt(stan({ answers: { look: 'simple' } }), PROJEKT);
  assert.match(praktykiWTrybie(zOdpowiedzi, 'skip').sketch, /\(z odpowiedzi: look\)$/);
  const reczne = W.zbudujPrompt(stan({ answers: { look: 'simple' }, practiceModes: { sketch: 'always' } }), PROJEKT);
  assert.match(praktykiWTrybie(reczne, 'always').sketch, /\(zmienione przeze mnie\)$/);
  assert.ok(!praktykiWTrybie(reczne, 'skip').sketch);
  const polecane = W.zbudujPrompt(stan(), PROJEKT);
  assert.match(praktykiWTrybie(polecane, praktyka('sketch').recommended).sketch, /\[sketch\]$/);

  assert.strictEqual(W.tryb(praktyka('sketch'), stan()).zrodlo, 'polecane');
  const t = W.tryb(praktyka('sketch'), stan({ answers: { look: 'simple' } }));
  assert.deepStrictEqual([t.tryb, t.zrodlo, t.pytanie.id], ['skip', 'odpowiedz', 'look']);
});

test('zasady z odpowiedzi: każda praktyka istnieje w katalogu, tryb też', () => {
  const tryby = katalog.modes.map(m => m.id);
  const uzyte = new Set();
  for (const q of pytania.filter(x => x.type !== 'text')) {
    for (const o of q.options) {
      const s = stan({ answers: { [q.id]: q.type === 'multi' ? [o.value] : o.value } });
      for (const [id, z] of Object.entries(W.zOdpowiedzi(s))) {
        uzyte.add(id);
        assert.ok(praktyka(id), `${q.id}=${o.value}: nieznana praktyka ${id}`);
        assert.ok(tryby.includes(z.tryb), id);
        assert.ok(pytania.some(x => x.id === z.pytanie), z.pytanie);
      }
    }
  }
  assert.ok(uzyte.size >= 10, [...uzyte].join(', '));
});

test('zasady z odpowiedzi: wybór przy pytaniu ustawia właściwą praktykę', () => {
  const przypadki = [
    ['look', 'sketch', 'sketch', 'always'], ['look', 'mockups', 'drawing-board', 'always'],
    ['look', 'given', 'drawing-board', 'skip'], ['look', 'simple', 'prototype', 'skip'],
    ['phone', 'android-usb', 'on-phone', 'always'], ['phone', 'none', 'on-phone', 'skip'],
    ['storage', 'none', 'user-data', 'skip'],
    ['publish', 'public', 'remote-backup', 'skip'], ['publish', 'private', 'remote-backup', 'always'],
    ['talk', 'learn', 'learning-mode', 'always'], ['talk', 'code', 'learning-mode', 'skip'],
    ['checkIns', 'irreversible', 'grilling', 'propose'], ['checkIns', 'irreversible', 'plain-plan', 'propose'],
    ['platform', ['linux'], 'on-phone', 'skip'], ['platform', ['terminal'], 'css-ui', 'skip'],
  ];
  for (const [q, wartosc, id, tryb] of przypadki) {
    const t = W.tryb(praktyka(id), stan({ answers: { [q]: wartosc } }));
    assert.deepStrictEqual([t.tryb, t.zrodlo, t.pytanie && t.pytanie.id], [tryb, 'odpowiedz', q], `${q}=${wartosc} → ${id}`);
  }
});

test('odpowiedź na pominięte pytanie nie włącza praktyki', () => {
  const s = stan({ answers: { platform: ['terminal'], look: 'sketch', phone: 'android-usb' } });
  assert.strictEqual(W.tryb(praktyka('sketch'), s).tryb, 'skip');
  assert.strictEqual(W.tryb(praktyka('on-phone'), s).tryb, 'skip');
});

// --- pominięte pytania, braki, postęp ---

test('pytanie bez sensu przy danych odpowiedziach jest w prompcie z powodem i nie jest brakiem', () => {
  const przypadki = [
    [{ platform: ['terminal'], phone: '' }, PROJEKT, 'phone', /nie działa na telefonie/],
    [{ platform: ['linux'], phone: '' }, PROJEKT, 'phone', /nie działa na telefonie/],
    [{ platform: ['terminal'], look: '' }, PROJEKT, 'look', /nie ma ekranu/],
    [{ platform: ['terminal'], theme: '' }, PROJEKT, 'theme', /nie ma ekranu/],
    [{ storage: 'none', sync: '' }, PROJEKT, 'sync', /niczego nie zapisuje/],
    [{ tools: '' }, KONTENER, 'tools', /Kontener/],
  ];
  for (const [answers, projekt, id, powod] of przypadki) {
    const s = stan({ answers });
    assert.match(W.powodPominiecia(id, s, projekt), powod);
    assert.strictEqual(odpowiedz(W.zbudujPrompt(s, projekt), id), `(nie dotyczy: ${W.powodPominiecia(id, s, projekt)})`);
    assert.ok(!W.braki(s, projekt).some(q => q.id === id), id);
  }
});

test('pytania zostają, gdy mają sens', () => {
  for (const platform of [[], ['web'], ['android', 'terminal']]) {
    assert.strictEqual(W.powodPominiecia('phone', stan({ answers: { platform } }), PROJEKT), null);
  }
  assert.strictEqual(W.powodPominiecia('look', stan({ answers: { platform: ['terminal', 'linux'] } }), PROJEKT), null);
  assert.strictEqual(W.powodPominiecia('sync', stan(), PROJEKT), null);
  assert.strictEqual(W.powodPominiecia('tools', stan(), PROJEKT), null);
  assert.strictEqual(W.powodPominiecia('tools', stan(), null), null);
});

test('braki i postęp: liczą się tylko obowiązkowe i niepominięte', () => {
  const obowiazkowe = pytania.filter(q => !q.optional).length;
  assert.ok(obowiazkowe < pytania.length, 'katalog ma pytanie nieobowiązkowe');
  assert.deepStrictEqual(W.braki(stan(), PROJEKT), []);
  assert.deepStrictEqual(W.postep(stan(), PROJEKT), { razem: obowiazkowe, gotowe: obowiazkowe });
  const s = stan({ answers: { idea: '  ', materials: [], phone: '', expectations: '' } });
  assert.deepStrictEqual(W.braki(s, PROJEKT).map(q => q.id), ['idea', 'materials', 'phone']);
  assert.deepStrictEqual(W.postep(s, PROJEKT), { razem: obowiazkowe, gotowe: obowiazkowe - 3 });
  s.answers.platform = ['terminal']; // odpadają phone, look i theme
  assert.deepStrictEqual(W.postep(s, PROJEKT), { razem: obowiazkowe - 3, gotowe: obowiazkowe - 5 });
});

// --- słowa użytkownika ---

test('dopisek i teksty w kilku liniach są wcięte pod swoim pytaniem', () => {
  const p = W.zbudujPrompt(stan({
    answers: { idea: 'Mapa myśli.  \nDo planowania.', expectations: 'Nie pokazuj kodu.\r\nMów, ile to potrwa.' },
    notes: { phone: '  Brave\nna Pixelu ' },
    rulesNote: 'Kopia na Codebergu\nraz w tygodniu',
  }), PROJEKT);
  assert.strictEqual(odpowiedz(p, 'idea'), 'Mapa myśli.\n  Do planowania.');
  assert.strictEqual(odpowiedz(p, 'expectations'), 'Nie pokazuj kodu.\n  Mów, ile to potrwa.');
  assert.match(odpowiedz(p, 'phone'), /\(android\)\n {2}Dopowiedziane: Brave\n {4}na Pixelu$/);
  assert.ok(p.includes('## Uwagi do zasad (moimi słowami)\nKopia na Codebergu\n  raz w tygodniu\n'));
  assert.match(rozmowa(stan()), /„Dopowiedziane”.*obowiązują od razu/);
});

test('pusty dopisek nic nie dodaje, a dopisek pominiętego pytania nie trafia do promptu', () => {
  const p = W.zbudujPrompt(stan({ answers: { platform: ['terminal'] }, notes: { commits: '   ', phone: 'Brave' } }), PROJEKT);
  assert.ok(!p.includes('Dopowiedziane:') && !p.includes('Brave'));
  assert.ok(p.includes('## Uwagi do zasad (moimi słowami)\n- (brak)'));
});

test('dopisek bez wybranej odpowiedzi zostaje obok braku', () => {
  const p = W.zbudujPrompt(stan({ answers: { audience: '' }, notes: { audience: 'jeszcze nie wiem' } }), PROJEKT);
  assert.strictEqual(odpowiedz(p, 'audience'), '(brak odpowiedzi)\n  Dopowiedziane: jeszcze nie wiem');
});

// --- rozmowa i założenia ---

test('linie o rozmowie wynikają z odpowiedzi', () => {
  const przy = answers => rozmowa(stan({ answers }));
  assert.match(przy({ talk: 'result' }), /Bez żargonu.*na przykładzie z tego projektu.*tylko na prośbę/);
  assert.match(przy({ talk: 'learn' }), /tłumaczysz, jak działa to, co powstaje/);
  assert.match(przy({ talk: 'code' }), /Pokazujesz kod/);
  assert.match(przy({ checkIns: 'product' }), /przy każdej decyzji o wyglądzie i działaniu/);
  assert.match(przy({ checkIns: 'irreversible' }), /tylko o rzeczy nieodwracalne/);
  assert.match(przy({ checkIns: 'often' }), /przy każdym większym kroku/);
  assert.match(przy({ commits: 'agent' }), /po każdym sprawdzonym kroku robisz commit sam/);
  assert.match(przy({ commits: 'ask' }), /przed każdym commitem pytasz/);
  assert.match(przy({ commits: 'none' }), /nie robisz ich/);
  assert.match(przy({ commits: '' }), /zapytaj mnie, kto je robi/);
});

test('pytania kartą, a przy pominiętych kartach decyzji numerowane w tekście', () => {
  for (const checkIns of ['product', 'irreversible', 'often']) {
    const z = tryb => rozmowa(stan({ answers: { checkIns }, practiceModes: { 'decision-cards': tryb } }));
    assert.match(z('always'), /kartą decyzji \(AskUserQuestion/);
    assert.match(z('skip'), /ponumerowanym pytaniem/);
    assert.doesNotMatch(z('skip'), /AskUserQuestion/);
  }
});

test('zasada o drobiazgach technicznych w rozmowie najwyżej raz', () => {
  for (const checkIns of ['product', 'irreversible', 'often', '']) {
    for (const talk of ['result', 'learn', 'code', '']) {
      const ile = rozmowa(stan({ answers: { checkIns, talk } })).split('rozstrzygasz sam').length - 1;
      assert.strictEqual(ile, checkIns === 'often' ? 0 : 1, `${checkIns}/${talk}`);
    }
  }
});

test('założenia zależą od odpowiedzi i są w prompcie', () => {
  const z = answers => W.zalozenia(stan({ answers })).join('\n');
  const minimum = { publish: 'local', platform: ['linux'], storage: 'server' };
  assert.strictEqual(W.zalozenia(stan({ answers: minimum })).length, 2);
  assert.match(z({ ...minimum, publish: 'public' }), /licencję MIT/);
  assert.match(z({ ...minimum, platform: ['web'], offline: 'yes' }), /dodać do ekranu telefonu/);
  assert.doesNotMatch(z({ ...minimum, platform: ['web'], offline: 'no' }), /dodać do ekranu telefonu/);
  for (const storage of ['device', 'file']) assert.match(z({ ...minimum, storage }), /wczyta stare dane/);
  const p = W.zbudujPrompt(stan(), PROJEKT);
  for (const zdanie of W.zalozenia(stan())) assert.ok(czesc(p, 'Przyjęte bez pytania').includes(`- ${zdanie}`));
});

// --- projekt ---

test('dane projektu i stan izolacji', () => {
  const z = W.zbudujPrompt(stan(), PROJEKT);
  assert.ok(z.includes('- Nazwa: mapa-mysli'));
  assert.ok(z.includes('- Folder: /home/osoba/sandbox/mapa-mysli'));
  assert.ok(z.includes('- Izolacja: włączona (isolation: true)'));
  assert.ok(z.includes('- Kod w folderze przed startem: nie (hadCode)'));
  assert.ok(z.includes('- Wersja centrali: abc1234'));
  const bez = W.zbudujPrompt(stan(), { ...PROJEKT, isolation: false, hadCode: true });
  assert.ok(bez.includes('- Izolacja: wyłączona (isolation: false)'));
  assert.ok(bez.includes('- Kod w folderze przed startem: tak (hadCode)'));
  assert.ok(W.zbudujPrompt(stan(), null).includes('Brak danych projektu'));
});

test('poziom wpływu na komputer z danych projektu; stare dane bez poziomu: z izolacji', () => {
  const p = W.zbudujPrompt(stan(), KONTENER);
  assert.ok(p.includes('- Poziom wpływu na komputer: Kontener (level: kontener)'));
  assert.ok(p.includes('- Izolacja: wyłączona (isolation: false)'));
  assert.deepStrictEqual(W.poziom(KONTENER), { id: 'kontener', nazwa: 'Kontener' });
  assert.deepStrictEqual(W.poziom({ ...PROJEKT, level: 'swobodnie' }), { id: 'swobodnie', nazwa: 'Swobodnie' });
  assert.strictEqual(W.poziom(PROJEKT).id, 'izolacja');
  assert.strictEqual(W.poziom({ ...PROJEKT, isolation: false }).id, 'pytania');
  assert.ok(W.zbudujPrompt(stan(), PROJEKT).includes('(level: izolacja)'));
  assert.strictEqual(W.poziom(null).id, 'izolacja', 'podgląd w centrali pokazuje polecany poziom');
});

test('odpowiedzi na czacie: krótki prompt z danymi projektu, bez wyborów', () => {
  const p = W.zbudujPromptCzatu(PROJEKT);
  assert.match(p, /^Przeczytaj `\.centrala\/START\.md`/);
  assert.match(p, /„Bez formularza”/);
  assert.ok(p.includes(`=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`));
  assert.ok(p.includes('Ścieżka formularza: bez formularza (pytania na czacie)'));
  assert.ok(p.includes('mapa-mysli'));
  assert.ok(p.endsWith('=== KONIEC WYBORÓW ==='));
  assert.ok(!p.includes('## Praktyki') && !p.includes('## Aplikacja'), 'wybory zbiera agent na czacie');
});

// --- polecane zmienione w edytorze: opcja bez powodu ---

test('polecana opcja bez powodu: bez zdania „Polecane, bo …”, reszta działa', () => {
  const zmieniony = structuredClone(katalog);
  const q = zmieniony.chapters.flatMap(r => r.questions).find(x => x.id === 'offline');
  for (const o of q.options) delete o.recommended;
  const nowa = q.options.find(o => !o.recommendedReason);
  nowa.recommended = true;
  const p = zmieniony.practiceGroups.flatMap(g => g.practices).find(x => x.id === 'sketch');
  p.recommended = 'skip';
  const Z = wywiad(zmieniony);
  assert.strictEqual(Z.powodPolecenia(q), null);
  const s = Z.domyslnyStan();
  assert.strictEqual(s.answers.offline, nowa.value);
  assert.ok(odpowiedz(Z.zbudujPrompt(s, PROJEKT), 'offline').endsWith(`(${nowa.value})`));
  assert.strictEqual(Z.tryb(p, { ...s, answers: ODPOWIEDZI }).tryb, 'skip');
  assert.match(Z.polecanyTryb(p), /^„Pomiń”, bo /);
});

test('powód polecenia jest dalszym ciągiem zdania; nazwy własne zostają wielką literą', () => {
  const q = (...options) => ({ options });
  assert.strictEqual(W.powodPolecenia(q({}, { recommended: true, recommendedReason: 'Działa od razu.' })), 'Polecane, bo działa od razu.');
  assert.strictEqual(W.powodPolecenia(q({ recommended: true, recommendedReason: 'Claude pamięta.' })), 'Polecane, bo Claude pamięta.');
  assert.strictEqual(W.powodPolecenia(q({ recommended: true, recommendedReason: 'CSS wystarczy.' })), 'Polecane, bo CSS wystarczy.');
  assert.strictEqual(W.powodPolecenia(q({}, {})), null);
});

// --- zapis w przeglądarce ---

// Pamięć przeglądarki z interfejsem localStorage (getItem zwraca null dla braku klucza).
function pamiec(wpisy = {}) {
  return { wpisy, getItem: k => (k in wpisy ? wpisy[k] : null), setItem: (k, w) => { wpisy[k] = w; } };
}

const KLUCZ = 'centrala-wywiad:/home/osoba/sandbox/mapa-mysli';
const wczytaj = zapis => W.wczytajStan(pamiec({ [KLUCZ]: typeof zapis === 'string' ? zapis : JSON.stringify(zapis) }), PROJEKT);

// Stały przykład zapisu w przeglądarce (format od 2026-12-30); nie zmieniaj go razem z kodem.
const STALY_ZAPIS = {
  version: '2026-12-30.1',
  answers: {
    idea: 'Trening w domu', firstVersion: '', audience: 'known', materials: ['mockups', 'data'], platform: ['web', 'android'],
    offline: 'no', phone: 'iphone', storage: 'file', sync: 'folder', sensitive: 'yes', look: 'mockups', theme: 'dark',
    uiLanguage: 'both', tech: 'own', tools: 'container', publish: 'private', talk: 'learn', checkIns: 'often', commits: 'ask',
    expectations: 'bez żargonu',
  },
  notes: { tech: 'Rust', phone: 'Safari' },
  practiceModes: { grilling: 'skip' },
  rulesNote: 'Codeberg',
  odwiedzone: ['pomysl', 'zasady'],
  miejsce: '#dane/sync',
};

test('stały przykład zapisu wczytuje się bez zmian', () => {
  assert.deepStrictEqual(wczytaj(STALY_ZAPIS), { ...STALY_ZAPIS, version: katalog.version });
});

test('zapis i odczyt tego samego stanu, osobno dla każdego projektu i dla podglądu', () => {
  const p = pamiec();
  const s = stan({ notes: { tech: 'Rust' } });
  W.zapiszStan(p, PROJEKT, s);
  assert.deepStrictEqual(Object.keys(p.wpisy), [KLUCZ]);
  assert.deepStrictEqual(W.wczytajStan(p, PROJEKT), s);
  assert.deepStrictEqual(W.wczytajStan(p, { ...PROJEKT, path: '/home/osoba/sandbox/inny' }), W.domyslnyStan());
  assert.deepStrictEqual(W.wczytajStan(p, null), W.domyslnyStan());
  W.zapiszStan(p, null, s);
  assert.deepStrictEqual(Object.keys(p.wpisy), [KLUCZ, 'centrala-wywiad:podglad']);
});

test('odznaczone wszystkie pola zostają odznaczone po powrocie', () => {
  assert.deepStrictEqual(wczytaj(stan({ answers: { platform: [] } })).answers.platform, []);
});

test('zapis z innej wersji katalogu: zostaje to, co nadal istnieje, reszta domyślna', () => {
  const s = wczytaj({
    ...STALY_ZAPIS,
    version: '2020-01-01.1',
    answers: { idea: 'Trening', audience: 'nie-ma-takiej', platform: ['web', 'zegarek'], materials: ['kaseta'], surface: ['terminal'] },
    notes: { tech: 'Rust', surface: 'Zed' },
    practiceModes: { grilling: 'skip', 'nie-ma-takiej': 'always', sketch: 'czasem' },
    odwiedzone: ['pomysl', 'o-tobie'],
    miejsce: '#o-tobie/experience',
  });
  const d = W.domyslnyStan();
  assert.deepStrictEqual(s, {
    version: katalog.version,
    answers: { ...d.answers, idea: 'Trening', platform: ['web'] },
    notes: { tech: 'Rust' },
    practiceModes: { grilling: 'skip' },
    rulesNote: 'Codeberg',
    odwiedzone: ['pomysl'],
    miejsce: '',
  });
});

test('zepsuty zapis i złe typy nie wywracają strony', () => {
  const d = W.domyslnyStan();
  for (const zapis of ['{nie json', 'null', '7', '"tekst"', '[]', '{}']) assert.deepStrictEqual(wczytaj(zapis), d, zapis);
  const zle = [null, 7, 'tekst', [], [null], { idea: 7, audience: ['me'], platform: 7, tech: null, grilling: {} }];
  for (const w of zle) {
    const s = wczytaj({ answers: w, notes: w, practiceModes: w, rulesNote: [w], odwiedzone: w, miejsce: { w } });
    assert.deepStrictEqual(s, d, JSON.stringify(w));
    assert.doesNotThrow(() => W.zbudujPrompt(s, PROJEKT));
  }
});

test('zapis dawnego formularza jest ignorowany i zostaje nietknięty', () => {
  const stary = JSON.stringify({ catalogVersion: '2026-12-20.1', settings: { path: 'full' }, answers: { commits: 'none' } });
  const p = pamiec({ 'centrala-formularz': stary, 'starter-formularz': stary });
  assert.deepStrictEqual(W.wczytajStan(p, PROJEKT), W.domyslnyStan());
  W.zapiszStan(p, PROJEKT, stan());
  assert.strictEqual(p.wpisy['centrala-formularz'], stary);
  assert.strictEqual(p.wpisy['starter-formularz'], stary);
});
