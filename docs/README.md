# Dokumentacja

Krótki spis materiałów dla zespołu. Treść operacyjna jest w dwóch osobnych notatkach (nie w jednym wspólnym pliku):

| Plik | Dla kogo | Zawartość |
|------|----------|-----------|
| [dla_karola.md](dla_karola.md) | Karol (MyHDL / sprzęt) | HEX, `$readmemh`, parametry kwantyzacji, pary wejście–wyjście |
| [dla_kingi.md](dla_kingi.md) | Kinga (testy / synteza / dokumentacja) | modele int8, CSV, metryki, wykresy, weryfikacja |

Obie notatki są generowane automatycznie przy budowie LUT i analizy — źródłem prawdy są `model/config.py` oraz wygenerowane wyniki, nie ręczne poprawki w markdownie.
