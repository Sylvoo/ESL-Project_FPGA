`timescale 1ns / 1ps

module tb_sigmoid;

    reg  signed [7:0] q_in;
    wire signed [7:0] q_out;

    // Tablica referencyjna do testu wyczerpujacego 256 kodow
    reg signed [7:0] ref_lut [0:255];

    integer i;
    integer errors;

    // Instancja testowanego modulu (DUT)
    sigmoid_lut dut (
        .q_in  (q_in),
        .q_out (q_out)
    );

    // Sprawdzenie pojedynczego przypadku kontrolnego
    task check_case;
        input signed [7:0] test_q;
        input signed [7:0] exp_q;
        begin
            q_in = test_q;
            #1;
            if (q_out !== exp_q) begin
                $display("[BLAD] Sigmoid(%4d / 0x%02h) = %4d (0x%02h), oczekiwano %4d (0x%02h)",
                         q_in, q_in, q_out, q_out, exp_q, exp_q);
                errors = errors + 1;
            end else begin
                $display("[OK]   Sigmoid(%4d / 0x%02h) = %4d (0x%02h)",
                         q_in, q_in, q_out, q_out);
            end
        end
    endtask

    initial begin
        errors = 0;
        $readmemh("results/lut/sigmoid_lut.hex", ref_lut);

        $display("=== Wartosci kontrolne Sigmoid ===");
        check_case(-8'sd128, -8'sd128);
        check_case(-8'sd1,   -8'sd4);
        check_case( 8'sd0,    8'sd0);
        check_case( 8'sd1,    8'sd4);
        check_case( 8'sd83,   8'sd127);
        check_case( 8'sd127,  8'sd127);

        $display("=== Test wyczerpujacy Sigmoid (wszystkie 256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            q_in = i[7:0];
            #1;
            if (q_out !== ref_lut[i + 128]) begin
                $display("[BLAD] q=%4d (addr=%3d): q_out=%4d (0x%02h), HEX=%4d (0x%02h)",
                         q_in, i + 128, q_out, q_out, ref_lut[i + 128], ref_lut[i + 128]);
                errors = errors + 1;
            end
        end

        $display("========================================================");
        if (errors == 0)
            $display("SUKCES: Sigmoid przeszlo wszystkie 256 testow bez bledow!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule