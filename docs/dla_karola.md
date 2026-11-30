# Notatka dla Karola — HEX i model int8 (MyHDL)

Dokument generowany automatycznie z `model/config.py` i aktualnych LUT. Nie poprawiaj liczb ręcznie — przy następnym generowaniu zostaną nadpisane.

## Pliki HEX

Trzy tablice po 256 bajtów. Adres w pamięci = `q + 128` (linia 0 → `q = -128`, linia 128 → `q = 0`).

| Funkcja | Ścieżka | Rola w sprzęcie |
|---------|---------|-----------------|
| relu | `results/lut/relu_lut.hex` | Tylko porównanie z logiką kombinacyjną `max(q, 0)` (multiplekser po bicie znaku). **Nie** ładuj tej LUT jako bazowej implementacji ReLU. |
| sigmoid | `results/lut/sigmoid_lut.hex` | Wariant bazowy: pełna LUT + `$readmemh`. |
| tanh | `results/lut/tanh_lut.hex` | Wariant bazowy: pełna LUT + `$readmemh`. |

## Format `$readmemh`

- dokładnie **256 linii**
- jedna wartość na linię: **dwa znaki hex wielkimi literami**, bez `0x`
- kodowanie **U2** (np. `-128` → `80`, `-1` → `FF`, `127` → `7F`)
- koniec linii **LF** (`\n`), bez nagłówka, bez pustych linii w środku
- linia o numerze `q + 128` to wyjście dla kodu wejściowego `q`

## Parametry kwantyzacji

### Wejście (wspólne dla wszystkich funkcji)

- skala: `1/16` (`0.0625`)
- zero point: `0`
- zakres rzeczywisty: ok. `-8.0` … `7.9375`

### Wyjścia

| Funkcja | Skala | Zero point |
|---------|-------|------------|
| relu | `1/16` (`0.0625`) | `0` |
| sigmoid | `1/256` (`0.00390625`) | `-128` |
| tanh | `1/128` (`0.0078125`) | `0` |

### Wzory

- **Dekwantyzacja:** `x = (q - zero_point) * scale`
- **Kwantyzacja:** `q_out = clip(round_half_even(y / scale_out) + zero_point_out, -128, 127)`
- **Half-to-even** (banker's rounding): `2.5 → 2`, `3.5 → 4`, `-2.5 → -2`, `-3.5 → -4`
- **Saturacja** do `[-128, 127]` **przed** rzutowaniem na int8 (zwykłe `astype(int8)` zawija — tego nie używaj)

## Co robi sprzęt

Implementacja sigmoid i tanh **nie liczy** funkcji float. Dla każdego kodu `q` odczytuje gotowy bajt z tablicy HEX.

Wynik symulacji MyHDL dla każdego `q` ∈ [−128, 127] musi być **bitowo równy**:

1. bajtowi z odpowiadającej linii HEX (`adres = q + 128`),
2. wynikowi modelu Python `sigmoid_int8(q)` / `tanh_int8(q)` / `relu_int8(q)`.

Dla ReLU wariant bazowy to logika kombinacyjna równoważna `max(q, 0)` (przy tej skali wejścia i wyjścia). Pełna LUT ReLU służy wyłącznie do porównania.

## Przykładowe pary wejście–wyjście

Kody dziesiętne i hex (U2). Wśród nich: `q = -128, -1, 0, 1, 127` oraz pierwszy kod z nasyceniem wyjścia do 127 (jeśli występuje).

### relu

Skala wyjścia `1/16`, zero point `0`. HEX: `results/lut/relu_lut.hex`.

| q (dec) | hex wejścia | q_out (dec) | hex wyjścia |
|---------|-------------|-------------|-------------|
| -128 | 80 | 0 | 00 |
| -1 | FF | 0 | 00 |
| 0 | 00 | 0 | 00 |
| 1 | 01 | 1 | 01 |
| 127 | 7F | 127 | 7F |

### sigmoid

Skala wyjścia `1/256`, zero point `-128`. HEX: `results/lut/sigmoid_lut.hex`.

| q (dec) | hex wejścia | q_out (dec) | hex wyjścia |
|---------|-------------|-------------|-------------|
| -128 | 80 | -128 | 80 |
| -1 | FF | -4 | FC |
| 0 | 00 | 0 | 00 |
| 1 | 01 | 4 | 04 |
| 127 | 7F | 127 | 7F |
| 83 | 53 | 127 | 7F | (nasycenie do 127)

### tanh

Skala wyjścia `1/128`, zero point `0`. HEX: `results/lut/tanh_lut.hex`.

| q (dec) | hex wejścia | q_out (dec) | hex wyjścia |
|---------|-------------|-------------|-------------|
| -128 | 80 | -128 | 80 |
| -1 | FF | -8 | F8 |
| 0 | 00 | 0 | 00 |
| 1 | 01 | 8 | 08 |
| 127 | 7F | 127 | 7F |
| 42 | 2A | 127 | 7F | (nasycenie do 127)

## Wartość rzeczywista z kodu

`x = (q - 0) * 1/16` dla wejścia; analogicznie dla wyjścia z parametrami danej funkcji.

**Uwaga:** wartość `+1` **nie mieści się** w int8 dla sigmoid (skala `1/256`, zp `-128` → max ≈ `255/256`) ani dla tanh (skala `1/128` → max = `127/128`). Nasycenie do kodu `127` jest oczekiwane dla dużych dodatnich wejść.

## Czego nie używać w sprzęcie

Pliki CSV, wykresy w `results/plots/` oraz raport metryk `results/reports/metryki.md` **nie są** wejściem sprzętu. Służą analizie błędu kwantyzacji (Kinga / dokumentacja).
