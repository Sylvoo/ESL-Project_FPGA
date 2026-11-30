# ESL-Project_FPGA

Kwantyzowane funkcje aktywacji (ReLU, sigmoid, tanh) w int8.

W repozytorium są dwie części, których można użyć od razu po sklonowaniu. Tablice HEX są już w `results/lut/`.

1. **Model w Pythonie** — wzorzec int8, tablice LUT (HEX i CSV), metryki błędu oraz notatki dla zespołu.
2. **Blok sprzętowy w Verilogu** — moduł `activation_unit`. ReLU jest logiką kombinacyjną. Sigmoid i tanh czytają gotowe tablice HEX. Symulacja idzie przez Icarus Verilog. Porty pod Vivado są opisane w `hardware/README.md`.

## Parametry kwantyzacji

Wejście wspólne: skala `1/16`, zero point `0` (zakres rzeczywisty ok. −8 … 7,9375).

| Funkcja | Skala wyjścia | Zero point | Realizacja w sprzęcie |
|---------|---------------|------------|------------------------|
| ReLU    | `1/16`        | `0`        | `max(q, 0)` po bicie znaku |
| Sigmoid | `1/256`       | `−128`     | LUT `results/lut/sigmoid_lut.hex` |
| Tanh    | `1/128`       | `0`        | LUT `results/lut/tanh_lut.hex` |

Adres w tablicy to `q + 128` (linia 0 to `q = -128`). Dla każdego kodu `q` od −128 do 127 wynik sprzętu ma być bitowo równy modelowi `*_int8(q)` i bajtowi z HEX.

`activation_unit` jest synchroniczny: `q_out` pojawia się po 1 cyklu zegara. Wybór funkcji (`func_sel`):

| `func_sel` | Funkcja |
|------------|---------|
| `00`       | ReLU    |
| `01`       | Sigmoid |
| `10`       | Tanh    |
| `11`       | wyjście wymuszone na `0` |

## Struktura

```
model/          # konfiguracja, kwantyzacja, funkcje float/int8, generator LUT, analiza
hardware/       # Verilog: activation_unit, relu_int8, sigmoid_lut, tanh_lut
hw/             # krótka notatka o wariancie bazowym
tests/          # pytest (test_*.py) oraz testbenche Icarus Verilog (tb_*.v)
results/        # HEX, CSV, wykresy, raport metryk
docs/           # dla_karola.md (sprzęt), dla_kingi.md (weryfikacja i metryki)
```

- Interfejs modułu i polecenia symulacji: `hardware/README.md`
- Parametry, format HEX i pary wejście–wyjście: `docs/dla_karola.md`
- CSV, metryki i sposób sprawdzania wyniku: `docs/dla_kingi.md`

## Czego potrzeba

- Python 3.12
- Icarus Verilog (`iverilog` i `vvp` dostępne w terminalu) do symulacji sprzętu

## Model Pythona

W katalogu repozytorium, w PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
python -m model.lut_generator
python -m model.analysis
```

`pytest` sprawdza kwantyzację, model int8, zgodność LUT z tym modelem i treść notatek. Testów Verilogu nie uruchamia.

`lut_generator` zapisuje HEX i CSV w `results/lut/` oraz odświeża `docs/dla_karola.md` i `docs/dla_kingi.md`.

`analysis` zapisuje wykresy w `results/plots/`, raport `results/reports/metryki.md` i też odświeża te dwie notatki.

## Symulacja sprzętu

Polecenia odpalaj z głównego katalogu repozytorium. Moduły czytają HEX ścieżką względną `results/lut/...`.

Główny test: 768 kodów aktywacji, reset oraz nieużywane `func_sel = 11`.

```powershell
iverilog -Wall -g2005 -o sim_top.vvp hardware/relu_int8.v hardware/sigmoid_lut.v hardware/tanh_lut.v hardware/activation_unit.v tests/tb_activation_unit.v
vvp sim_top.vvp
```

Na końcu ma być linia:

```text
SUKCES: activation_unit przeszedl wszystkie testy bez bledow!
```

Testy podmodułów:

```powershell
iverilog -Wall -g2005 -o sim_hex.vvp tests/tb_hex_loader.v
vvp sim_hex.vvp

iverilog -Wall -g2005 -o sim_relu.vvp hardware/relu_int8.v tests/tb_relu.v
vvp sim_relu.vvp

iverilog -Wall -g2005 -o sim_sigmoid.vvp hardware/sigmoid_lut.v tests/tb_sigmoid.v
vvp sim_sigmoid.vvp

iverilog -Wall -g2005 -o sim_tanh.vvp hardware/tanh_lut.v tests/tb_tanh.v
vvp sim_tanh.vvp
```

Każdy z nich kończy się komunikatem `SUKCES`. Pliki `*.vvp` powstają w katalogu, z którego uruchomiono symulację, i nie wchodzą do gita.

## Uwagi

- W `.gitignore` są `.venv`, `__pycache__`, cache testów oraz produkty symulacji `*.vvp` i `*.vcd`.
- HEX, CSV, wykresy, raport metryk i `docs/dla_*.md` zostają w repozytorium. Notatek nie poprawia się ręcznie: kolejne uruchomienie generatora je nadpisuje.
- `results/lut/relu_lut.hex` służy tylko do porównania z logiką ReLU. Moduł sprzętowy tej tablicy nie ładuje.
- CSV, wykresy i `results/reports/metryki.md` nie są wejściem FPGA.
