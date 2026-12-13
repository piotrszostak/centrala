// Ikony SVG 24×24 rysowane kreską w kolorze tekstu (styl jak w mindmap-project). Używa: app.js i dodatki.
'use strict';
const IKONY = {
  skille: 'M13 3L5 14h6l-1 7 8-11h-6z', // błyskawica: umiejętność
  zasady: 'M6 3h8l5 5v13H6z M14 3v5h5 M9 13h7 M9 17h7', // kartka z tekstem
  uprawnienia: 'M6 11h12v9H6z M8 11V8a4 4 0 018 0v3', // kłódka
  odswiez: 'M20 11A8 8 0 006.3 6.3L4 8.5 M4 4v4.5h4.5 M4 13a8 8 0 0013.7 4.7l2.3-2.2 M20 20v-4.5h-4.5', // dwie strzałki w kółko
  wzor: 'M4 4h16v6H4z M4 14h7v6H4z M15 14h5v6h-5z', // szablon z polami
  ogolne: 'M12 21a9 9 0 100-18 9 9 0 000 18z M3 12h18 M12 3c3.5 3.5 3.5 14.5 0 18 M12 3c-3.5 3.5-3.5 14.5 0 18', // glob
  projekt: 'M3 19V5h6l2 2h10v12z', // folder
  tarcza: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z',
  pytanie: 'M12 21a9 9 0 100-18 9 9 0 000 18z M9.5 9.5a2.5 2.5 0 115 0c0 1.7-2.5 2-2.5 3.5 M12 17h.01',
  wgore: 'M12 19V5 M6 11l6-6 6 6', // strzałka w górę: nowsza wersja
  ptaszek: 'M5 12.5l4.5 4.5L19 7',
  kreska: 'M8 12h8',
  wylaczony: 'M12 21a9 9 0 100-18 9 9 0 000 18z M5.6 5.6l12.8 12.8', // koło przekreślone
  roznica: 'M8 4v16 M4 8h8 M16 4v16 M12 16h8', // plus i minus: treść inna
  uwaga: 'M12 3l9.5 17h-19z M12 10v4 M12 17h.01', // trójkąt ostrzegawczy
  reka: 'M8 13V5.5a1.5 1.5 0 013 0V11 M11 10.5V4.5a1.5 1.5 0 013 0V11 M14 10.5V6a1.5 1.5 0 013 0v7c0 4-2.5 8-7 8-3 0-4.5-1.5-6-4l-1.5-3a1.5 1.5 0 012.5-1.5L8 15', // tylko ręcznie
  terminal: 'M4 7l5 5-5 5 M12 17h8',
  menu: 'M4 6h16 M4 12h16 M4 18h16', // trzy kreski (☰): pokaż pasek boczny na telefonie
  rozwin: 'M9 6l6 6-6 6', // grot w prawo: zwinięta grupa wierszy (rozwinięta obraca go w dół)
};

// Element <svg> z ikoną (bez innerHTML: ścieżki są stałe, ale tworzymy węzły wprost).
function ikona(nazwa) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'ic');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(NS, 'path');
  p.setAttribute('d', IKONY[nazwa] || '');
  svg.append(p);
  return svg;
}
