"""Ustawienia izolacji w macierzy edytora (do uzupełnienia)."""
from miejsca import BladUzytkownika

NAZWA = "uprawnienia"


def macierz(miejsca):
    return {"wiersze": []}


def szczegoly(miejsca, miejsce_id, el_id):
    return {}


def plan(miejsca, miejsce_id, akcja, dane):
    raise BladUzytkownika("Ten rodzaj jeszcze nie obsługuje zmian.")
