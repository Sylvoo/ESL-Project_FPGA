// Testbench pomocniczy: zapisuje wyjscia activation_unit do pliku tekstowego.
// Porownanie z modelem Python, HEX i CSV robi tests/test_hardware_vs_model.py.
//
// Format pliku: jedna linia na przypadek: "<func_sel> <q_in> <q_out>" (liczby dziesietne, ze znakiem)
// Sciezka pliku: +out=<sciezka> (domyslnie sim_outputs.txt)
// Przyklad: iverilog -g2005 -DDUT=activation_unit_v1 ...
// Uruchamiac z korzenia repozytorium (domyslne sciezki HEX sa wzgledne).

`timescale 1ns/1ps

// Testowany modul wybiera sie przez -DDUT=<nazwa>; domyslnie wariant 0.
`ifndef DUT
`define DUT activation_unit
`endif

module tb_dump_outputs;
    reg clk;
    reg rst_n;
    reg signed [7:0] q_in;
    reg [1:0] func_sel;
    wire signed [7:0] q_out;

    integer fd;
    integer fi;
    integer qi;
    reg [2047:0] out_path;

    `DUT dut (
        .clk(clk),
        .rst_n(rst_n),
        .q_in(q_in),
        .func_sel(func_sel),
        .q_out(q_out)
    );

    initial begin
        clk = 1'b0;
    end

    always begin
        #5 clk = ~clk;
    end

    initial begin
        out_path = "sim_outputs.txt";
        if ($value$plusargs("out=%s", out_path)) begin
            // sciezka z argumentu uruchomienia
        end

        fd = $fopen(out_path, "w");
        if (fd == 0) begin
            $display("BLAD: nie mozna otworzyc pliku wyjsciowego");
            $finish;
        end

        // Reset synchroniczny (aktywny stanem niskim)
        rst_n = 1'b0;
        q_in = 8'd0;
        func_sel = 2'd0;
        repeat (3) @(posedge clk);
        @(negedge clk);
        rst_n = 1'b1;

        // func_sel 0..2 to ReLU/sigmoid/tanh, 3 to stan nieuzywany
        for (fi = 0; fi < 4; fi = fi + 1) begin
            for (qi = -128; qi < 128; qi = qi + 1) begin
                @(negedge clk);
                func_sel = fi;
                q_in = qi;
                @(posedge clk);
                @(negedge clk);
                $fdisplay(fd, "%0d %0d %0d", func_sel, q_in, q_out);
            end
        end

        $fclose(fd);
        $display("Zapisano wyjscia do pliku");
        $finish;
    end
endmodule