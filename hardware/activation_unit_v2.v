`timescale 1ns / 1ps

module activation_unit_v2 #(
    parameter SIGMOID_HEX_FILE = "results/lut/sigmoid_lut.hex",
    parameter TANH_HEX_FILE    = "results/lut/tanh_lut.hex"
) (
    input  wire              clk,      // zegar systemowy
    input  wire              rst_n,    // reset synchroniczny, aktywny stanem niskim
    input  wire signed [7:0] q_in,     // wejscie int8 w kodzie U2 (-128 .. 127)
    input  wire        [1:0] func_sel, // 00=ReLU, 01=Sigmoid, 10=Tanh, 11=0
    output reg  signed [7:0] q_out     // wyjscie int8 w kodzie U2 (-128 .. 127)
);

    localparam [1:0] FUNC_RELU    = 2'b00;
    localparam [1:0] FUNC_SIGMOID = 2'b01;
    localparam [1:0] FUNC_TANH    = 2'b10;

    // Zredukowane tablice LUT: 33 wezly co 8 punktow (indeksy 0..31 -> 8*k, indeks 32 -> 255)
    reg signed [7:0] sig_nodes  [0:32];
    reg signed [7:0] tanh_nodes [0:32];

    // Inicjalizacja wezlow na etapie elaboracji z pelnych plikow HEX Sylwestra
    initial begin : init_coarse_luts
        reg signed [7:0] full_sig_tmp  [0:255];
        reg signed [7:0] full_tanh_tmp [0:255];
        integer k;

        $readmemh(SIGMOID_HEX_FILE, full_sig_tmp);
        $readmemh(TANH_HEX_FILE,    full_tanh_tmp);

        for (k = 0; k < 32; k = k + 1) begin
            sig_nodes[k]  = full_sig_tmp[k * 8];
            tanh_nodes[k] = full_tanh_tmp[k * 8];
        end
        sig_nodes[32]  = full_sig_tmp[255];
        tanh_nodes[32] = full_tanh_tmp[255];
    end

    // 1. ReLU - logika kombinacyjna max(q, 0)
    wire signed [7:0] relu_out;
    relu_int8 u_relu (
        .q_in  (q_in),
        .q_out (relu_out)
    );

    // 2. Dekodowanie adresu 0..255 na indeks przedzialu (5 bitow) i offset (3 bity)
    wire [7:0] addr;
    wire [4:0] seg_idx;
    wire [5:0] seg_idx_next;
    wire [2:0] frac;

    assign addr         = {~q_in[7], q_in[6:0]};
    assign seg_idx      = addr[7:3];
    assign seg_idx_next = {1'b0, seg_idx} + 6'd1;
    assign frac         = addr[2:0];

    // 3. Odczyt sasiednich wezlow (y0, y1) przez assign (eliminuje ostrzezenia @* w iverilog)
    wire signed [7:0] sig_y0  = sig_nodes[seg_idx];
    wire signed [7:0] sig_y1  = sig_nodes[seg_idx_next];
    wire signed [7:0] tanh_y0 = tanh_nodes[seg_idx];
    wire signed [7:0] tanh_y1 = tanh_nodes[seg_idx_next];

    wire signed [7:0] y0 = (func_sel == FUNC_TANH) ? tanh_y0 : sig_y0;
    wire signed [7:0] y1 = (func_sel == FUNC_TANH) ? tanh_y1 : sig_y1;

    // 4. Wspoldzielony tor interpolacji liniowej: y0 + round(((y1 - y0) * frac) / 8)
    // Jawne rzutowanie frac na typ signed zapobiega niejawnej konwersji na unsigned
    wire signed [8:0]  dy;
    wire signed [3:0]  frac_s;
    wire signed [12:0] prod;
    wire signed [12:0] prod_rounded;
    wire signed [9:0]  delta;
    wire signed [10:0] interp_raw;

    assign dy           = y1 - y0;
    assign frac_s       = {1'b0, frac};
    assign prod         = dy * frac_s;
    assign prod_rounded = prod + 13'sd4;
    assign delta        = prod_rounded[12:3]; // dzielenie przez 8 z zaokragleniem
    assign interp_raw   = y0 + delta;

    // Saturacja wyniku interpolacji do zakresu signed int8 [-128, 127]
    reg signed [7:0] interp_sat;
    always @(*) begin
        if (interp_raw > 11'sd127)
            interp_sat = 8'sd127;
        else if (interp_raw < -11'sd128)
            interp_sat = -8'sd128;
        else
            interp_sat = interp_raw[7:0];
    end

    // 5. Multiplekser wyboru funkcji i rejestr wyjsciowy (latencja 1 cykl)
    reg signed [7:0] mux_out;
    always @(*) begin
        case (func_sel)
            FUNC_RELU:    mux_out = relu_out;
            FUNC_SIGMOID: mux_out = interp_sat;
            FUNC_TANH:    mux_out = interp_sat;
            default:      mux_out = 8'sd0;
        endcase
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            q_out <= 8'sd0;
        end else begin
            q_out <= mux_out;
        end
    end

endmodule