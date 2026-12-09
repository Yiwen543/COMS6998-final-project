// Six-tap signed FIR, frozen before Step A and held out from qualification.
module fir6_datapath #(parameter W=32) (
    input clk, rst, valid,
    input signed [W-1:0] x0,x1,x2,x3,x4,x5,c0,c1,c2,
    output reg valid_o,
    output reg signed [2*W+2:0] y
);
    reg signed [2*W:0] s0,s1,s2;
    reg valid_s;
    always @(posedge clk) begin
        if (rst) begin
            s0<=0; s1<=0; s2<=0; y<=0; valid_s<=0; valid_o<=0;
        end else begin
            s0<=x0*c0+x5*c0;
            s1<=x1*c1+x4*c1;
            s2<=x2*c2+x3*c2;
            y<=s0+s1+s2;
            valid_s<=valid;
            valid_o<=valid_s;
        end
    end
endmodule
