`timescale 1ns / 1ps

module activation_unit #(
    parameter SIGMOID_HEX_FILE = "results/lut/sigmoid_lut.hex",
    parameter TANH_HEX_FILE    = "results/lut/tanh_lut.hex"
) (
    input  wire              clk,      // zegar systemowy
    input  wire              rst_n,    // reset synchroniczny, aktywny stanem niskim (0 = reset)
    input  wire signed [7:0] q_in,     // wejscie int8 w kodzie U2 (-128 .. 127)
    input  wire        [1:0] func_sel, // wybor funkcji: 00=ReLU, 01=Sigmoid, 10=Tanh, 11=0
    output reg  signed [7:0] q_out     // wyjscie int8 w kodzie U2 (-128 .. 127)
);

    // Kodowanie wyboru funkcji aktywacji
    localparam [1:0] FUNC_RELU    = 2'b00;
    localparam [1:0] FUNC_SIGMOID = 2'b01;
    localparam [1:0] FUNC_TANH    = 2'b10;

    // Sygnaly wyjsciowe z poszczegolnych podmodulow (wszystkie signed int8)
    wire signed [7:0] relu_out;
    wire signed [7:0] sigmoid_out;
    wire signed [7:0] tanh_out;
    reg  signed [7:0] mux_out;

    // 1. ReLU - logika kombinacyjna max(q, 0)
    relu_int8 u_relu (
        .q_in  (q_in),
        .q_out (relu_out)
    );

    // 2. Sigmoid - pelna LUT 256 x 8 bitow
    sigmoid_lut #(
        .HEX_FILE (SIGMOID_HEX_FILE)
    ) u_sigmoid (
        .q_in  (q_in),
        .q_out (sigmoid_out)
    );

    // 3. Tanh - pelna LUT 256 x 8 bitow
    tanh_lut #(
        .HEX_FILE (TANH_HEX_FILE)
    ) u_tanh (
        .q_in  (q_in),
        .q_out (tanh_out)
    );

    // Multiplekser wyboru funkcji aktywacji (logika kombinacyjna)
    always @(*) begin
        case (func_sel)
            FUNC_RELU:    mux_out = relu_out;
            FUNC_SIGMOID: mux_out = sigmoid_out;
            FUNC_TANH:    mux_out = tanh_out;
            default:      mux_out = 8'sd0;
        endcase
    end

    // Rejestr wyjsciowy (Wariant B - synchroniczny, latencja 1 cykl zegara)
    always @(posedge clk) begin
        if (!rst_n) begin
            q_out <= 8'sd0;
        end else begin
            q_out <= mux_out;
        end
    end

endmodule