# Notatka dla Kingi — modele, CSV, metryki i weryfikacja

Dokument generowany automatycznie z `model/config.py` oraz aktualnych wyników LUT / analizy. Nie poprawiaj liczb ręcznie — przy następnym generowaniu zostaną nadpisane.

## Modele referencyjne

Oczekiwanym wynikiem sprzętu jest model **int8**, nie float:

- `relu_int8(q)`, `sigmoid_int8(q)`, `tanh_int8(q)` z `model.reference`
- pipeline: dekwantyzacja wejścia → funkcja float → kwantyzacja wyjścia (half-to-even + saturacja)
- funkcje `*_float` służą do metryk i wykresów; **nie** są złotym wzorem bitowym dla FPGA

### Uruchomienie

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
python -m model.lut_generator
python -m model.analysis
```

`lut_generator` i `analysis` odświeżają też tę notatkę oraz `docs/dla_karola.md`.

## Parametry kwantyzacji (do ręcznego policzenia oczekiwanego kodu)

**Wejście:** skala `1/16` (`0.0625`), zero point `0`.

| Funkcja | Skala wyjścia | Zero point wyjścia |
|---------|---------------|--------------------|
| relu | `1/16` (`0.0625`) | `0` |
| sigmoid | `1/256` (`0.00390625`) | `-128` |
| tanh | `1/128` (`0.0078125`) | `0` |

- Dekwantyzacja: `x = (q - zp) * scale`
- Kwantyzacja: `q_out = clip(round_half_even(y / scale_out) + zp_out, -128, 127)`
- Half-to-even: `2.5 → 2`, `3.5 → 4`, `-2.5 → -2`, `-3.5 → -4`
- Saturacja do `[-128, 127]` przed rzutowaniem na int8

## Pliki CSV

Kolumny (w tej kolejności):

`input_int8`, `input_float`, `output_float`, `output_int8`, `output_dequantized`, `absolute_error`, `relative_error`

- **błąd bezwzględny:** `|output_float − output_dequantized|`
- **błąd względny:** `|y − y_deq| / |y|`; gdy `output_float == 0` → `NaN` (te wiersze pomijane w statystyce błędu względnego)
- kolumna **`output_int8`** = oczekiwany wynik testu sprzętu / MyHDL dla danego `input_int8`

| Funkcja | CSV | HEX (obraz tablicy ładowanej w MyHDL) |
|---------|-----|--------------------------------------|
| relu | `results/lut/relu_lut.csv` | `results/lut/relu_lut.hex` |
| sigmoid | `results/lut/sigmoid_lut.csv` | `results/lut/sigmoid_lut.hex` |
| tanh | `results/lut/tanh_lut.csv` | `results/lut/tanh_lut.hex` |

## Metryki (aktualne)

Liczone z błędu bezwzględnego po **wszystkich 256** kodach, w dziedzinie float po dekwantyzacji wyjścia.

- **MAE** — średnia `|y − y_deq|`
- **Max Error** — maksimum `|y − y_deq|`
- **RMSE** — `sqrt(średnia((y − y_deq)²))`

| Funkcja | MAE | Max Error | RMSE |
|---------|-----|-----------|------|
| relu | 0 | 0 | 0 |
| sigmoid | 0.0011554875 | 0.0035492794 | 0.0014292021 |
| tanh | 0.0031555515 | 0.007812245 | 0.0043765346 |

Pełny raport: `results/reports/metryki.md`.

### Wykresy

- `relu`: `results/plots/relu_comparison.png`
- `sigmoid`: `results/plots/sigmoid_comparison.png`
- `tanh`: `results/plots/tanh_comparison.png`
- zestawienie metryk: `results/plots/metrics_comparison.png`

## Rozmiar tablic LUT

Na funkcję: **256 wpisów**, **256 bajtów**, **2048 bitów** (1 bajt int8 na kod).

To jest rozmiar tablicy w pamięci / ROM, **nie** wykorzystanie FPGA. LUT / BRAM / DSP mierzy Vivado po syntezie.

## Przykładowe pary (z aktualnej LUT)

### relu

Skala wyjścia `1/16`, zero point `0`.

| q (int8) | x float | y float | q_out | y_deq | |e| |
|----------|---------|---------|-------|-------|-----|
| -128 | -8 | 0 | 0 | 0 | 0 |
| -1 | -0.0625 | 0 | 0 | 0 | 0 |
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0.0625 | 0.0625 | 1 | 0.0625 | 0 |
| 127 | 7.9375 | 7.9375 | 127 | 7.9375 | 0 |

### sigmoid

Skala wyjścia `1/256`, zero point `-128`.

| q (int8) | x float | y float | q_out | y_deq | |e| |
|----------|---------|---------|-------|-------|-----|
| -128 | -8 | 0.00033535013 | -128 | 0 | 0.00033535013 |
| -1 | -0.0625 | 0.48438008 | -4 | 0.484375 | 5.084277e-06 |
| 0 | 0 | 0.5 | 0 | 0.5 | 0 |
| 1 | 0.0625 | 0.51561992 | 4 | 0.515625 | 5.084277e-06 |
| 127 | 7.9375 | 0.99964303 | 127 | 0.99609375 | 0.0035492794 |
| 83 | 5.1875 | 0.99444508 | 127 | 0.99609375 | 0.0016486747 | (nasycenie do 127)

### tanh

Skala wyjścia `1/128`, zero point `0`.

| q (int8) | x float | y float | q_out | y_deq | |e| |
|----------|---------|---------|-------|-------|-----|
| -128 | -8 | -0.99999977 | -128 | -1 | 2.2507032e-07 |
| -1 | -0.0625 | -0.062418747 | -8 | -0.0625 | 8.1253252e-05 |
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0.0625 | 0.062418747 | 8 | 0.0625 | 8.1253252e-05 |
| 127 | 7.9375 | 0.99999974 | 127 | 0.9921875 | 0.007812245 |
| 42 | 2.625 | 0.98955975 | 127 | 0.9921875 | 0.0026277514 | (nasycenie do 127)

## Sposób weryfikacji

1. Dla wszystkich **256** kodów `q ∈ [-128, 127]`: wynik sprzętu / MyHDL == `*_int8(q)` == bajt HEX pod adresem `q + 128` == kolumna `output_int8` w CSV.
2. ReLU: logika kombinacyjna `max(q, 0)` i LUT ReLU muszą dać **ten sam** kod (przy tej skali wejścia i wyjścia).
3. Test 256 kodów **nie zastępuje** pomiaru zasobów Vivado ani testu całego bloku w systemie.

## Odtworzenie wyników

```powershell
python -m model.lut_generator   # HEX, CSV, notatki docs/
python -m model.analysis        # wykresy, metryki.md, notatki docs/
python -m pytest
```
