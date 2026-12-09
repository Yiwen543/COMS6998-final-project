module fir_datapath_verif (
  input clk,
  input rst,
  input valid,
  input signed [15:0] x0,
  input signed [15:0] x1,
  input signed [15:0] x2,
  input signed [15:0] x3,
  input signed [15:0] c0,
  input signed [15:0] c1,
  output reg valid_o,
  output reg signed [33:0] y
);
  reg signed [32:0] s0;
  reg signed [32:0] s1;
  reg valid_s;
  wire phase2_w_0 = rst == 1'd1;
  wire [16:0] phase2_w_1 = {{1{x0[15]}}, x0};
  wire [16:0] phase2_w_2 = {{1{x3[15]}}, x3};
  wire [16:0] phase2_w_3 = phase2_w_1 + phase2_w_2;
  wire [32:0] phase2_w_4 = {{16{phase2_w_3[16]}}, phase2_w_3};
  wire [32:0] phase2_w_5 = {{17{c0[15]}}, c0};
  wire [32:0] phase2_w_6 = $signed(phase2_w_3) * $signed(c0);
  wire [32:0] phase2_w_7 = phase2_w_0 ? 33'd0 : phase2_w_6;
  wire [16:0] phase2_w_8 = {{1{x1[15]}}, x1};
  wire [16:0] phase2_w_9 = {{1{x2[15]}}, x2};
  wire [16:0] phase2_w_10 = phase2_w_8 + phase2_w_9;
  wire [32:0] phase2_w_11 = {{16{phase2_w_10[16]}}, phase2_w_10};
  wire [32:0] phase2_w_12 = {{17{c1[15]}}, c1};
  wire [32:0] phase2_w_13 = $signed(phase2_w_10) * $signed(c1);
  wire [32:0] phase2_w_14 = phase2_w_0 ? 33'd0 : phase2_w_13;
  wire phase2_w_15 = phase2_w_0 ? 1'd0 : valid_s;
  wire phase2_w_16 = phase2_w_0 ? 1'd0 : valid;
  wire [33:0] phase2_w_17 = {{1{s0[32]}}, s0};
  wire [33:0] phase2_w_18 = {{1{s1[32]}}, s1};
  wire [33:0] phase2_w_19 = phase2_w_17 + phase2_w_18;
  wire [33:0] phase2_w_20 = phase2_w_0 ? 34'd0 : phase2_w_19;
  always @(posedge clk) begin
    s0 <= phase2_w_7;
    s1 <= phase2_w_14;
    valid_o <= phase2_w_15;
    valid_s <= phase2_w_16;
    y <= phase2_w_20;
  end
endmodule
