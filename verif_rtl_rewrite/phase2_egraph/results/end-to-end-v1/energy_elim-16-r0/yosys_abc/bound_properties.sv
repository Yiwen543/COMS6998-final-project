// Sample only input relationships and visible protocol state.
module threshold_protocol #(parameter W=32, MUTATE=0) (
    input clk, rst, valid, clear, alarm, fault,
    input [W-1:0] sample_a, sample_b
);
    reg equal_samples, below_reference, idle, cleared, hold_fault;
    always @(posedge clk) begin
        equal_samples <= !rst && valid && sample_a == sample_b;
        below_reference <= !rst && valid && sample_a < sample_b;
        idle <= !rst && !valid;
        cleared <= !rst && clear;
        hold_fault <= !rst && !clear && fault;
    end
    phase15_check #(5,MUTATE) check_p(rst,
        {!hold_fault || fault, !cleared || !fault, !idle || !alarm,
         !below_reference || !alarm, !equal_samples || !alarm},
        {hold_fault,cleared,idle,below_reference,equal_samples});
endmodule

module energy_elim_phase15 #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk,rst,valid,clear,
    input [W-1:0] sample_a,sample_b
);
    wire alarm,fault;
    energy_elim_datapath #(W,VIEW==1) dut(clk,rst,valid,clear,sample_a,sample_b,alarm,fault);
    generate if (VIEW==2) begin
        wire pa,pf;
        energy_elim_datapath #(W,1) peer(clk,rst,valid,clear,sample_a,sample_b,pa,pf);
        phase15_miter #(2) miter(rst,{alarm,fault},{pa,pf});
    end else begin
        threshold_protocol #(W,MUTATE) spec_p(clk,rst,valid,clear,alarm,fault,sample_a,sample_b);
    end endgenerate
endmodule

module scale_cmp_phase15 #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk,rst,valid,clear,
    input [W-1:0] sample_a,sample_b,
    input [W-2:0] gain_hi
);
    wire alarm,fault;
    scale_cmp_datapath #(W,VIEW==1) dut(clk,rst,valid,clear,sample_a,sample_b,gain_hi,alarm,fault);
    generate if (VIEW==2) begin
        wire pa,pf;
        scale_cmp_datapath #(W,1) peer(clk,rst,valid,clear,sample_a,sample_b,gain_hi,pa,pf);
        phase15_miter #(2) miter(rst,{alarm,fault},{pa,pf});
    end else begin
        threshold_protocol #(W,MUTATE) spec_p(clk,rst,valid,clear,alarm,fault,sample_a,sample_b);
    end endgenerate
endmodule
