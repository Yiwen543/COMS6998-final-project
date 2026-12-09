module fir_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [31:0] x0,
  input signed [31:0] x1,
  input signed [31:0] x2,
  input signed [31:0] x3,
  input signed [31:0] c0,
  input signed [31:0] c1,
  output reg valid_o,
  output reg signed [65:0] y
);
  reg signed [64:0] s0;
  reg signed [64:0] s1;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [32:0] phase2_w_1 = {{1{x0[31]}}, x0};
  wire [32:0] phase2_w_2 = {{1{x3[31]}}, x3};
  wire [32:0] phase2_w_3 = phase2_w_1 + phase2_w_2;
  wire [64:0] phase2_w_4 = {{32{phase2_w_3[32]}}, phase2_w_3};
  wire [64:0] phase2_w_5 = {{33{c0[31]}}, c0};
  wire [64:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [64:0] phase2_w_7 = phase2_w_0 ? 65'd0 : phase2_w_6;
  wire [32:0] phase2_w_8 = {{1{x1[31]}}, x1};
  wire [32:0] phase2_w_9 = {{1{x2[31]}}, x2};
  wire [32:0] phase2_w_10 = phase2_w_8 + phase2_w_9;
  wire [64:0] phase2_w_11 = {{32{phase2_w_10[32]}}, phase2_w_10};
  wire [64:0] phase2_w_12 = {{33{c1[31]}}, c1};
  wire [64:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [64:0] phase2_w_14 = phase2_w_0 ? 65'd0 : phase2_w_13;
  wire phase2_w_15 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_16 = phase2_w_0 ? 1'd0 : valid;
  wire [65:0] phase2_w_17 = {{1{s0[64]}}, s0};
  wire [65:0] phase2_w_18 = {{1{s1[64]}}, s1};
  wire [65:0] phase2_w_19 = phase2_w_17 + phase2_w_18;
  wire [65:0] phase2_w_20 = phase2_w_0 ? 66'd0 : phase2_w_19;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    valid_o <= rst ? 1'b1 : phase2_w_15;
    valid_s <= phase2_w_16;
    y <= phase2_w_20;
  end
endmodule
