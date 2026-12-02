# Raport: weryfikacja i synteza bloku funkcji aktywacji int8 (ReLU, sigmoid, tanh)


## 1. Zakres i środowisko

Zakres tej części: niezależna weryfikacja bloku `activation_unit` względem modeli referencyjnych, synteza w Vivado i zebranie zasobów.

| Element | Wartość |
|---|---|
| Wersja kodu (commit) | `8ef7133` |
| Python / pytest | 3.13.3 / 9.0.3 |
| Icarus Verilog | `13.0` |
| Vivado | v2026.2 (build 6713330) |
| Układ | Artix-7 `xc7a200tfbg676-2` (wybór własny; projekt nie wymaga fizycznej płytki) |
| Język HDL | Verilog-2005 |

## 2. Kontrakt kwantyzacji i metoda weryfikacji

- Wejście: signed int8, skala 1/16, zero point 0.
- Wyjścia: ReLU skala 1/16 (zp 0), sigmoid skala 1/256 (zp −128), tanh skala 1/128 (zp 0).
- Kwantyzacja: `clip(round_half_even(y/scale) + zp, −128, 127)`, adres LUT: `q + 128`.

Oczekiwanym wynikiem sprzętu jest model int8, a nie wartość float:

`wynik sprzętu == *_int8(q) == HEX[q + 128] == CSV.output_int8`

Weryfikacja ma trzy ogniwa:

1. `tests/test_reference_consistency.py` (pytest): `*_int8(q)` ↔ HEX ↔ CSV.
2. `tests/tb_activation_unit.v` (Icarus Verilog): sprzęt ↔ pliki HEX.
3. `tests/test_hardware_vs_model.py` z testbenchem `tests/tb_dump_outputs.v` (pytest sterujący Icarusem): bezpośrednie porównanie wyjścia sprzętu z `*_int8`, HEX i CSV `output_int8`. Testbench zapisuje wyjścia `activation_unit` dla wszystkich kodów do pliku tekstowego, a pytest porównuje je z trzema źródłami i przy rozbieżności podaje funkcję, kod `q`, adres oraz źródło, z którym się różni (wyjście nieokreślone `x/z` jest zgłaszane jako błąd).

## 3. Wyniki weryfikacji

Zakres: wszystkie 256 kodów `q ∈ [−128, 127]` dla każdej z trzech funkcji, czyli 768 przypadków.

| Test | Wynik |
|---|---|
| Spójność model ↔ HEX ↔ CSV (pytest) | 10 testów, wszystkie zaliczone |
| Test wyczerpujący `activation_unit` (testbench) | 768 z 768 przypadków, 0 błędów |
| Bezpośredni test sprzęt ↔ `*_int8` / HEX / CSV (pytest + Icarus) | 4 testy zaliczone: 768 przypadków (ReLU, sigmoid, tanh) oraz 256 dla `func_sel = 2'b11` |
| Pełny zestaw testów repozytorium (`pytest tests/`) | 87 testów zaliczonych (w tym testy modeli i generatora LUT Sylwestra) |
| Wartości kontrolne (ReLU, sigmoid, tanh) | 17 z 17 zgodnych |
| Reset synchroniczny i reset w trakcie pracy | zgodne z oczekiwaniem |
| Stan nieużywany `func_sel = 2'b11` | 256 z 256 kodów daje 0 |

Test spójności (ogniwo 1) sprawdzono też negatywnie: celowe uszkodzenie jednej linii HEX sigmoid kończyło się niepowodzeniem testów z komunikatem wskazującym kod `q`, adres, wartość oczekiwaną i otrzymaną.

Uwaga: testbench Karola porównuje sprzęt z plikami HEX, a zgodność HEX z modelem Python wykazuje test pytest (ogniwa 1 i 2 razem dają łańcuch pośredni). Ogniwo 3 porównuje wyjście sprzętu bezpośrednio z modelem `*_int8`, HEX i CSV, więc łańcuch jest domknięty także wprost. Nie stwierdzono żadnych rozbieżności.

## 4. Synteza w Vivado (wariant 0: pełne LUT, ReLU jako logika)

Źródła: `hardware/*.v`. Parametry top-level `SIGMOID_HEX_FILE` i `TANH_HEX_FILE` ustawione na ścieżki bezwzględne do `results/lut/*.hex`. W logu syntezy: `$readmem data file ... is read successfully` dla obu tablic, 0 errors, 0 critical warnings, 0 warnings. Brak plików constraints.

Oryginalne raporty: `reports/variant0/`.

### 4.1 Zasoby, ustawienia domyślne

| Zasób | Użyte | Dostępne |
|---|---|---|
| Slice LUTs | 50 | 134 600 |
| Slice Registers (FDRE) | 8 | 269 200 |
| F7 Muxes | 9 | 67 300 |
| Block RAM Tile | 0 | 365 |
| DSP | 0 | 740 |
| Bonded IOB | 20 | 400 |

W logu ROM-y sigmoid i tanh zostały zrealizowane jako `LUT` (distributed ROM), nie jako BRAM.

### 4.2 Rozbicie na moduły (`flatten_hierarchy = none`)

| Instancja | Moduł | LUT | FF | BRAM | DSP |
|---|---|---|---|---|---|
| `u_relu` | `relu_int8` | 4 | 0 | 0 | 0 |
| `u_sigmoid` | `sigmoid_lut` | 24 | 0 | 0 | 0 |
| `u_tanh` | `tanh_lut` | 20 | 0 | 0 | 0 |
| `activation_unit` (sam top) | | 9 | 8 | 0 | 0 |
| **Razem** | | **57** | **8** | **0** | **0** |

Bez spłaszczania hierarchii łączna liczba LUT wynosi 57 (F7/F8 Muxes: 6/3), a w ustawieniu domyślnym 50. Są to dwa pomiary tej samej wersji z różnymi opcjami syntezy. Rozbicie z 4.2 dotyczy wyłącznie wersji 57 LUT.

### 4.3 Rozmiar tablicy a zużycie zasobów

Tablica ROM ma 256 wpisów × 8 bitów = 2048 bitów (to rozmiar pamięci, nie zasoby FPGA). Rzeczywiste zużycie zasobów podaje tabela 4.2 (sigmoid: 24 LUT, tanh: 20 LUT).

### 4.4 Opóźnienie

Latencja bloku wynika z projektu: 1 takt zegara (rejestr wyjściowy). Jest to cecha implementacji Karola potwierdzona testbenchem, a nie wynik pomiaru Vivado.

## 5. Ograniczenia pomiarów i odstępstwa

- Wyniki dotyczą syntezy, nie implementacji (place and route). Vivado ostrzega w raporcie, że liczba LUT po pełnej implementacji bywa niższa.
- Brak constraints zegara, więc **nie mierzono** częstotliwości ani opóźnienia w nanosekundach. Kryterium z założeń projektu to opóźnienie w taktach zegara.
- Układ Artix-7 wybrany arbitralnie. Liczby zasobów mogą się różnić w innej rodzinie, a procenty wykorzystania w tak dużym układzie są nieistotne (dlatego podano liczby bezwzględne).
- Liczba LUT zależy od opcji syntezy (50 vs 57), więc warianty należy porównywać przy tych samych ustawieniach.
- Odstępstwo od założeń: w prezentacji projektu język główny to MyHDL, a implementacja jest w Verilogu-2005 (`$readmemh` jest natywny w Verilogu, a kod `.v` trafia bezpośrednio do Vivado).

## 6. Metryki błędu kwantyzacji

Źródło: `results/reports/metryki.md`, liczone po wszystkich 256 kodach, w dziedzinie float. To błąd samej kwantyzacji względem funkcji float, **nie** błąd implementacji sprzętowej i nie pomiar FPGA.

| Funkcja | MAE | Max Error | RMSE |
|---|---:|---:|---:|
| ReLU | 0 | 0 | 0 |
| Sigmoid | 0.0011554875 | 0.0035492794 | 0.0014292021 |
| Tanh | 0.0031555515 | 0.007812245 | 0.0043765346 |

## 7. Warianty 1 i 2

`[DO UZUPEŁNIENIA, jeśli zostaną zaimplementowane: ta sama procedura (test pytest, testbench, synteza z domyślnymi ustawieniami) i tabela porównawcza z wariantem 0]`