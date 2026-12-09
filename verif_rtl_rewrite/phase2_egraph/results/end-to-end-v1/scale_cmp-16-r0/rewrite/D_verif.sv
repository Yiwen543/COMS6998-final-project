module scale_cmp_datapath_verif (
  input clk,
  input rst,
  input valid,
  input clear,
  input [15:0] sample_a,
  input [15:0] sample_b,
  input [14:0] gain_hi,
  output reg alarm,
  output reg fault
);
  wire phase2_w_0 = rst == 1'd1;
  wire phase2_w_1 = valid != 1'd0;
  wire phase2_w_2 = sample_a > sample_b;
  wire phase2_w_3 = phase2_w_2;
  wire phase2_w_4 = phase2_w_3 != 1'd0;
  wire phase2_w_5 = phase2_w_1 && phase2_w_4;
  wire phase2_w_6 = phase2_w_5;
  wire phase2_w_7 = phase2_w_0 ? 1'd0 : phase2_w_6;
  wire phase2_w_8 = clear == 1'd1;
  wire phase2_w_9 = phase2_w_6 == 1'd1;
  wire phase2_w_10 = phase2_w_9 ? 1'd1 : fault;
  wire phase2_w_11 = phase2_w_8 ? 1'd0 : phase2_w_10;
  wire phase2_w_12 = phase2_w_0 ? 1'd0 : phase2_w_11;
  always @(posedge clk) begin
    alarm <= phase2_w_7;
    fault <= phase2_w_12;
  end
endmodule
