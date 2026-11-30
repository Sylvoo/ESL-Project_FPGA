`timescale 1ns / 1ps

module tb_hex_loader;

    // Pamięci 256 x 8 bitów ze znakiem (kod U2)
    reg signed [7:0] sigmoid_lut [0:255];
    reg signed [7:0] tanh_lut    [0:255];

    integer errors;

    // Zadanie pomocnicze: sprawdza zgodność adresu (q + 128) i wartości U2
    task check_lut;
        input [8*8-1:0]    func_name;
        input signed [7:0] q_val;
        input signed [7:0] read_val;
        input signed [7:0] exp_val;
        reg [7:0] addr;
        begin
            addr = {~q_val[7], q_val[6:0]}; // równoważne q_val + 128
            if (read_val !== exp_val) begin
                $display("[BLAD] %s | q=%4d (addr=%3d): odczytano %4d (0x%02h), oczekiwano %4d (0x%02h)",
                         func_name, q_val, addr, read_val, read_val, exp_val, exp_val);
                errors = errors + 1;
            end else begin
                $display("[OK]   %s | q=%4d (addr=%3d): %4d (0x%02h)",
                         func_name, q_val, addr, read_val, read_val);
            end
        end
    endtask

    initial begin
        errors = 0;

        // Wczytanie tablic z katalogu wygenerowanego przez Sylwestra
        $readmemh("results/lut/sigmoid_lut.hex", sigmoid_lut);
        $readmemh("results/lut/tanh_lut.hex",    tanh_lut);

        $display("=== Weryfikacja kontrolnych adresow Sigmoid (0, 127, 128, 129, 255) ===");
        check_lut("Sigmoid ", -8'sd128, sigmoid_lut[0],   -8'sd128);
        check_lut("Sigmoid ", -8'sd1,   sigmoid_lut[127], -8'sd4);
        check_lut("Sigmoid ",  8'sd0,   sigmoid_lut[128],  8'sd0);
        check_lut("Sigmoid ",  8'sd1,   sigmoid_lut[129],  8'sd4);
        check_lut("Sigmoid ",  8'sd127, sigmoid_lut[255],  8'sd127);

        $display("=== Weryfikacja kontrolnych adresow Tanh (0, 127, 128, 129, 255) ===");
        check_lut("Tanh    ", -8'sd128, tanh_lut[0],      -8'sd128);
        check_lut("Tanh    ", -8'sd1,   tanh_lut[127],    -8'sd8);
        check_lut("Tanh    ",  8'sd0,   tanh_lut[128],     8'sd0);
        check_lut("Tanh    ",  8'sd1,   tanh_lut[129],     8'sd8);
        check_lut("Tanh    ",  8'sd127, tanh_lut[255],     8'sd127);

        $display("======================================================================");
        if (errors == 0)
            $display("SUKCES: Pliki HEX wczytane poprawnie, wszystkie wartosci U2 zgodne!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule