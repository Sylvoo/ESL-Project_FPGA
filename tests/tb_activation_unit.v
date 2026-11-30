`timescale 1ns / 1ps

module tb_activation_unit;

    // Kodowanie wyboru funkcji (zgodne z activation_unit)
    localparam [1:0] FUNC_RELU    = 2'b00;
    localparam [1:0] FUNC_SIGMOID = 2'b01;
    localparam [1:0] FUNC_TANH    = 2'b10;
    localparam [1:0] FUNC_UNUSED  = 2'b11;

    // Sygnaly polaczone z DUT
    reg               clk;
    reg               rst_n;
    reg  signed [7:0] q_in;
    reg         [1:0] func_sel;
    wire signed [7:0] q_out;

    // Tablice referencyjne wczytane z plikow HEX Sylwestra
    reg signed [7:0] ref_relu_lut    [0:255];
    reg signed [7:0] ref_sigmoid_lut [0:255];
    reg signed [7:0] ref_tanh_lut    [0:255];

    integer i;
    integer errors;
    integer tested_cases;
    reg signed [7:0] exp_relu;

    // Instancja glownego, zintegrowanego modulu (DUT)
    activation_unit dut (
        .clk      (clk),
        .rst_n    (rst_n),
        .q_in     (q_in),
        .func_sel (func_sel),
        .q_out    (q_out)
    );

    // Generator zegara 100 MHz (okres 10 ns)
    initial clk = 1'b0;
    always #5 clk = ~clk;

    // Zadanie pomocnicze: podaje wejscie na negedge, sprawdza wyjscie po posedge
    task apply_and_check;
        input        [1:0] sel;
        input signed [7:0] test_q;
        input signed [7:0] exp_q;
        input              verbose;
        begin
            @(negedge clk);
            func_sel = sel;
            q_in     = test_q;

            @(posedge clk);
            #1;
            if (q_out !== exp_q) begin
                $display("[BLAD] sel=%b | q_in=%4d (0x%02h) -> q_out=%4d (0x%02h), oczekiwano %4d (0x%02h)",
                         sel, q_in, q_in, q_out, q_out, exp_q, exp_q);
                errors = errors + 1;
            end else if (verbose) begin
                $display("[OK]   sel=%b | q_in=%4d (0x%02h) -> q_out=%4d (0x%02h)",
                         sel, q_in, q_in, q_out, q_out);
            end
        end
    endtask

    initial begin
        errors       = 0;
        tested_cases = 0;
        rst_n        = 1'b0;
        func_sel     = FUNC_RELU;
        q_in         = 8'sd0;

        // Wczytanie tablic referencyjnych HEX
        $readmemh("results/lut/relu_lut.hex",    ref_relu_lut);
        $readmemh("results/lut/sigmoid_lut.hex", ref_sigmoid_lut);
        $readmemh("results/lut/tanh_lut.hex",    ref_tanh_lut);

        // -----------------------------------------------------------------
        // 1. Test resetu poczatkowego (przy niezerowym wejsciu)
        // -----------------------------------------------------------------
        $display("=== 1. Test resetu synchronicznego (rst_n = 0) ===");
        @(negedge clk);
        rst_n    = 1'b0;
        func_sel = FUNC_RELU;
        q_in     = 8'sd127;
        @(posedge clk);
        #1;
        if (q_out !== 8'sd0) begin
            $display("[BLAD] Reset startowy: q_out=%4d (0x%02h), oczekiwano 0", q_out, q_out);
            errors = errors + 1;
        end else begin
            $display("[OK]   Reset startowy wymusil q_out = 0");
        end

        // Zwolnienie resetu
        @(negedge clk);
        rst_n = 1'b1;

        // -----------------------------------------------------------------
        // 2. Wartosci kontrolne (17 przypadkow ze specyfikacji)
        // -----------------------------------------------------------------
        $display("=== 2. Wartosci kontrolne (ReLU, Sigmoid, Tanh) ===");
        apply_and_check(FUNC_RELU,    -8'sd128,  8'sd0,    1'b1);
        apply_and_check(FUNC_RELU,    -8'sd1,    8'sd0,    1'b1);
        apply_and_check(FUNC_RELU,     8'sd0,    8'sd0,    1'b1);
        apply_and_check(FUNC_RELU,     8'sd1,    8'sd1,    1'b1);
        apply_and_check(FUNC_RELU,     8'sd127,  8'sd127,  1'b1);

        apply_and_check(FUNC_SIGMOID, -8'sd128, -8'sd128,  1'b1);
        apply_and_check(FUNC_SIGMOID, -8'sd1,   -8'sd4,    1'b1);
        apply_and_check(FUNC_SIGMOID,  8'sd0,    8'sd0,    1'b1);
        apply_and_check(FUNC_SIGMOID,  8'sd1,    8'sd4,    1'b1);
        apply_and_check(FUNC_SIGMOID,  8'sd83,   8'sd127,  1'b1);
        apply_and_check(FUNC_SIGMOID,  8'sd127,  8'sd127,  1'b1);

        apply_and_check(FUNC_TANH,    -8'sd128, -8'sd128,  1'b1);
        apply_and_check(FUNC_TANH,    -8'sd1,   -8'sd8,    1'b1);
        apply_and_check(FUNC_TANH,     8'sd0,    8'sd0,    1'b1);
        apply_and_check(FUNC_TANH,     8'sd1,    8'sd8,    1'b1);
        apply_and_check(FUNC_TANH,     8'sd42,   8'sd127,  1'b1);
        apply_and_check(FUNC_TANH,     8'sd127,  8'sd127,  1'b1);

        // -----------------------------------------------------------------
        // 3. Test wyczerpujacy: 256 x 3 = 768 przypadkow
        // -----------------------------------------------------------------
        $display("=== 3. Test wyczerpujacy: ReLU (256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            if (i < 0)
                exp_relu = 8'sd0;
            else
                exp_relu = i[7:0];

            // Sprawdzenie DUT wzgledem max(q, 0)
            apply_and_check(FUNC_RELU, i[7:0], exp_relu, 1'b0);

            // Dodatkowe porownanie krzyzowe z relu_lut.hex Sylwestra
            if (q_out !== ref_relu_lut[i + 128]) begin
                $display("[BLAD] Rozbieznosc ReLU vs relu_lut.hex dla q=%4d: DUT=%4d, HEX=%4d",
                         i, q_out, ref_relu_lut[i + 128]);
                errors = errors + 1;
            end
            tested_cases = tested_cases + 1;
        end

        $display("=== 4. Test wyczerpujacy: Sigmoid (256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            apply_and_check(FUNC_SIGMOID, i[7:0], ref_sigmoid_lut[i + 128], 1'b0);
            tested_cases = tested_cases + 1;
        end

        $display("=== 5. Test wyczerpujacy: Tanh (256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            apply_and_check(FUNC_TANH, i[7:0], ref_tanh_lut[i + 128], 1'b0);
            tested_cases = tested_cases + 1;
        end

        // -----------------------------------------------------------------
        // 4. Test stanu nieuzywanego func_sel = 2'b11 (256 kodow -> zawsze 0)
        // -----------------------------------------------------------------
        $display("=== 6. Test stanu nieuzywanego func_sel = 2'b11 (256 kodow) ===");
        for (i = -128; i <= 127; i = i + 1) begin
            apply_and_check(FUNC_UNUSED, i[7:0], 8'sd0, 1'b0);
        end

        // -----------------------------------------------------------------
        // 5. Test resetu w trakcie pracy (wyzerowanie niezerowego wyjscia)
        // -----------------------------------------------------------------
        $display("=== 7. Test resetu w trakcie pracy ===");
        apply_and_check(FUNC_RELU, 8'sd127, 8'sd127, 1'b0);
        @(negedge clk);
        rst_n = 1'b0;
        @(posedge clk);
        #1;
        if (q_out !== 8'sd0) begin
            $display("[BLAD] Reset w trakcie pracy: q_out=%4d (0x%02h), oczekiwano 0", q_out, q_out);
            errors = errors + 1;
        end else begin
            $display("[OK]   Reset w trakcie pracy wyzerowal q_out z 127 do 0");
        end

        // -----------------------------------------------------------------
        // Podsumowanie
        // -----------------------------------------------------------------
        $display("================================================================");
        $display("Przetestowano wyczerpujaco przypadkow aktywacji: %0d (oczekiwano 768)", tested_cases);
        if (errors == 0 && tested_cases == 768)
            $display("SUKCES: activation_unit przeszedl wszystkie testy bez bledow!");
        else
            $display("PORAZKA: Liczba bledow: %0d", errors);

        $finish;
    end

endmodule