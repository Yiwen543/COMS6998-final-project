// Post-screen diagnostic: equivalent reference recurrences with aligned state.
module poly_aligned #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input [W-1:0] x, a, b, c, d
);
    wire dut_v;
    wire [W-1:0] dut_y;
    reg [W-1:0] x_q, a_q, b_q, c_q, d_q, ref_y;
    reg input_v, ref_v;
    wire [W-1:0] p = a_q*x_q+b_q;
    wire [W-1:0] r = p*x_q+c_q;
    poly_datapath #(W,VIEW == 1) dut(clk,rst,valid,x,a,b,c,d,dut_v,dut_y);
    always @(posedge clk) begin
        {x_q,a_q,b_q,c_q,d_q} <= rst ? {(5*W){1'b0}} : {x,a,b,c,d};
        ref_y <= rst ? W'(0) : r*x_q+d_q;
        input_v <= !rst && valid;
        ref_v <= !rst && input_v;
    end
    compare_outputs #(W+1,MUTATE) cko(clk,rst,dut_v,{dut_v,dut_y},{ref_v,ref_y});
endmodule

module satmac_aligned #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input [W-1:0] a, b, gain, bias
);
    wire dut_v, dut_ov;
    wire [W-1:0] dut_y;
    reg ref_v, ref_ov;
    reg [W-1:0] ref_y;
    localparam K=2*W+1;
    localparam [K-1:0] LIMIT=K'({W{1'b1}});
    wire [W:0] pair_sum = {1'b0,a}+{1'b0,b};
    wire [K-1:0] sum = pair_sum*gain+K'(bias);
    wire above_limit = sum > LIMIT;
    satmac_datapath #(W,VIEW == 1) dut(clk,rst,valid,a,b,gain,bias,dut_v,dut_ov,dut_y);
    always @(posedge clk) begin
        ref_v <= !rst && valid;
        ref_ov <= !rst && above_limit;
        ref_y <= rst ? W'(0) : (above_limit ? {W{1'b1}} : sum[W-1:0]);
    end
    compare_outputs #(W+2,MUTATE) cko(clk,rst,dut_v && dut_ov,
        {dut_v,dut_ov,dut_y},{ref_v,ref_ov,ref_y});
endmodule
