module fir6_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [15:0] x0,
  input signed [15:0] x1,
  input signed [15:0] x2,
  input signed [15:0] x3,
  input signed [15:0] x4,
  input signed [15:0] x5,
  input signed [15:0] c0,
  input signed [15:0] c1,
  input signed [15:0] c2,
  output reg valid_o,
  output reg signed [34:0] y
);
  reg signed [32:0] s0;
  reg signed [32:0] s1;
  reg signed [32:0] s2;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [16:0] phase2_w_1 = {{1{x0[15]}}, x0};
  wire [16:0] phase2_w_2 = {{1{x5[15]}}, x5};
  wire [16:0] phase2_w_3 = phase2_w_1 + phase2_w_2;
  wire [32:0] phase2_w_4 = {{16{phase2_w_3[16]}}, phase2_w_3};
  wire [32:0] phase2_w_5 = {{17{c0[15]}}, c0};
  wire [32:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [32:0] phase2_w_7 = phase2_w_0 ? 33'd0 : phase2_w_6;
  wire [16:0] phase2_w_8 = {{1{x1[15]}}, x1};
  wire [16:0] phase2_w_9 = {{1{x4[15]}}, x4};
  wire [16:0] phase2_w_10 = phase2_w_8 + phase2_w_9;
  wire [32:0] phase2_w_11 = {{16{phase2_w_10[16]}}, phase2_w_10};
  wire [32:0] phase2_w_12 = {{17{c1[15]}}, c1};
  wire [32:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [32:0] phase2_w_14 = phase2_w_0 ? 33'd0 : phase2_w_13;
  wire [16:0] phase2_w_15 = {{1{x2[15]}}, x2};
  wire [16:0] phase2_w_16 = {{1{x3[15]}}, x3};
  wire [16:0] phase2_w_17 = phase2_w_15 + phase2_w_16;
  wire [32:0] phase2_w_18 = {{16{phase2_w_17[16]}}, phase2_w_17};
  wire [32:0] phase2_w_19 = {{17{c2[15]}}, c2};
  wire [32:0] phase2_w_20 = $signed(phase2_w_17) * $signed(c2);
  wire [32:0] phase2_w_21 = phase2_w_0 ? 33'd0 : phase2_w_20;
  wire phase2_w_22 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_23 = phase2_w_0 ? 1'd0 : valid;
  wire [34:0] phase2_w_24 = {{2{s0[32]}}, s0};
  wire [34:0] phase2_w_25 = {{2{s1[32]}}, s1};
  wire [34:0] phase2_w_26 = phase2_w_24 + phase2_w_25;
  wire [34:0] phase2_w_27 = {{2{s2[32]}}, s2};
  wire [34:0] phase2_w_28 = phase2_w_26 + phase2_w_27;
  wire [34:0] phase2_w_29 = phase2_w_0 ? 35'd0 : phase2_w_28;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    s2 <= phase2_w_21;
    valid_o <= phase2_w_22;
    valid_s <= phase2_w_23;
    y <= phase2_w_29;
  end
endmodule
