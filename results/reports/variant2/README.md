# Wariant 2 – mniejsza LUT (33 węzły) i interpolacja liniowa, ReLU jako logika

- Vivado 2026.2, układ xc7a200tfbg676-2 (Artix-7)
- Stan: synteza (bez implementacji)
- Źródła: hardware/relu_int8.v, hardware/activation_unit_v2.v
- Top module: activation_unit_v2
- Parametry top-level: SIGMOID_HEX_FILE, TANH_HEX_FILE (ścieżki bezwzględne do results/lut/*.hex)
- Log syntezy: 0 errors, 0 critical warnings, 0 warnings; dwa razy $readmem read successfully; ROM sig_nodes i tanh_nodes (32x8 w logu) zmapowane jako LUT
- Brak constraints (timing nie mierzony)

## Wyniki (domyślne ustawienia syntezy)
LUT 86, FF 8, F7 Mux 0, F8 Mux 0, CARRY4 14, BRAM 0, DSP 0, IOB 20
(suma prymitywów LUT1-LUT6: 108; Slice LUTs 86 to wartość po łączeniu LUT-ów wg raportu Vivado; mnożenie w interpolacji zrealizowane bez DSP)

## Pomiar dodatkowy (flatten_hierarchy = none)
Razem LUT 90, FF 8; u_relu 4, reszta (top) 86 LUT + 8 FF
(tablice są w jednym module, więc rozbicie nie niesie dodatkowej informacji)

## Błąd względem modelu *_int8 (test tests/test_hardware_vs_model.py, LSB)
Sigmoid: max 1, MAE 0.304688; Tanh: max 3, MAE 0.414062