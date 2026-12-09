module fir_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [23:0] x0,
  input signed [23:0] x1,
  input signed [23:0] x2,
  input signed [23:0] x3,
  input signed [23:0] c0,
  input signed [23:0] c1,
  output reg valid_o,
  output reg signed [49:0] y
);
  reg signed [48:0] s0;
  reg signed [48:0] s1;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [24:0] phase2_w_1 = {{1{x0[23]}}, x0};
  wire [24:0] phase2_w_2 = {{1{x3[23]}}, x3};
  wire [24:0] phase2_w_3 = phase2_w_1 + phase2_w_2;
  wire [48:0] phase2_w_4 = {{24{phase2_w_3[24]}}, phase2_w_3};
  wire [48:0] phase2_w_5 = {{25{c0[23]}}, c0};
  wire [48:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [48:0] phase2_w_7 = phase2_w_0 ? 49'd0 : phase2_w_6;
  wire [24:0] phase2_w_8 = {{1{x1[23]}}, x1};
  wire [24:0] phase2_w_9 = {{1{x2[23]}}, x2};
  wire [24:0] phase2_w_10 = phase2_w_8 + phase2_w_9;
  wire [48:0] phase2_w_11 = {{24{phase2_w_10[24]}}, phase2_w_10};
  wire [48:0] phase2_w_12 = {{25{c1[23]}}, c1};
  wire [48:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [48:0] phase2_w_14 = phase2_w_0 ? 49'd0 : phase2_w_13;
  wire phase2_w_15 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_16 = phase2_w_0 ? 1'd0 : valid;
  wire [49:0] phase2_w_17 = {{1{s0[48]}}, s0};
  wire [49:0] phase2_w_18 = {{1{s1[48]}}, s1};
  wire [49:0] phase2_w_19 = phase2_w_17 + phase2_w_18;
  wire [49:0] phase2_w_20 = phase2_w_0 ? 50'd0 : phase2_w_19;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    valid_o <= phase2_w_15;
    valid_s <= phase2_w_16;
    y <= phase2_w_20;
  end
endmodule
