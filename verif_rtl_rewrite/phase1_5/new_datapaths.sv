// Other DUT phases remain in their frozen source file.
module energy_datapath #(parameter W=16, REWRITE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] sample_a, sample_b,
    output reg alarm, fault
);
    localparam K=2*W+2;
    wire signed [K-1:0] a = $signed({{(K-W){1'b0}},sample_a});
    wire signed [K-1:0] b = $signed({{(K-W){1'b0}},sample_b});
    wire signed [K-1:0] delta;
    generate if (REWRITE) begin
        assign delta = (a+b)*(a-b);
    end else begin
        assign delta = a*a-b*b;
    end endgenerate
    wire high_energy = delta > K'(0);
    always @(posedge clk) begin
        if (rst) begin alarm <= 0; fault <= 0; end
        else begin
            alarm <= valid && high_energy;
            if (clear) fault <= 0;
            else if (valid && high_energy) fault <= 1;
        end
    end
endmodule

module complex_datapath #(parameter W=16, REWRITE=0) (
    input clk, rst, valid,
    input signed [W-1:0] ar, ai, br, bi,
    output reg valid_o,
    output reg signed [2*W+1:0] re, im
);
    localparam K=2*W+2;
    wire signed [K-1:0] a = {{(K-W){ar[W-1]}}, ar};
    wire signed [K-1:0] b = {{(K-W){ai[W-1]}}, ai};
    wire signed [K-1:0] c = {{(K-W){br[W-1]}}, br};
    wire signed [K-1:0] d = {{(K-W){bi[W-1]}}, bi};
    wire signed [K-1:0] ac = a*c, bd = b*d;
    wire signed [K-1:0] imag;
    generate if (REWRITE) begin
        assign imag = (a+b)*(c+d)-ac-bd;
    end else begin
        assign imag = a*d+b*c;
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin valid_o <= 0; re <= 0; im <= 0; end
        else begin valid_o <= valid; re <= ac-bd; im <= imag; end
    end
endmodule

module dualgain_datapath #(parameter W=16, REWRITE=0) (
    input clk, rst, valid,
    input [W-1:0] x, y, gain,
    output reg valid_o,
    output reg signed [2*W:0] error
);
    localparam K=2*W+1;
    wire signed [K-1:0] a = $signed({{(K-W){1'b0}},x});
    wire signed [K-1:0] b = $signed({{(K-W){1'b0}},y});
    wire signed [K-1:0] g = $signed({{(K-W){1'b0}},gain});
    wire signed [K-1:0] residual;
    generate if (REWRITE) begin
        assign residual = (a-b)*g;
    end else begin
        assign residual = a*g-b*g;
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin valid_o <= 0; error <= 0; end
        else begin valid_o <= valid; error <= residual; end
    end
endmodule
