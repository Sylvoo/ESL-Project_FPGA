# Raport: weryfikacja i synteza bloku funkcji aktywacji int8 (ReLU, sigmoid, tanh)


## 1. Zakres i środowisko

Zakres tej części: niezależna weryfikacja bloku `activation_unit` względem modeli referencyjnych, synteza w Vivado i zebranie zasobów.

| Element | Wartość |
|---|---|
| Python / pytest | 3.13.3 / 9.0.3 |
| Icarus Verilog | `13.0` |
| Vivado | v2026.2 (build 6713330) |
| Układ | Artix-7 `xc7a200tfbg676-2` (wybór własny; projekt nie wymaga fizycznej płytki) |
| Język HDL | Verilog-2005 |

Warianty:
 
| Wariant | Moduł top | Idea |
|---|---|---|
| 0 | [`activation_unit`](../hardware/activation_unit.v) | pełne tablice 256 × 8 bitów dla sigmoid i tanh, ReLU jako logika `max(q, 0)` |
| 1 | [`activation_unit_v1`](../hardware/activation_unit_v1.v) | symetria funkcji i wspólna tablica 128 × 7 bitów dla sigmoid i tanh |
| 2 | [`activation_unit_v2`](../hardware/activation_unit_v2.v) | mniejsze tablice (33 węzły co 8 punktów) i interpolacja liniowa |

## 2. Kontrakt kwantyzacji i metoda weryfikacji

- Wejście: signed int8, skala 1/16, zero point 0.
- Wyjścia: ReLU skala 1/16 (zp 0), sigmoid skala 1/256 (zp −128), tanh skala 1/128 (zp 0).
- Kwantyzacja: `clip(round_half_even(y/scale) + zp, −128, 127)`, adres LUT: `q + 128`.
- Interfejs wszystkich wariantów: `clk`, `rst_n` (synchroniczny, aktywny niskim), `q_in`, `func_sel` (00 ReLU, 01 sigmoid, 10 tanh, 11 wyjście 0), `q_out`, latencja 1 takt.
 
Wzorcem jest model int8, a nie wartość float:
 
`wynik sprzętu == *_int8(q) == HEX[q + 128] == CSV.output_int8` (wariant 0)
 
Warianty 1 i 2 są aproksymacjami, więc dla nich wynik sprzętu jest porównywany z `*_int8(q)` z tolerancją (błąd w LSB wyjścia int8).
 
Weryfikacja ma trzy ogniwa:
 
1. [`test_reference_consistency.py`](../tests/test_reference_consistency.py) (pytest): `*_int8(q)` ↔ HEX ↔ CSV.
2. Testbenche (Icarus Verilog): [`tb_activation_unit.v`](../tests/tb_activation_unit.v) (wariant 0, sprzęt ↔ pliki HEX), [tb_activation_unit_v1.v](../tests/tb_activation_unit_v1.v) i [tb_activation_unit_v2.v](../tests/tb_activation_unit_v2.v) (warianty 1 i 2, błąd względem wariantu 0).
3. [`test_hardware_vs_model.py`](../tests/test_hardware_vs_model.py) z testbenchem [`tb_dump_outputs.v`](../tests/tb_dump_outputs.v) (pytest sterujący Icarusem). Testbench zapisuje wyjścia modułu dla wszystkich kodów i wszystkich wartości `func_sel` do pliku tekstowego, a pytest porównuje je z modelem. Wariant 0: równość z `*_int8`, HEX i CSV. Warianty 1 i 2: błąd maksymalny i średni względem `*_int8` w limitach (sekcja 3). ReLU i `func_sel = 2'b11` muszą być dokładne w każdym wariancie. Wyjście nieokreślone (`x/z`) jest zgłaszane jako błąd, a przy rozbieżności test podaje wariant, funkcję, kod `q`, adres i wartości.

## 3. Wyniki weryfikacji

Zakres: wszystkie 256 kodów `q ∈ [−128, 127]` dla każdej z trzech funkcji (768 przypadków na wariant).
 
| Test | Wynik |
|---|---|
| Spójność model ↔ HEX ↔ CSV (pytest) | 10 testów, wszystkie zaliczone |
| Testbench dla wariantu 0 | `SUKCES`: 768 z 768 przypadków, 17 z 17 wartości kontrolnych, resety zgodne, `func_sel = 2'b11` daje 0 |
| Testbench wariantów 1 i 2 | `SUKCES` w obu |
| Bezpośredni test sprzęt ↔ model ([`test_hardware_vs_model.py`](../tests/test_hardware_vs_model.py)) | 15 zaliczonych, 6 pominiętych (pominięte to testy równości bitowej z HEX i CSV, które dotyczą tylko wariantu 0) |
| Pełny zestaw `pytest` [`tests/`](../tests/) | 98 zaliczonych, 6 pominiętych (pominięte to testy równości bitowej, które dotyczą tylko wariantu 0) |
 
Uwaga: testbench dla wariantu 0 porównuje sprzęt z plikami HEX, a zgodność HEX z modelem Python wykazuje test pytest. Test bezpośredni porównuje wyjście sprzętu z modelem `*_int8` wprost.
 
Nie stwierdzono rozbieżności w wariancie 0.
 
### 3.1 Błąd wariantów względem modelu int8
 
Mierzony testem bezpośrednim, w LSB wyjścia int8, po wszystkich 256 kodach (zgodne z metrykami z testbenchy Karola, które liczą błąd względem wariantu 0). Wariant 0 jest bitowo zgodny z `*_int8`, więc te wartości są jednocześnie błędem względem modelu int8.
 
| Wariant | Sigmoid: max / MAE | Tanh: max / MAE | ReLU | `func_sel = 2'b11` |
|---|---|---|---|---|
| 0 | 0 / 0 | 0 / 0 | dokładny | 0 |
| 1 | 1 / 0,113281 | 1 / 0,308594 | dokładny | 0 |
| 2 | 1 / 0,304688 | 3 / 0,414062 | dokładny | 0 |
 
Limity w teście to zmierzone wartości zaokrąglone w górę: V1 sigmoid max 1, MAE ≤ 0,12; V1 tanh max 1, MAE ≤ 0,31; V2 sigmoid max 1, MAE ≤ 0,31; V2 tanh max 3, MAE ≤ 0,42. Zmiana projektu wariantu wymaga świadomej zmiany limitów.
 
Błąd wariantów 1 i 2 względem funkcji float **nie był mierzony**. Metryki z sekcji 6 dotyczą wyłącznie kwantyzacji modelu (wariant 0).
 
Latencja: wszystkie warianty mają latencję 1 takt zegara (rejestr wyjściowy). Test odczytuje wyjście po jednym takcie i zgodność w limitach potwierdza tę latencję dla każdego wariantu. Nie jest to pomiar Vivado.

## 4. Synteza w Vivado

Wspólne warunki: Vivado 2026.2, układ `xc7a200tfbg676-2`, stan *Synthesized* (bez implementacji), brak plików constraints, ustawienia syntezy domyślne. Parametry ścieżek do plików HEX nadpisane w projekcie ścieżkami bezwzględnymi (`set_property generic ... [current_fileset]`), bo synteza startuje z katalogu `*.runs/synth_1`. Każdy wariant to osobny projekt Vivado z własnymi źródłami. Oryginalne raporty i logi: [`variant0`](../results/reports/variant0), [`variant1`](../results/reports/variant1), [`variant2`](../results/reports/variant2).
 
Konwencja liczenia LUT: w porównaniach używana jest wartość *Slice LUTs* z podsumowania raportu `report_utilization` dla syntezy z ustawieniami domyślnymi. Vivado koryguje tę wartość o łączenie LUT-ów (ostrzeżenie w raporcie: *LUT value is adjusted to account for LUT combining*), dlatego suma prymitywów LUT1 do LUT6 w tabeli *Primitives* bywa większa (wariant 0: 50, wariant 1: 45, wariant 2: 108). Tabele hierarchiczne (`flatten_hierarchy = none`) to osobny pomiar, w którym `u_relu` liczony jest oddzielnie, i nie służą do porównania sum.
 
Wspólne kontrole logu syntezy dla wszystkich trzech wariantów: 0 errors, 0 critical warnings, 0 warnings; parametry związane ze ścieżkami HEX; `$readmem data file ... is read successfully` dla każdego wczytywanego pliku; tablice zmapowane jako `LUT` (nie BRAM).
 
### 4.1 Wariant 0
 
Źródła: [`relu_int8.v`](../hardware/relu_int8.v), [`sigmoid_lut.v`](../hardware/sigmoid_lut.v), [`tanh_lut.v`](../hardware/tanh_lut.v), [`activation_unit_v0.v`](../hardware/activation_unit.v). Parametry: `SIGMOID_HEX_FILE`, `TANH_HEX_FILE`. W logu ROM: 2 × 256x8.
 
| Zasób | Użyte | Dostępne |
|---|---|---|
| Slice LUTs | 50 | 134 600 |
| Slice Registers (FDRE) | 8 | 269 200 |
| F7 Muxes | 9 | 67 300 |
| Block RAM Tile | 0 | 365 |
| DSP | 0 | 740 |
| Bonded IOB | 20 | 400 |
 
Rozbicie na moduły (`flatten_hierarchy = none`, łącznie 57 LUT, F7/F8 Muxes: 6/3):
 
| Instancja | Moduł | LUT | FF |
|---|---|---|---|
| `u_relu` | `relu_int8` | 4 | 0 |
| `u_sigmoid` | `sigmoid_lut` | 24 | 0 |
| `u_tanh` | `tanh_lut` | 20 | 0 |
| `activation_unit` (sam top) | | 9 | 8 |
| **Razem** | | **57** | **8** |
 
BRAM i DSP w obu pomiarach: 0.
 
### 4.2 Wariant 1
 
Źródła: [`relu_int8.v`](../hardware/relu_int8.v), [`activation_unit_v1.v`](../hardware/activation_unit_v1.v). Parametr: tylko `SIGMOID_HEX_FILE` (tanh liczony z tej samej tablicy). W logu ROM: `shared_rom` 128x7.
 
| Zasób | Użyte | Dostępne |
|---|---|---|
| Slice LUTs | 41 | 134 600 |
| Slice Registers (FDRE) | 8 | 269 200 |
| F7 Muxes | 3 | 67 300 |
| Block RAM Tile | 0 | 365 |
| DSP | 0 | 740 |
| Bonded IOB | 20 | 400 |
 
Suma prymitywów LUT: 45. Pomiar z `flatten_hierarchy = none`: `u_relu` 4 LUT, reszta (top) 41 LUT, razem 45 (zachowano jako dodatek, tablica jest w jednym module).
 
### 4.3 Wariant 2
 
Źródła: [`relu_int8.v`](../hardware/relu_int8.v), [`activation_unit_v2.v`](../hardware/activation_unit_v2.v). Parametry: `SIGMOID_HEX_FILE`, `TANH_HEX_FILE`. W logu ROM: `sig_nodes` i `tanh_nodes` o rozmiarze 32x8 (kod deklaruje 33 węzły).
 
| Zasób | Użyte | Dostępne |
|---|---|---|
| Slice LUTs | 86 | 134 600 |
| Slice Registers (FDRE) | 8 | 269 200 |
| F7 / F8 Muxes | 0 / 0 | 67 300 / 33 650 |
| CARRY4 | 14 | |
| Block RAM Tile | 0 | 365 |
| DSP | 0 | 740 |
| Bonded IOB | 20 | 400 |
 
Suma prymitywów LUT: 108. Pomiar z `flatten_hierarchy = none`: `u_relu` 4 LUT, reszta (top) 86 LUT, razem 90. Mnożenie w torze interpolacji zostało zrealizowane na LUT-ach i logice przeniesień, nie na DSP.

## 5. Ograniczenia pomiarów i odstępstwa

- Wyniki dotyczą syntezy, nie implementacji (place and route). Vivado ostrzega w raporcie, że liczba LUT po pełnej implementacji bywa niższa.
- Brak constraints zegara, więc **nie mierzono** częstotliwości ani opóźnienia w nanosekundach. Kryterium z założeń projektu to opóźnienie w taktach zegara.
- Układ Artix-7 wybrany arbitralnie. Liczby zasobów mogą się różnić w innej rodzinie, a procenty wykorzystania w tak dużym układzie są nieistotne (dlatego podano liczby bezwzględne).
- Liczba LUT zależy od opcji syntezy (50 vs 57), więc warianty należy porównywać przy tych samych ustawieniach.
- Pomiar nie obejmuje symulacji po syntezie. Poprawność funkcjonalna wynika z testów w Icarus Verilog (RTL).
- Błąd wariantów 1 i 2 zmierzono względem modelu int8, a nie względem float (sekcja 3.1).
- Odstępstwo od założeń: w prezentacji projektu język główny to MyHDL, a implementacja jest w Verilogu-2005 (`$readmemh` jest natywny w Verilogu, a kod `.v` trafia bezpośrednio do Vivado).

## 6. Metryki błędu kwantyzacji

Źródło: [`metryki.md`](../results/reports/metryki.md), liczone po wszystkich 256 kodach, w dziedzinie float. To błąd samej kwantyzacji względem funkcji float, **nie** błąd implementacji sprzętowej i **nie** pomiar FPGA.

| Funkcja | MAE | Max Error | RMSE |
|---|---:|---:|---:|
| ReLU | 0 | 0 | 0 |
| Sigmoid | 0.0011554875 | 0.0035492794 | 0.0014292021 |
| Tanh | 0.0031555515 | 0.007812245 | 0.0043765346 |

## 7. Porównanie wariantów
 
Kryteria projektu: błąd maksymalny i średni, rozmiar LUT, zasoby sprzętowe, opóźnienie w taktach zegara.
 
| Kryterium | Wariant 0 | Wariant 1 | Wariant 2 |
|---|---|---|---|
| Nominalna pamięć tablic | 4096 bitów (2 × 256 × 8) | 896 bitów (128 × 7) | 528 bitów (2 × 33 × 8) |
| Błąd sigmoid (max / MAE, LSB) | 0 / 0 | 1 / 0,113 | 1 / 0,305 |
| Błąd tanh (max / MAE, LSB) | 0 / 0 | 1 / 0,309 | 3 / 0,414 |
| Slice LUTs | 50 | **41** | 86 |
| Slice Registers | 8 | 8 | 8 |
| F7 Muxes | 9 | 3 | 0 |
| CARRY4 | 0 | 0 | 14 |
| BRAM / DSP | 0 / 0 | 0 / 0 | 0 / 0 |
| Latencja (takty) | 1 | 1 | 1 |
 
**Wnioski:**
 
- Wariant 1 zużywa najmniej LUT-ów (41 wobec 50 w wariancie 0, o 18% mniej) przy błędzie do 1 LSB.
- Wariant 2 ma najmniejszą nominalną pamięć (528 bitów, ok. 7,8 raza mniej niż wariant 0), ale zużywa najwięcej LUT-ów (86, o 36 więcej niż wariant 0) i ma największy błąd (tanh do 3 LSB).
- W wariancie 2 koszt arytmetyki interpolacji (14 bloków CARRY4 i dodatkowe LUT-y) przewyższa oszczędność wynikającą z mniejszej tablicy, bo tablica 256 × 8 zrealizowana na LUT-ach jest tania. Wniosek dotyczy tego układu i tych ustawień syntezy.
- Rozmiar tablicy nie przekłada się proporcjonalnie na zużycie zasobów FPGA. Pamięć nominalna spadła ok. 4,6 raza w wariancie 1, a LUT-ów jest o 18% mniej.
- Latencja jest taka sama we wszystkich wariantach (1 takt).
