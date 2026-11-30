# Część sprzętowa – `activation_unit` (Verilog-2005)

Blok sprzętowy realizujący bazowy wariant trzech funkcji aktywacji sieci neuronowych w reprezentacji `signed int8` (kod U2): **ReLU**, **Sigmoid** oraz **Tanh**.

## 1. Struktura plików

Kod źródłowy (syntezowalny Verilog-2005):
- `hardware/activation_unit.v` – moduł główny (top-level), multiplekser wyboru funkcji oraz rejestr wyjściowy;
- `hardware/relu_int8.v` – ReLU jako logika kombinacyjna `max(q, 0)`;
- `hardware/sigmoid_lut.v` – pełna tablica LUT (ROM 256 × 8 bitów) dla sigmoid;
- `hardware/tanh_lut.v` – pełna tablica LUT (ROM 256 × 8 bitów) dla tanh.

Pliki inicjalizacji pamięci HEX (wygenerowane przez Sylwestra):
- `results/lut/sigmoid_lut.hex` – używany przez `sigmoid_lut.v`;
- `results/lut/tanh_lut.hex` – używany przez `tanh_lut.v`;
- `results/lut/relu_lut.hex` – używany wyłącznie w testbenchu do porównania krzyżowego (nie jest wykorzystywany w sprzęcie bazowym).

Testbenche (Icarus Verilog / symulator Verilog-2005):
- `tests/tb_activation_unit.v` – główny test regresyjny całego modułu (768 przypadków aktywacji + reset + stan `2'b11`);
- `tests/tb_hex_loader.v` – weryfikacja wczytywania plików HEX i interpretacji U2;
- `tests/tb_relu.v` – test jednostkowy `relu_int8`;
- `tests/tb_sigmoid.v` – test jednostkowy `sigmoid_lut`;
- `tests/tb_tanh.v` – test jednostkowy `tanh_lut`.

---

## 2. Interfejs modułu `activation_unit`

Wariant **synchroniczny (Wariant B)** z rejestrowanym wyjściem:

| Port | Kierunek | Typ | Opis |
|---|---|---|---|
| `clk` | `input` | `wire` | Zegar systemowy (wyzwalanie zboczem narastającym) |
| `rst_n` | `input` | `wire` | Reset synchroniczny, aktywny stanem niskim (`0` zeruje `q_out` do `0`) |
| `q_in` | `input` | `wire signed [7:0]` | Wejście `int8` w kodzie U2 (`-128 .. 127`) |
| `func_sel` | `input` | `wire [1:0]` | Wybór funkcji aktywacji |
| `q_out` | `output` | `reg signed [7:0]` | Wyjście `int8` w kodzie U2 (`-128 .. 127`), latencja: 1 cykl zegara |

### Kodowanie `func_sel`

| `func_sel` | Funkcja | Realizacja sprzętowa |
|---|---|---|
| `2'b00` | ReLU | Logika kombinacyjna `q_in[7] ? 8'sd0 : q_in` |
| `2'b01` | Sigmoid | Odczyt z pełnej LUT 256 × 8 bitów (`sigmoid_lut.hex`) |
| `2'b10` | Tanh | Odczyt z pełnej LUT 256 × 8 bitów (`tanh_lut.hex`) |
| `2'b11` | Nieużywane | Wyjście wymuszone na `8'sd0` (brak zatrzasków przy syntezie) |

### Parametry modułu `activation_unit`

- `SIGMOID_HEX_FILE` (domyślnie `"results/lut/sigmoid_lut.hex"`)
- `TANH_HEX_FILE` (domyślnie `"results/lut/tanh_lut.hex"`)

---

## 3. Architektura i kontrakt danych

- **Wejście wspólne:** `signed int8`, skala `1/16 = 0.0625`, `zero_point = 0`, zakres rzeczywisty `-8.0 .. 7.9375`.
- **Wyjście ReLU:** `signed int8`, skala `1/16 = 0.0625`, `zero_point = 0`.
- **Wyjście Sigmoid:** `signed int8`, skala `1/256 = 0.00390625`, `zero_point = -128`.
- **Wyjście Tanh:** `signed int8`, skala `1/128 = 0.0078125`, `zero_point = 0`.
- **Adresowanie LUT:** `address = q_in + 128` zrealizowane sprzętowo bez sumatora poprzez zanegowanie bitu znaku: `{~q_in[7], q_in[6:0]}`.
- **Brak arytmetyki float w sprzęcie:** sigmoid i tanh korzystają wyłącznie z gotowych skwantyzowanych wartości z plików HEX (zaokrąglanie `round-half-to-even` i saturacja do `[-128, 127]` zostały wykonane na etapie generacji LUT przez Sylwestra).
- **Wersja bazowa:** bez kompresji ani optymalizacji tablic; wszystkie trzy podmoduły pracują równolegle, a wybór wyjścia realizuje multiplekser przed wspólnym rejestrem wyjściowym.

---

## 4. Instrukcja uruchomienia symulacji (Icarus Verilog)

Wszystkie polecenia należy uruchamiać **z głównego katalogu repozytorium** (ze względu na ścieżki względne do `results/lut/*.hex`).

### Główny test regresyjny (zalecany – 768 przypadków + reset + `2'b11`)

```bash
iverilog -Wall -g2005 -o sim_top.vvp hardware/relu_int8.v hardware/sigmoid_lut.v hardware/tanh_lut.v hardware/activation_unit.v tests/tb_activation_unit.v
vvp sim_top.vvp
```

### Testy jednostkowe podmodułów

```bash
# Weryfikacja loadera HEX
iverilog -Wall -g2005 -o sim_hex.vvp tests/tb_hex_loader.v
vvp sim_hex.vvp

# ReLU
iverilog -Wall -g2005 -o sim_relu.vvp hardware/relu_int8.v tests/tb_relu.v
vvp sim_relu.vvp

# Sigmoid
iverilog -Wall -g2005 -o sim_sigmoid.vvp hardware/sigmoid_lut.v tests/tb_sigmoid.v
vvp sim_sigmoid.vvp

# Tanh
iverilog -Wall -g2005 -o sim_tanh.vvp hardware/tanh_lut.v tests/tb_tanh.v
vvp sim_tanh.vvp
```