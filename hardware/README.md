# Część sprzętowa – `activation_unit` (Verilog-2005)

Blok sprzętowy realizujący trzy funkcje aktywacji sieci neuronowych w reprezentacji `signed int8` (kod U2): **ReLU**, **Sigmoid** oraz **Tanh**, w trzech wariantach architektonicznych (Wariant 0, Wariant 1, Wariant 2).

## 1. Wybór technologii (Verilog-2005 zamiast MyHDL)

Implementacja została wykonana bezpośrednio w standardzie **Verilog-2005 (`-g2005`)** zamiast proponowanego wstępnie MyHDL z trzech powodów:
1. Natywne wsparcie instrukcji `$readmemh` do inicjalizacji tablic pamięci z plików `.hex` wygenerowanych przez model Pythona (instrukcja ta nie ma bezpośredniego odpowiednika w MyHDL).
2. Bezpośrednia syntezowalność plików `.v` w Vivado bez dodatkowej warstwy konwersji Python → HDL i ryzyka rozbieżności składniowych.
3. Pełna kontrola nad hierarchią modułów, typami `signed` oraz brakiem zatrzasków (latches) w raportach syntezy FPGA.

---

## 2. Zestawienie wariantów architektonicznych

Wszystkie trzy warianty zachowują **identyczny interfejs portów**, **identyczne kodowanie `func_sel`** oraz **latencję dokładnie 1 cyklu zegara**:

| Wariant | Moduł top-level | Pliki źródłowe (`.v`) | Pamięć LUT | Redukcja pamięci | Błąd vs Wariant 0 (256 kodów) | Zasoby Vivado (synthesized) |
|---|---|---|---|---|---|---|
| **Wariant 0** (bazowy) | `activation_unit` | `activation_unit.v`, `relu_int8.v`, `sigmoid_lut.v`, `tanh_lut.v` | `2 × 256 × 8` bitów (4096 bitów) | 1× (baza) | Sigmoid: `0 LSB`<br>Tanh: `0 LSB` | **50 Slice LUT**, **8 FF**, 0 BRAM (domyślne)<br>57 LUT (`flatten_hierarchy=none`) |
| **Wariant 1** (symetria + wspólna LUT) | `activation_unit_v1` | `activation_unit_v1.v`, `relu_int8.v` | `1 × 128 × 7` bitów (896 bitów) | **4,57×** | Sigmoid: Max `1 LSB`, MAE `0,113 LSB`<br>Tanh: Max `1 LSB`, MAE `0,309 LSB` | *do pomiaru w Vivado* |
| **Wariant 2** (33 węzły + interpolacja) | `activation_unit_v2` | `activation_unit_v2.v`, `relu_int8.v` | `2 × 33 × 8` bitów (528 bitów) | **7,75×** | Sigmoid: Max `1 LSB`, MAE `0,305 LSB`<br>Tanh: Max `3 LSB`, MAE `0,414 LSB` | *do pomiaru w Vivado* |

> **Uwaga:** Metryki `Max Error` i `MAE` powyżej określają błąd aproksymacji sprzętu wariantów V1/V2 względem pełnych tablic referencyjnych Wariantu 0 (w jednostkach LSB wyjścia `int8`), nie błąd kwantyzacji względem arytmetyki zmiennoprzecinkowej.

### Opis architektury wariantów

- **Wariant 0 (`activation_unit`):** ReLU jako logika kombinacyjna `max(q, 0)` (`q_in[7] ? 8'sd0 : q_in`); Sigmoid i Tanh jako pełne tablice ROM 256 × 8 bitów z bezsumatorowym adresowaniem `{~q_in[7], q_in[6:0]}`.
- **Wariant 1 (`activation_unit_v1`):** Wykorzystuje symetrię nieparzystą $f(-q) \approx -f(q)$ oraz tożsamość $\sigma(x) = \frac{1}{2} + \frac{1}{2}\tanh(x/2)$. Przechowuje wyłącznie 128 nieujemnych wartości Sigmoid (`128 × 7` bitów, inicjalizowane z linii `128..255` pliku `sigmoid_lut.hex`). Dla Sigmoid adres wynosi `|q|`, dla Tanh `min(2*|q|, 127)`, a dla wejść ujemnych wynik jest negowany.
- **Wariant 2 (`activation_unit_v2`):** Przechowuje po 33 węzły próbkowania co 8 punktów (`indeksy 0..31 -> 8*k`, `indeks 32 -> 255`) dla Sigmoid i Tanh oraz współdzielony tor stałoprzecinkowej interpolacji liniowej z zaokrągleniem: $y_0 + \lfloor((y_1 - y_0) \cdot \text{frac} + 4) / 8\rfloor$ i saturacją do `[-128, 127]`.

---

## 3. Wspólny interfejs modułów (`activation_unit`, `activation_unit_v1`, `activation_unit_v2`)

| Port | Kierunek | Typ | Opis |
|---|---|---|---|
| `clk` | `input` | `wire` | Zegar systemowy (wyzwalanie zboczem narastającym) |
| `rst_n` | `input` | `wire` | Reset synchroniczny, aktywny stanem niskim (`0` zeruje `q_out` do `0`) |
| `q_in` | `input` | `wire signed [7:0]` | Wejście `int8` w kodzie U2 (`-128 .. 127`), skala `1/16`, `zp = 0` |
| `func_sel` | `input` | `wire [1:0]` | `2'b00`=ReLU, `2'b01`=Sigmoid, `2'b10`=Tanh, `2'b11`=`0` |
| `q_out` | `output` | `reg signed [7:0]` | Wyjście `int8` w kodzie U2 (`-128 .. 127`), latencja: 1 cykl zegara |

### Parametry ścieżek HEX dla syntezy w Vivado

| Wariant | Moduł top-level | Parametry `generic` do nadpisania w Vivado |
|---|---|---|
| Wariant 0 | `activation_unit` | `SIGMOID_HEX_FILE`, `TANH_HEX_FILE` |
| Wariant 1 | `activation_unit_v1` | `SIGMOID_HEX_FILE` *(jeden parametr – `tanh_lut.hex` nie jest używany)* |
| Wariant 2 | `activation_unit_v2` | `SIGMOID_HEX_FILE`, `TANH_HEX_FILE` |

---

## 4. Instrukcja uruchomienia symulacji (Icarus Verilog)

Wszystkie polecenia należy uruchamiać **z głównego katalogu repozytorium** (każde w osobnej linii — składnia kompatybilna z Windows PowerShell 5.1, CMD i Bash):

### Testy regresyjne głównych wariantów (po 768 przypadków + reset + `2'b11`)

```powershell
# Wariant 0 (bazowy)
iverilog -Wall -g2005 -o sim_v0.vvp hardware/relu_int8.v hardware/sigmoid_lut.v hardware/tanh_lut.v hardware/activation_unit.v tests/tb_activation_unit.v
vvp sim_v0.vvp

# Wariant 1 (symetria + wspólna LUT)
iverilog -Wall -g2005 -o sim_v1.vvp hardware/relu_int8.v hardware/activation_unit_v1.v tests/tb_activation_unit_v1.v
vvp sim_v1.vvp

# Wariant 2 (33 węzły + interpolacja)
iverilog -Wall -g2005 -o sim_v2.vvp hardware/relu_int8.v hardware/activation_unit_v2.v tests/tb_activation_unit_v2.v
vvp sim_v2.vvp