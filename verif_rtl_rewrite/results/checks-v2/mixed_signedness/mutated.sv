// Phase 1 manual A/B candidates. All registers and reset behavior are shared.
module fir_datapath #(parameter W=16, parameter REWRITE=0) (
    input clk, rst, valid,
    input signed [W-1:0] x0, x1, x2, x3, c0, c1,
    output reg valid_o,
    output reg signed [2*W+1:0] y
);
    wire signed [2*W:0] pair0, pair1;
    reg signed [2*W:0] s0, s1;
    reg valid_s;
    generate if (REWRITE) begin
        wire signed [W:0] a = $signed({x0[W-1],x0}) + $signed({x3[W-1],x3});
        wire signed [W:0] b = $signed({x1[W-1],x1}) + $signed({x2[W-1],x2});
        assign pair0 = a * $unsigned(c0);
        assign pair1 = b * c1;
    end else begin
        assign pair0 = x0 * c0 + x3 * c0;
        assign pair1 = x1 * c1 + x2 * c1;
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            s0 <= 0; s1 <= 0; y <= 0; valid_s <= 0; valid_o <= 0;
        end else begin
            s0 <= pair0; s1 <= pair1;
            y <= $signed({s0[2*W],s0}) + $signed({s1[2*W],s1});
            valid_s <= valid; valid_o <= valid_s;
        end
    end
endmodule

module mcm_datapath #(parameter W=16, parameter REWRITE=0) (
    input clk, rst, valid,
    input [W-1:0] sample_i,
    output reg valid_o,
    output reg [W+4:0] y3, y7, y21
);
    localparam K=W+5;
    wire [K-1:0] x = {{5{1'b0}},sample_i};
    wire [K-1:0] a, b, c;
    generate if (REWRITE) begin
        assign a = (x << 1) + x;
        assign b = (x << 3) - x;
        assign c = (b << 1) + b;
    end else begin
        assign a = x * K'(3);
        assign b = x * K'(7);
        assign c = x * K'(21);
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            y3 <= 0; y7 <= 0; y21 <= 0; valid_o <= 0;
        end else begin
            y3 <= a; y7 <= b; y21 <= c; valid_o <= valid;
        end
    end
endmodule

module poly_datapath #(parameter W=16, parameter REWRITE=0) (
    input clk, rst, valid,
    input [W-1:0] x, a, b, c, d,
    output reg valid_o,
    output reg [W-1:0] y
);
    reg [W-1:0] xs, as_, bs, cs, ds;
    reg valid_s;
    wire [W-1:0] value;
    generate if (REWRITE) begin
        assign value = ((as_ * xs + bs) * xs + cs) * xs + ds;
    end else begin
        wire [W-1:0] square = xs * xs;
        wire [W-1:0] cube = square * xs;
        assign value = as_ * cube + bs * square + cs * xs + ds;
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            xs <= 0; as_ <= 0; bs <= 0; cs <= 0; ds <= 0;
            y <= 0; valid_s <= 0; valid_o <= 0;
        end else begin
            xs <= x; as_ <= a; bs <= b; cs <= c; ds <= d;
            y <= value; valid_s <= valid; valid_o <= valid_s;
        end
    end
endmodule

module satmac_datapath #(parameter W=16, parameter REWRITE=0) (
    input clk, rst, valid,
    input [W-1:0] a, b, gain, bias,
    output reg valid_o, overflow,
    output reg [W-1:0] y
);
    wire [2*W:0] sum;
    generate if (REWRITE) begin
        wire [W:0] preadd = {1'b0,a} + {1'b0,b};
        assign sum = preadd * gain + {{(W+1){1'b0}},bias};
    end else begin
        assign sum = a * gain + b * gain + {{(W+1){1'b0}},bias};
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            y <= 0; overflow <= 0; valid_o <= 0;
        end else begin
            overflow <= |sum[2*W:W];
            y <= (|sum[2*W:W]) ? {W{1'b1}} : sum[W-1:0];
            valid_o <= valid;
        end
    end
endmodule

// Alias detection for a modulo-2^W address ring with a configurable odd stride.
module alias_datapath #(parameter W=16, parameter REWRITE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] base, src_index, dst_index,
    input [W-2:0] stride_hi,
    output reg collision, fault
);
    wire alias_detected;
    generate if (REWRITE) begin
        assign alias_detected = src_index == dst_index;
    end else begin
        wire [W-1:0] stride = {stride_hi,1'b1};
        wire [W-1:0] src_address = base + src_index * stride;
        wire [W-1:0] dst_address = base + dst_index * stride;
        assign alias_detected = src_address == dst_address;
    end endgenerate
    always @(posedge clk) begin
        if (rst) begin
            collision <= 0; fault <= 0;
        end else begin
            collision <= valid && alias_detected;
            if (clear) fault <= 0;
            else if (valid && alias_detected) fault <= 1;
        end
    end
endmodule
