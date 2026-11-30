`timescale 1ns / 1ps

module sigmoid_lut #(
    parameter HEX_FILE = "results/lut/sigmoid_lut.hex"
) (
    input  wire signed [7:0] q_in,  // wejscie int8 w kodzie U2 (-128 .. 127)
    output wire signed [7:0] q_out  // wyjscie int8 w kodzie U2 (skala 1/256, zp = -128)
);

    // Pelna tablica LUT: 256 wpisow po 8 bitow ze znakiem (kod U2)
    reg signed [7:0] rom [0:255];

    // Adres pamieci: address = q_in + 128 (zanegowanie bitu znaku)
    wire [7:0] addr;
    assign addr = {~q_in[7], q_in[6:0]};

    // Inicjalizacja zawartosci ROM z pliku HEX wygenerowanego przez Sylwestra
    initial begin
        $readmemh(HEX_FILE, rom);
    end

    // Odczyt kombinacyjny z pamieci LUT
    assign q_out = rom[addr];

endmodule