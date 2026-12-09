module fir6_phase15 #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk,rst,valid,
    input signed [W-1:0] x0,x1,x2,x3,x4,x5,c0,c1,c2
);
    wire v;
    wire signed [2*W+2:0] y;
    fir6_datapath_verif dut(clk,rst,valid,x0,x1,x2,x3,x4,x5,c0,c1,c2,v,y);
    generate if (VIEW==2) begin
        wire pv;
        wire signed [2*W+2:0] py;
        fir6_datapath_verif peer(clk,rst,valid,x0,x1,x2,x3,x4,x5,c0,c1,c2,pv,py);
        phase15_miter #(2*W+4) miter(rst,{v,y},{pv,py});
    end else begin
        fir6_spec #(W,MUTATE) spec_p(clk,rst,valid,v,x0,x1,x2,x3,x4,x5,y);
    end endgenerate
endmodule
