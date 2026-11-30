`timescale 1ns / 1ps

module relu_int8 (
    input  wire signed [7:0] q_in,  // wejscie int8 w kodzie U2 (-128 .. 127)
    output wire signed [7:0] q_out  // wyjscie int8: max(q_in, 0)
);

    // Logika kombinacyjna na podstawie bitu znaku (q_in[7] == 1 => ujemna)
    assign q_out = q_in[7] ? 8'sd0 : q_in;

endmodule