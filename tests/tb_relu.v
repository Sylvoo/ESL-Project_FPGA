`timescale 1ns / 1ps

module tb_relu;

    reg  signed [7:0] q_in;
    wire signed [7:0] q_out;

    integer i;
    integer errors;

    // Instancja testowanego modulu (DUT - Device Under Test)
    relu_int8 dut (
        .q_in  (q_in),
        .q_out (q_out)
    );

    // Sprawdzenie pojedynczego przypadku z wypisem w konsoli
    task check_case;
        input signed [7:0] test_q;
        input signed [7:0] exp_q;
        begin
            q_in = test_q;
            #1; // odczekanie na propagacje logiki kombinacyjnej
            if (q_out !== exp_q) begin
                $display("[BLAD] ReLU(%4d) = %4d (0x%02h), oczekiwano %4d (0x%02h)",
                         q_in, q_out, q_out, exp_q, exp_q);
                errors = errors + 1;
            end else begin
                $display("[OK]   ReLU(%4d) = %4d (0x%02h)", q_in, q_out, q_out);
            end
        end
    endtask

    initial begin
        errors = 0;

        $display("=== Wartosci kontrolne ReLU ===");
        check_case(-8'sd128, 8'sd0);
        check_case(-8'sd1,   8'sd0);
        check_case( 8'sd0,   8'sd0);
        check_case( 8'sd1,   8'sd1);
        check_case( 8'sd127, 8'sd127);

        $display("=== Test wyczerpujacy ReLU (wszystkie 256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            q_in = i[7:0];
            #1;
            if (q_out !== ((i < 0) ? 8'sd0 : q_in)) begin
                $display("[BLAD] ReLU(%4d) = %4d, oczekiwano %4d",
                         q_in, q_out, (i < 0) ? 0 : i);
                errors = errors + 1;
            end
        end

        $display("====================================================");
        if (errors == 0)
            $display("SUKCES: ReLU przeszlo wszystkie 256 testow bez bledow!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule