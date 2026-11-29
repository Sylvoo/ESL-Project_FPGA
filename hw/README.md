# Sprzęt (FPGA / MyHDL)

Szkielet pod implementację MyHDL.

- **ReLU (wariant bazowy):** logika kombinacyjna — multiplekser po bicie znaku, równoważne `max(q, 0)`. Pełna LUT ReLU z Pythona służy wyłącznie do porównania.
- **Sigmoid i tanh (wariant bazowy):** pełne tablice LUT ładowane z HEX (`$readmemh`).

Szczegóły parametrów kwantyzacji, formatu HEX i wektorów testowych — w `docs/dla_karola.md` (generowane razem z LUT).
