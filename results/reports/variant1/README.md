# Wariant 1 – symetria funkcji i wspólna tablica (128 x 7 bitów), ReLU jako logika

- Vivado 2026.2, układ xc7a200tfbg676-2 (Artix-7)
- Stan: synteza (bez implementacji)
- Źródła: hardware/relu_int8.v, hardware/activation_unit_v1.v
- Top module: activation_unit_v1
- Parametry top-level: SIGMOID_HEX_FILE (ścieżka bezwzględna do results/lut/sigmoid_lut.hex); tanh liczony z tej samej tablicy, więc brak TANH_HEX_FILE
- Log syntezy: 0 errors, 0 critical warnings, 0 warnings; $readmem read successfully; ROM shared_rom 128x7 zmapowany jako LUT
- Brak constraints (timing nie mierzony)

## Wyniki (domyślne ustawienia syntezy)
LUT 41, FF 8, F7 Mux 3, BRAM 0, DSP 0, IOB 20
(suma prymitywów LUT1-LUT6: 45; Slice LUTs 41 to wartość po łączeniu LUT-ów wg raportu Vivado)

## Pomiar dodatkowy (flatten_hierarchy = none)
Razem LUT 45, FF 8; u_relu 4, reszta (top) 41 LUT + 8 FF
(tablica jest w jednym module, więc rozbicie nie niesie dodatkowej informacji)

## Błąd względem modelu *_int8 (test tests/test_hardware_vs_model.py, LSB)
Sigmoid: max 1, MAE 0.113281; Tanh: max 1, MAE 0.308594