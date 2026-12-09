module fir6_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [31:0] x0,
  input signed [31:0] x1,
  input signed [31:0] x2,
  input signed [31:0] x3,
  input signed [31:0] x4,
  input signed [31:0] x5,
  input signed [31:0] c0,
  input signed [31:0] c1,
  input signed [31:0] c2,
  output reg valid_o,
  output reg signed [66:0] y
);
  reg signed [64:0] s0;
  reg signed [64:0] s1;
  reg signed [64:0] s2;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [32:0] phase2_w_1 = {{1{x0[31]}}, x0};
  wire [32:0] phase2_w_2 = {{1{x5[31]}}, x5};
  wire [32:0] phase2_w_3 = $signed(x0) + $signed(x5);
  wire [64:0] phase2_w_4 = {{32{phase2_w_3[32]}}, phase2_w_3};
  wire [64:0] phase2_w_5 = {{33{c0[31]}}, c0};
  wire [64:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [64:0] phase2_w_7 = phase2_w_0 ? 65'd0 : phase2_w_6;
  wire [32:0] phase2_w_8 = {{1{x1[31]}}, x1};
  wire [32:0] phase2_w_9 = {{1{x4[31]}}, x4};
  wire [32:0] phase2_w_10 = $signed(x1) + $signed(x4);
  wire [64:0] phase2_w_11 = {{32{phase2_w_10[32]}}, phase2_w_10};
  wire [64:0] phase2_w_12 = {{33{c1[31]}}, c1};
  wire [64:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [64:0] phase2_w_14 = phase2_w_0 ? 65'd0 : phase2_w_13;
  wire [32:0] phase2_w_15 = {{1{x2[31]}}, x2};
  wire [32:0] phase2_w_16 = {{1{x3[31]}}, x3};
  wire [32:0] phase2_w_17 = $signed(x2) + $signed(x3);
  wire [64:0] phase2_w_18 = {{32{phase2_w_17[32]}}, phase2_w_17};
  wire [64:0] phase2_w_19 = {{33{c2[31]}}, c2};
  wire [64:0] phase2_w_20 = $signed(phase2_w_17) * $signed(c2);
  wire [64:0] phase2_w_21 = phase2_w_0 ? 65'd0 : phase2_w_20;
  wire phase2_w_22 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_23 = phase2_w_0 ? 1'd0 : valid;
  wire [66:0] phase2_w_24 = {{2{s0[64]}}, s0};
  wire [66:0] phase2_w_25 = {{2{s1[64]}}, s1};
  wire [66:0] phase2_w_26 = $signed(s0) + $signed(s1);
  wire [66:0] phase2_w_27 = {{2{s2[64]}}, s2};
  wire [66:0] phase2_w_28 = phase2_w_26 + phase2_w_27;
  wire [66:0] phase2_w_29 = phase2_w_0 ? 67'd0 : phase2_w_28;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    s2 <= phase2_w_21;
    valid_o <= phase2_w_22;
    valid_s <= phase2_w_23;
    y <= phase2_w_29;
  end
endmodule
