module fir6_spec #(parameter W=32, MUTATE=0) (
    input clk, rst, valid, valid_o,
    input signed [W-1:0] x0,x1,x2,x3,x4,x5,
    input signed [2*W+2:0] y
);
    localparam [W-1:0] MIN = {1'b1,{(W-1){1'b0}}};
    wire anti = x0==-x5 && x1==-x4 && x2==-x3 && x0!=MIN && x1!=MIN && x2!=MIN;
    reg accepted, expected, first_odd, second_odd;
    always @(posedge clk) begin
        accepted <= !rst && valid;
        expected <= !rst && accepted;
        first_odd <= !rst && valid && anti;
        second_odd <= !rst && first_odd;
    end
    phase15_check #(2,MUTATE) check_p(rst,{valid_o==expected, !second_odd || y==0},
                                      {expected,second_odd && valid_o});
endmodule
