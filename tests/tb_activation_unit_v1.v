`timescale 1ns / 1ps

module tb_activation_unit_v1;

    localparam [1:0] FUNC_RELU    = 2'b00;
    localparam [1:0] FUNC_SIGMOID = 2'b01;
    localparam [1:0] FUNC_TANH    = 2'b10;
    localparam [1:0] FUNC_UNUSED  = 2'b11;

    reg               clk;
    reg               rst_n;
    reg  signed [7:0] q_in;
    reg         [1:0] func_sel;
    wire signed [7:0] q_out;

    // Pelne tablice referencyjne (Wariant 0) do pomiaru bledu maksymalnego i sredniego
    reg signed [7:0] ref_relu_lut    [0:255];
    reg signed [7:0] ref_sigmoid_lut [0:255];
    reg signed [7:0] ref_tanh_lut    [0:255];

    integer i;
    integer errors;
    integer abs_q_int;
    integer k_idx;
    integer exp_int;
    integer ref_int;
    integer diff;

    integer max_err_sig, sum_err_sig;
    integer max_err_tanh, sum_err_tanh;

    activation_unit_v1 dut (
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

        // 2. Test Sigmoid (256 kodow) + pomiar bledu wzgledem pelnej LUT
        for (i = -128; i <= 127; i = i + 1) begin
            abs_q_int = (i < 0) ? -i : i;
            if (abs_q_int > 127) abs_q_int = 127;

            exp_int = ref_sigmoid_lut[128 + abs_q_int];
            if (i < 0) exp_int = -exp_int;

            step_and_check(FUNC_SIGMOID, i[7:0], exp_int[7:0]);

            ref_int = ref_sigmoid_lut[i + 128];
            diff    = (q_out > ref_int) ? (q_out - ref_int) : (ref_int - q_out);
            if (diff > max_err_sig) max_err_sig = diff;
            sum_err_sig = sum_err_sig + diff;
        end

        // 3. Test Tanh (256 kodow) + pomiar bledu wzgledem pelnej LUT
        for (i = -128; i <= 127; i = i + 1) begin
            abs_q_int = (i < 0) ? -i : i;
            if (abs_q_int > 127) abs_q_int = 127;
            k_idx = abs_q_int * 2;
            if (k_idx > 127) k_idx = 127;

            exp_int = ref_sigmoid_lut[128 + k_idx];
            if (i < 0) exp_int = -exp_int;

            step_and_check(FUNC_TANH, i[7:0], exp_int[7:0]);

            ref_int = ref_tanh_lut[i + 128];
            diff    = (q_out > ref_int) ? (q_out - ref_int) : (ref_int - q_out);
            if (diff > max_err_tanh) max_err_tanh = diff;
            sum_err_tanh = sum_err_tanh + diff;
        end

        // 4. Test stanu nieuzywanego func_sel = 2'b11
        for (i = -128; i <= 127; i = i + 1) begin
            step_and_check(FUNC_UNUSED, i[7:0], 8'sd0);
        end

        $display("================================================================");
        $display("Metryki bledu Wariantu 1 vs Wariant 0 (256 kodow):");
        $display("  Sigmoid: Max Error = %0d LSB | MAE = %0f LSB", max_err_sig,  sum_err_sig  / 256.0);
        $display("  Tanh:    Max Error = %0d LSB | MAE = %0f LSB", max_err_tanh, sum_err_tanh / 256.0);
        $display("================================================================");
        if (errors == 0)
            $display("SUKCES: Wariant 1 (activation_unit_v1) przeszedl wszystkie testy!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule