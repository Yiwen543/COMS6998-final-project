// Step A forms share the same synchronous control protocol.
module energy_elim_datapath #(parameter W=32, REWRITE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] sample_a, sample_b,
    output reg alarm, fault
);
    localparam K=2*W+2;
    wire signed [K-1:0] a = $signed({{(K-W){1'b0}}, sample_a});
    wire signed [K-1:0] b = $signed({{(K-W){1'b0}}, sample_b});
    wire signed [K-1:0] delta = a*a-b*b;
    wire high_energy = REWRITE ? sample_a > sample_b : delta > K'(0);
    always @(posedge clk) begin
        if (rst) begin
            alarm <= 0;
            fault <= 0;
        end else begin
            alarm <= valid && high_energy;
            if (clear) fault <= 0;
            else if (valid && high_energy) fault <= 1;
        end
    end
endmodule

module scale_cmp_datapath #(parameter W=32, REWRITE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] sample_a, sample_b,
    input [W-2:0] gain_hi,
    output reg alarm, fault
);
    wire [W-1:0] gain = {gain_hi, 1'b1};
    wire [2*W-1:0] power_a = gain * sample_a;
    wire [2*W-1:0] power_b = gain * sample_b;
    wire above = REWRITE ? sample_a > sample_b : power_a > power_b;
    always @(posedge clk) begin
        if (rst) begin
            alarm <= 0;
            fault <= 0;
        end else begin
            alarm <= valid && above;
            if (clear) fault <= 0;
            else if (valid && above) fault <= 1;
        end
    end
endmodule
