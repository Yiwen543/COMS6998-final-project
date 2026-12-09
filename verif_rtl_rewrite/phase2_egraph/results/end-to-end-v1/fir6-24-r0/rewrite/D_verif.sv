module fir6_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [23:0] x0,
  input signed [23:0] x1,
  input signed [23:0] x2,
  input signed [23:0] x3,
  input signed [23:0] x4,
  input signed [23:0] x5,
  input signed [23:0] c0,
  input signed [23:0] c1,
  input signed [23:0] c2,
  output reg valid_o,
  output reg signed [50:0] y
);
  reg signed [48:0] s0;
  reg signed [48:0] s1;
  reg signed [48:0] s2;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [24:0] phase2_w_1 = {{1{x0[23]}}, x0};
  wire [24:0] phase2_w_2 = {{1{x5[23]}}, x5};
  wire [24:0] phase2_w_3 = phase2_w_1 + phase2_w_2;
  wire [48:0] phase2_w_4 = {{24{phase2_w_3[24]}}, phase2_w_3};
  wire [48:0] phase2_w_5 = {{25{c0[23]}}, c0};
  wire [48:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [48:0] phase2_w_7 = phase2_w_0 ? 49'd0 : phase2_w_6;
  wire [24:0] phase2_w_8 = {{1{x1[23]}}, x1};
  wire [24:0] phase2_w_9 = {{1{x4[23]}}, x4};
  wire [24:0] phase2_w_10 = phase2_w_8 + phase2_w_9;
  wire [48:0] phase2_w_11 = {{24{phase2_w_10[24]}}, phase2_w_10};
  wire [48:0] phase2_w_12 = {{25{c1[23]}}, c1};
  wire [48:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [48:0] phase2_w_14 = phase2_w_0 ? 49'd0 : phase2_w_13;
  wire [24:0] phase2_w_15 = {{1{x2[23]}}, x2};
  wire [24:0] phase2_w_16 = {{1{x3[23]}}, x3};
  wire [24:0] phase2_w_17 = phase2_w_15 + phase2_w_16;
  wire [48:0] phase2_w_18 = {{24{phase2_w_17[24]}}, phase2_w_17};
  wire [48:0] phase2_w_19 = {{25{c2[23]}}, c2};
  wire [48:0] phase2_w_20 = $signed(phase2_w_17) * $signed(c2);
  wire [48:0] phase2_w_21 = phase2_w_0 ? 49'd0 : phase2_w_20;
  wire phase2_w_22 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_23 = phase2_w_0 ? 1'd0 : valid;
  wire [50:0] phase2_w_24 = {{2{s0[48]}}, s0};
  wire [50:0] phase2_w_25 = {{2{s1[48]}}, s1};
  wire [50:0] phase2_w_26 = phase2_w_24 + phase2_w_25;
  wire [50:0] phase2_w_27 = {{2{s2[48]}}, s2};
  wire [50:0] phase2_w_28 = phase2_w_26 + phase2_w_27;
  wire [50:0] phase2_w_29 = phase2_w_0 ? 51'd0 : phase2_w_28;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    s2 <= phase2_w_21;
    valid_o <= phase2_w_22;
    valid_s <= phase2_w_23;
    y <= phase2_w_29;
  end
endmodule
