# ESL — funkcje aktywacji int8 (ReLU, sigmoid, tanh)

Autorzy: **Sylwester Ślusarczyk**, **Karol Szlachta**, **Kinga Olszewska**.

Projekt z przedmiotu Electronic System Level. Celem jest jeden blok cyfrowy trzech funkcji aktywacji w `signed int8` oraz porównanie dokładności z kosztem w zasobach FPGA. Zakres obejmuje model referencyjny, opis sprzętu w Verilogu-2005, symulację i syntezę. Układ nie jest uruchamiany na fizycznej płytce. Softmax jest poza zakresem.

Skrypty Pythona przygotowują wzorzec int8 i tablice wyników. Moduły w `hardware/` te funkcje odczytują albo liczą ReLU kombinacyjnie. Raport z Vivado mówi, ile blok zajmuje w układzie.

## Co jest w repozytorium

| Katalog | Zawartość |
|---------|-----------|
| `model/` | kwantyzacja, funkcje float i int8, generator LUT, metryki |
| `hardware/` | trzy warianty bloku `activation_unit` |
| `tests/` | pytest oraz testbenche Icarus Verilog |
| `results/` | HEX, CSV, wykresy, metryki, raporty syntezy |
| `docs/` | raport weryfikacji i syntezy oraz notatki do modelu |

Warianty mają ten sam interfejs i latencję jednego cyklu zegara.

| Wariant | Moduł | Idea |
|---------|-------|------|
| 0 | `activation_unit` | pełne tablice 256×8 dla sigmoid i tanh; wynik bitowo równy modelowi int8 i plikowi HEX |
| 1 | `activation_unit_v1` | symetria i wspólna tablica 128×7; błąd do 1 LSB |
| 2 | `activation_unit_v2` | 33 węzły i interpolacja liniowa; tanh do 3 LSB, najmniejsza tablica |

Liczby błędu i zasobów (Artix-7, etap syntezy): [docs/report.md](docs/report.md). Porty i szczegóły architektury: [hardware/README.md](hardware/README.md).

## Kontrakt danych

Wejście wspólne: skala `1/16`, zero point `0` (około −8 … 7,9375). Adres w tablicy to `q + 128`. Wyjście `q_out` pojawia się po jednym zboczu `clk`. Reset `rst_n` jest synchroniczny i aktywny stanem niskim.

| Funkcja | `func_sel` | Skala wyjścia | Zero point | Wariant 0 |
|---------|------------|---------------|------------|-----------|
| ReLU | `00` | `1/16` | `0` | `max(q, 0)` |
| Sigmoid | `01` | `1/256` | `−128` | `results/lut/sigmoid_lut.hex` |
| Tanh | `10` | `1/128` | `0` | `results/lut/tanh_lut.hex` |
| — | `11` | — | — | wyjście wymuszone na `0` |

`results/lut/relu_lut.hex` służy tylko do porównania z logiką ReLU. Moduł sprzętowy tej tablicy nie ładuje.

## Jak uruchomić

Potrzebny jest Python 3.12 lub nowszy oraz, do symulacji sprzętu, Icarus Verilog (`iverilog` i `vvp` w `PATH`). Polecenia odpalaj z katalogu głównego repozytorium.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
```

`pytest` sprawdza kwantyzację, model int8 i zgodność tablic z tym modelem. Gdy Icarus jest w `PATH`, porównuje też wyjście symulacji z modelem. Bez Icarusa testy sprzętowe są pomijane.

Odświeżenie tablic, wykresów i metryk (nadpisuje `docs/dla_karola.md` i `docs/dla_kingi.md`):

```powershell
python -m model.lut_generator
python -m model.analysis
```

Symulacja wariantów. Każda kończy się linią `SUKCES`:

```powershell
iverilog -Wall -g2005 -o sim_v0.vvp hardware/relu_int8.v hardware/sigmoid_lut.v hardware/tanh_lut.v hardware/activation_unit.v tests/tb_activation_unit.v
vvp sim_v0.vvp

iverilog -Wall -g2005 -o sim_v1.vvp hardware/relu_int8.v hardware/activation_unit_v1.v tests/tb_activation_unit_v1.v
vvp sim_v1.vvp

iverilog -Wall -g2005 -o sim_v2.vvp hardware/relu_int8.v hardware/activation_unit_v2.v tests/tb_activation_unit_v2.v
vvp sim_v2.vvp
```

Pliki `*.vvp` powstają lokalnie i nie wchodzą do gita. Gotowe raporty Vivado są w `results/reports/`.

## Podział pracy

- **Sylwester Ślusarczyk** — model, kwantyzacja, tablice LUT i metryki błędu.
- **Karol Szlachta** — blok w Verilogu (warianty 0–2) i symulacja.
- **Kinga Olszewska** — weryfikacja względem modelu, synteza w Vivado i raport porównawczy.
