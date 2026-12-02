# Wariant 0 – pełne LUT, ReLU jako logika

- Vivado 2026.2, układ xc7a200tfbg676-2 (Artix-7)
- Stan: synteza (bez implementacji)
- Źródła: hardware/*.v z gałęzi feature/karol
- Parametry top-level: SIGMOID_HEX_FILE, TANH_HEX_FILE (ścieżki bezwzględne do results/lut/*.hex)
- Brak constraints (timing nie mierzony)

## Wyniki (domyślne ustawienia syntezy)
LUT 50, FF 8, F7 Mux 9, BRAM 0, DSP 0, IOB 20

## Rozbicie na moduły (flatten_hierarchy = none)
Razem LUT 57, FF 8; u_relu 4, u_sigmoid 24, u_tanh 20, top 9 LUT + 8 FF