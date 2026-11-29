"""Wstawia nazwę projektu i ścieżki w miejsce znaczników we wszystkich plikach tekstowych folderu.

Użycie: python3 -I wstaw_znaczniki.py <folder z plikami> <absolutna ścieżka projektu> <nazwa projektu>
"""
import os
import re
import sys

folder_plikow, projekt, nazwa = sys.argv[1], sys.argv[2], sys.argv[3]
katalog_rozmow = re.sub(r"[^A-Za-z0-9]", "-", projekt)
zamiany = {
    b"__NAZWA__": nazwa.encode(),
    b"__FOLDER_PROJEKTU__": projekt.encode(),
    b"__KATALOG_ROZMOW__": katalog_rozmow.encode(),
}

for folder, _, pliki in os.walk(folder_plikow):
    for plik in pliki:
        sciezka = os.path.join(folder, plik)
        if os.path.islink(sciezka) or not os.path.isfile(sciezka):
            continue
        with open(sciezka, "rb") as f:
            tresc = f.read()
        if b"\0" in tresc:  # plik binarny
            continue
        nowa = tresc
        for znacznik, wartosc in zamiany.items():
            nowa = nowa.replace(znacznik, wartosc)
        if nowa != tresc:
            with open(sciezka, "wb") as f:  # zapis w miejscu zachowuje prawa pliku
                f.write(nowa)
