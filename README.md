# ESL-Project_FPGA

Implementacja kwantyzowanych funkcji aktywacji (ReLU, sigmoid, tanh) w int8 — model referencyjny w Pythonie oraz materiały pod MyHDL / Vivado (FPGA).

Wejście wspólne: skala `1/16`, zero point `0` (zakres rzeczywisty ok. −8 … 7,9375). Wyjścia:

| Funkcja | Skala wyjścia | Zero point |
|---------|---------------|------------|
| ReLU    | `1/16`        | `0`        |
| Sigmoid | `1/256`       | `−128`     |
| Tanh    | `1/128`       | `0`        |

## Struktura

```
model/          # konfiguracja, kwantyzacja, funkcje float/int8, LUT, analiza
tests/          # pytest
results/        # HEX, CSV, wykresy, raport metryk (generowane — zostają w repo)
hw/             # szkielet pod MyHDL (Karol)
docs/           # notatki dla Karola i Kingi
```

## Środowisko (Windows / PowerShell)

Wymagany Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Uruchomienie

```powershell
# testy
python -m pytest

# generowanie LUT (HEX/CSV), wykresów i notatek docs/
python -m model.lut_generator
python -m model.analysis
```

Cele Makefile (dla osób z `make`): `test`, `lut`, `plots`, `all`.

## Uwagi

- `.venv`, `__pycache__` i cache testów są w `.gitignore`.
- Wygenerowane HEX, CSV, wykresy i raport w `results/` oraz notatki w `docs/dla_*.md` zostają w drzewie — to materiał do przekazania zespołowi.
