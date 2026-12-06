`timescale 1ns / 1ps

module tb_activation_unit_v2;

    localparam [1:0] FUNC_RELU    = 2'b00;
    localparam [1:0] FUNC_SIGMOID = 2'b01;
    localparam [1:0] FUNC_TANH    = 2'b10;
    localparam [1:0] FUNC_UNUSED  = 2'b11;

    reg               clk;
    reg               rst_n;
    reg  signed [7:0] q_in;
    reg         [1:0] func_sel;
    wire signed [7:0] q_out;

    // Pelne tablice referencyjne (Wariant 0)
    reg signed [7:0] ref_relu_lut    [0:255];
    reg signed [7:0] ref_sigmoid_lut [0:255];
    reg signed [7:0] ref_tanh_lut    [0:255];

    integer i;
    integer errors;
    integer addr_int, seg_int, frac_int;
    integer idx0, idx1;
    integer y0_int, y1_int, dy_int, prod_int, delta_int, exp_int;
    integer ref_int, diff;

    integer max_err_sig, sum_err_sig;
    integer max_err_tanh, sum_err_tanh;

    activation_unit_v2 dut (
        .clk      (clk),
        .rst_n    (rst_n),
        .q_in     (q_in),
        .func_sel (func_sel),
        .q_out    (q_out)
    );

    initial clk = 1'b0;
    always #5 clk = ~clk;

    task step_and_check;
        input        [1:0] sel;
        input signed [7:0] test_q;
        input signed [7:0] exp_q;
        begin
            @(negedge clk);
            func_sel = sel;
            q_in     = test_q;
            @(posedge clk);
            #1;
            if (q_out !== exp_q) begin
                $display("[BLAD] sel=%b | q_in=%4d -> q_out=%4d, oczekiwano %4d",
                         sel, q_in, q_out, exp_q);
                errors = errors + 1;
            end
        end
    endtask

    initial begin
        errors       = 0;
        max_err_sig  = 0;
        sum_err_sig  = 0;
        max_err_tanh = 0;
        sum_err_tanh = 0;

        $readmemh("results/lut/relu_lut.hex",    ref_relu_lut);
        $readmemh("results/lut/sigmoid_lut.hex", ref_sigmoid_lut);
        $readmemh("results/lut/tanh_lut.hex",    ref_tanh_lut);

        // Test resetu
        rst_n    = 1'b0;
        func_sel = FUNC_RELU;
        q_in     = 8'sd127;
        @(posedge clk);
        #1;
        if (q_out !== 8'sd0) begin
            $display("[BLAD] Reset startowy nie wyzerowal q_out");
            errors = errors + 1;
        end

        @(negedge clk);
        rst_n = 1'b1;

        // 1. Test ReLU (256 kodow)
        for (i = -128; i <= 127; i = i + 1) begin
            exp_int = (i < 0) ? 0 : i;
            step_and_check(FUNC_RELU, i[7:0], exp_int[7:0]);
        end

        // 2. Test Sigmoid (256 kodow) + pomiar bledu interpolacji
        for (i = -128; i <= 127; i = i + 1) begin
            addr_int = i + 128;
            seg_int  = addr_int / 8;
            frac_int = addr_int % 8;
            idx0     = seg_int * 8;
            idx1     = (seg_int == 31) ? 255 : ((seg_int + 1) * 8);

            y0_int    = ref_sigmoid_lut[idx0];
            y1_int    = ref_sigmoid_lut[idx1];
            dy_int    = y1_int - y0_int;
            prod_int  = dy_int * frac_int + 4;
            delta_int = prod_int >>> 3;
            exp_int   = y0_int + delta_int;
            if (exp_int > 127)  exp_int = 127;
            if (exp_int < -128) exp_int = -128;

            step_and_check(FUNC_SIGMOID, i[7:0], exp_int[7:0]);

            ref_int = ref_sigmoid_lut[addr_int];
            diff    = (q_out > ref_int) ? (q_out - ref_int) : (ref_int - q_out);
            if (diff > max_err_sig) max_err_sig = diff;
            sum_err_sig = sum_err_sig + diff;
        end

        // 3. Test Tanh (256 kodow) + pomiar bledu interpolacji
        for (i = -128; i <= 127; i = i + 1) begin
            addr_int = i + 128;
            seg_int  = addr_int / 8;
            frac_int = addr_int % 8;
            idx0     = seg_int * 8;
            idx1     = (seg_int == 31) ? 255 : ((seg_int + 1) * 8);

            y0_int    = ref_tanh_lut[idx0];
            y1_int    = ref_tanh_lut[idx1];
            dy_int    = y1_int - y0_int;
            prod_int  = dy_int * frac_int + 4;
            delta_int = prod_int >>> 3;
            exp_int   = y0_int + delta_int;
            if (exp_int > 127)  exp_int = 127;
            if (exp_int < -128) exp_int = -128;

            step_and_check(FUNC_TANH, i[7:0], exp_int[7:0]);

            ref_int = ref_tanh_lut[addr_int];
            diff    = (q_out > ref_int) ? (q_out - ref_int) : (ref_int - q_out);
            if (diff > max_err_tanh) max_err_tanh = diff;
            sum_err_tanh = sum_err_tanh + diff;
        end

        // 4. Test stanu nieuzywanego func_sel = 2'b11
        for (i = -128; i <= 127; i = i + 1) begin
            step_and_check(FUNC_UNUSED, i[7:0], 8'sd0);
        end

        $display("================================================================");
        $display("Metryki bledu Wariantu 2 vs Wariant 0 (33 wezly + interpolacja):");
        $display("  Sigmoid: Max Error = %0d LSB | MAE = %0f LSB", max_err_sig,  sum_err_sig  / 256.0);
        $display("  Tanh:    Max Error = %0d LSB | MAE = %0f LSB", max_err_tanh, sum_err_tanh / 256.0);
        $display("================================================================");
        if (errors == 0)
            $display("SUKCES: Wariant 2 (activation_unit_v2) przeszedl wszystkie testy!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule