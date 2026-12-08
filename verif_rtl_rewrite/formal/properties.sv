// Shared harness contract. Cycles after the first reset are checked even when
// valid is deasserted. The corruption switch is used only as a harness control.
module compare_outputs #(parameter N=1, parameter MUTATE=0) (
    input clk, rst, active,
    input [N-1:0] observed, expected
);
    always @* begin
        if ($initstate)
            assume (rst);
        else begin
            assert ((observed ^ N'(MUTATE)) == expected);
            cover (!rst && active);
        end
    end
endmodule

module fir_formal #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input signed [W-1:0] x0, x1, x2, x3, c0, c1
);
    localparam K=2*W+2;
    wire signed [K-1:0] y, expect_y;
    wire v, expect_v;
    fir_datapath #(W, VIEW == 1) dut(clk,rst,valid,x0,x1,x2,x3,c0,c1,v,y);
    generate if (VIEW == 2) begin
        fir_datapath #(W, 1) peer(clk,rst,valid,x0,x1,x2,x3,c0,c1,expect_v,expect_y);
    end else begin
        reg [K-1:0] data_q, data_qq;
        reg vq, vqq;
        // Symmetric convolution contract with full-precision signed pair sums.
        wire signed [W:0] x03 = $signed({x0[W-1],x0}) + $signed({x3[W-1],x3});
        wire signed [W:0] x12 = $signed({x1[W-1],x1}) + $signed({x2[W-1],x2});
        wire signed [2*W:0] p0 = x03 * c0;
        wire signed [2*W:0] p1 = x12 * c1;
        always @(posedge clk) begin
            data_q <= rst ? K'(0) : $signed({p0[2*W],p0}) + $signed({p1[2*W],p1});
            data_qq <= rst ? K'(0) : data_q;
            vq <= !rst && valid; vqq <= !rst && vq;
        end
        assign expect_y = data_qq;
        assign expect_v = vqq;
    end endgenerate
    compare_outputs #(K+1,MUTATE) check_outputs(clk,rst,v,{v,y},{expect_v,expect_y});
endmodule

module mcm_formal #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input [W-1:0] x
);
    localparam K=W+5;
    wire [K-1:0] y3, y7, y21, e3, e7, e21;
    wire v, ev;
    mcm_datapath #(W,VIEW == 1) dut(clk,rst,valid,x,v,y3,y7,y21);
    generate if (VIEW == 2) begin
        mcm_datapath #(W,1) peer(clk,rst,valid,x,ev,e3,e7,e21);
    end else begin
        reg [K-1:0] q3, q7, q21;
        reg vq;
        wire [K-1:0] n = K'(x);
        wire [K-1:0] group7 = (n << 3) - n;
        always @(posedge clk) begin
            vq <= !rst && valid;
            q3 <= rst ? K'(0) : n + (n << 1);
            q7 <= rst ? K'(0) : group7;
            q21 <= rst ? K'(0) : group7 + (group7 << 1);
        end
        assign {ev,e3,e7,e21} = {vq,q3,q7,q21};
    end endgenerate
    compare_outputs #(3*K+1,MUTATE) check_outputs(clk,rst,v,{v,y3,y7,y21},{ev,e3,e7,e21});
endmodule

module poly_formal #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input [W-1:0] x, a, b, c, d
);
    wire [W-1:0] y, ey;
    wire v, ev;
    poly_datapath #(W,VIEW == 1) dut(clk,rst,valid,x,a,b,c,d,v,y);
    generate if (VIEW == 2) begin
        poly_datapath #(W,1) peer(clk,rst,valid,x,a,b,c,d,ev,ey);
    end else begin
        reg [W-1:0] q, qq;
        reg vq, vqq;
        // Evaluate the same modulo-2^W polynomial before the spec delay line.
        wire [W-1:0] p1 = a*x+b;
        wire [W-1:0] p2 = p1*x+c;
        always @(posedge clk) begin
            q <= rst ? W'(0) : p2*x+d;
            qq <= rst ? W'(0) : q;
            vq <= !rst && valid; vqq <= !rst && vq;
        end
        assign {ev,ey} = {vqq,qq};
    end endgenerate
    compare_outputs #(W+1,MUTATE) check_outputs(clk,rst,v,{v,y},{ev,ey});
endmodule

module satmac_formal #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input [W-1:0] a, b, gain, bias
);
    wire [W-1:0] y, ey;
    wire v, ov, ev, eov;
    satmac_datapath #(W,VIEW == 1) dut(clk,rst,valid,a,b,gain,bias,v,ov,y);
    generate if (VIEW == 2) begin
        satmac_datapath #(W,1) peer(clk,rst,valid,a,b,gain,bias,ev,eov,ey);
    end else begin
        localparam K=2*W+1;
        wire [W:0] pair_sum = {1'b0,a} + {1'b0,b};
        wire [K-1:0] full_value = pair_sum*gain + K'(bias);
        reg [K-1:0] q;
        reg vq;
        localparam [K-1:0] MAX_PIXEL = K'({W{1'b1}});
        always @(posedge clk) begin
            q <= rst ? K'(0) : full_value;
            vq <= !rst && valid;
        end
        assign ev = vq;
        assign eov = q > MAX_PIXEL;
        assign ey = eov ? {W{1'b1}} : q[W-1:0];
    end endgenerate
    compare_outputs #(W+2,MUTATE) check_outputs(clk,rst,v && ov,{v,ov,y},{ev,eov,ey});
endmodule

module alias_formal #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] base, src, dst,
    input [W-2:0] stride_hi
);
    wire collision, fault, ec, ef;
    alias_datapath #(W,VIEW == 1) dut(clk,rst,valid,clear,base,src,dst,stride_hi,collision,fault);
    generate if (VIEW == 2) begin
        alias_datapath #(W,1) peer(clk,rst,valid,clear,base,src,dst,stride_hi,ec,ef);
    end else begin
        reg cq, fq;
        always @(posedge clk) begin
            cq <= !rst && valid && (src == dst);
            fq <= !rst && !clear && (fq || (valid && (src == dst)));
        end
        assign {ec,ef} = {cq,fq};
    end endgenerate
    compare_outputs #(2,MUTATE) check_outputs(clk,rst,collision,{collision,fault},{ec,ef});
endmodule
