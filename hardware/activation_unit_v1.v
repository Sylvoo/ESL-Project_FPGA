`timescale 1ns / 1ps

module activation_unit_v1 #(
    parameter SIGMOID_HEX_FILE = "results/lut/sigmoid_lut.hex"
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

    // Wspolna tablica LUT dla polowki nieujemnej (k = 0 .. 127, wartosci 0 .. 127)
    reg [6:0] shared_rom [0:127];

    // Inicjalizacja na etapie elaboracji z gornej polowy sigmoid_lut.hex (indeksy 128..255)
    initial begin : init_shared_lut
        reg signed [7:0] full_sigmoid_tmp [0:255];
        integer idx;
        $readmemh(SIGMOID_HEX_FILE, full_sigmoid_tmp);
        for (idx = 0; idx < 128; idx = idx + 1) begin
            shared_rom[idx] = full_sigmoid_tmp[128 + idx][6:0];
        end
    end

    // 1. ReLU - logika kombinacyjna max(q, 0)
    wire signed [7:0] relu_out;
    relu_int8 u_relu (
        .q_in  (q_in),
        .q_out (relu_out)
    );

    // 2. Wyznaczenie znaku i modulu |q_in| z nasyceniem do 127 (dla q_in = -128)
    wire       sign_bit;
    wire [7:0] abs_q;
    wire [6:0] abs_q_clamped;

    assign sign_bit      = q_in[7];
    assign abs_q         = sign_bit ? (~q_in + 8'd1) : q_in;
    assign abs_q_clamped = abs_q[7] ? 7'd127 : abs_q[6:0];

    // 3. Adresowanie wspolnej tablicy:
    //    - Sigmoid: k = |q|
    //    - Tanh:    k = min(2 * |q|, 127)
    reg [6:0] shared_addr;
    always @(*) begin
        if (func_sel == FUNC_TANH) begin
            shared_addr = abs_q_clamped[6] ? 7'd127 : {abs_q_clamped[5:0], 1'b0};
        end else begin
            shared_addr = abs_q_clamped;
        end
    end

    // 4. Odczyt ze wspolnej LUT i odtworzenie znaku (symetria nieparzysta)
    wire        [6:0] lut_mag;
    wire signed [7:0] lut_mag_ext;
    wire signed [7:0] sym_out;

    assign lut_mag     = shared_rom[shared_addr];
    assign lut_mag_ext = {1'b0, lut_mag};
    assign sym_out     = sign_bit ? -lut_mag_ext : lut_mag_ext;

    // 5. Multiplekser wyboru funkcji i rejestr wyjsciowy (latencja 1 cykl)
    reg signed [7:0] mux_out;
    always @(*) begin
        case (func_sel)
            FUNC_RELU:    mux_out = relu_out;
            FUNC_SIGMOID: mux_out = sym_out;
            FUNC_TANH:    mux_out = sym_out;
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