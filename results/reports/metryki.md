# Metryki błędu kwantyzacji

Błąd liczony w dziedzinie float: porównanie dokładnej wartości funkcji
(`output_float`) z wartością po kwantyzacji i dekwantyzacji wyjścia
(`output_dequantized`), dla wszystkich 256 kodów wejściowych.

## Definicje

- **MAE** (Mean Absolute Error): średnia `|y − y_deq|` po 256 kodach
- **Max Error**: maksimum `|y − y_deq|` po 256 kodach
- **RMSE** (Root Mean Square Error): `sqrt(średnia((y − y_deq)²))`

## Wyniki

| Funkcja | MAE | Max Error | RMSE |
|---------|-----|-----------|------|
| relu | 0 | 0 | 0 |
| sigmoid | 0.0011554875 | 0.0035492794 | 0.0014292021 |
| tanh | 0.0031555515 | 0.007812245 | 0.0043765346 |

## Rozmiar tablic LUT

Każda funkcja: **256 wpisów**, **256 bajtów**, **2048 bitów** (1 bajt int8 na kod).

To jest rozmiar tablicy w pamięci / ROM, **nie** pomiar wykorzystania zasobów FPGA. Zasoby (LUT, BRAM, DSP) mierzy później Vivado.

## Przykładowe pary wejście–wyjście

### relu

Skala wyjścia `0.0625`, zero point `0`.

| q (int8) | hex wejścia | y float | q_out | hex wyjścia | y_deq | |e| |
|----------|-------------|---------|-------|-------------|-------|-----|
| -128 | 80 | 0 | 0 | 00 | 0 | 0 |
| -1 | FF | 0 | 0 | 00 | 0 | 0 |
| 0 | 00 | 0 | 0 | 00 | 0 | 0 |
| 1 | 01 | 0.0625 | 1 | 01 | 0.0625 | 0 |
| 127 | 7F | 7.9375 | 127 | 7F | 7.9375 | 0 |

### sigmoid

Skala wyjścia `0.00390625`, zero point `-128`.

| q (int8) | hex wejścia | y float | q_out | hex wyjścia | y_deq | |e| |
|----------|-------------|---------|-------|-------------|-------|-----|
| -128 | 80 | 0.00033535013 | -128 | 80 | 0 | 0.00033535013 |
| -1 | FF | 0.48438008 | -4 | FC | 0.484375 | 5.084277e-06 |
| 0 | 00 | 0.5 | 0 | 00 | 0.5 | 0 |
| 1 | 01 | 0.51561992 | 4 | 04 | 0.515625 | 5.084277e-06 |
| 127 | 7F | 0.99964303 | 127 | 7F | 0.99609375 | 0.0035492794 |
| 83 | 53 | 0.99444508 | 127 | 7F | 0.99609375 | 0.0016486747 | ← nasycenie do 127

### tanh

Skala wyjścia `0.0078125`, zero point `0`.

| q (int8) | hex wejścia | y float | q_out | hex wyjścia | y_deq | |e| |
|----------|-------------|---------|-------|-------------|-------|-----|
| -128 | 80 | -0.99999977 | -128 | 80 | -1 | 2.2507032e-07 |
| -1 | FF | -0.062418747 | -8 | F8 | -0.0625 | 8.1253252e-05 |
| 0 | 00 | 0 | 0 | 00 | 0 | 0 |
| 1 | 01 | 0.062418747 | 8 | 08 | 0.0625 | 8.1253252e-05 |
| 127 | 7F | 0.99999974 | 127 | 7F | 0.9921875 | 0.007812245 |
| 42 | 2A | 0.98955975 | 127 | 7F | 0.9921875 | 0.0026277514 | ← nasycenie do 127

## Ścieżki wykresów

- `relu`: `results/plots/relu_comparison.png`
- `sigmoid`: `results/plots/sigmoid_comparison.png`
- `tanh`: `results/plots/tanh_comparison.png`
- zestawienie metryk: `results/plots/metrics_comparison.png`
