// A reset is required only at the uninitialized formal state.
module phase15_check #(parameter N=2, MUTATE=0) (
    input rst, input [N-1:0] properties, triggers
);
    wire [N-1:0] mask = MUTATE ? (triggers & N'(1)) : N'(0);
    wire [N-1:0] observed = properties ^ mask;
    always @* begin
        if ($initstate) assume(rst);
        else assert (observed == {N{1'b1}});
    end
    for (genvar i=0; i<N; i=i+1) begin: activation
        always @* if (!$initstate) cover(triggers[i]);
    end
endmodule

// Global EC is a separate relation, with the same initial reset assumption.
module phase15_miter #(parameter N=1) (
    input rst, input [N-1:0] left, right
);
    always @* begin
        if ($initstate) assume(rst);
        else assert(left == right);
    end
endmodule

module fir_phase15 #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input signed [W-1:0] x0, x1, x2, x3, c0, c1
);
    localparam [W-1:0] MIN = {1'b1,{(W-1){1'b0}}};
    wire vo;
    wire signed [2*W+1:0] response;
    fir_datapath #(W, VIEW==1) dut(clk,rst,valid,x0,x1,x2,x3,c0,c1,vo,response);
    generate if (VIEW==2) begin
        wire vp;
        wire signed [2*W+1:0] yp;
        fir_datapath #(W,1) peer(clk,rst,valid,x0,x1,x2,x3,c0,c1,vp,yp);
        phase15_miter #(2*W+3) miter(rst,{vo,response},{vp,yp});
    end else begin
        wire anti = x0 == -x3 && x1 == -x2 && x0 != MIN && x1 != MIN;
        reg patterned, obligation, accepted, expected;
        always @(posedge clk) begin
            patterned <= !rst && valid && anti;
            obligation <= !rst && patterned;
            accepted <= !rst && valid;
            expected <= !rst && accepted;
        end
        wire special = obligation && vo;
        phase15_check #(2,MUTATE) check_p(rst,
            {vo==expected, !obligation || response==0}, {expected,special});
    end endgenerate
endmodule

module alias_phase15 #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] base, src, dst, input [W-2:0] stride_hi
);
    wire collision, fault;
    alias_datapath #(W,VIEW==1) dut(clk,rst,valid,clear,base,src,dst,stride_hi,collision,fault);
    generate if (VIEW==2) begin
        wire pc, pf;
        alias_datapath #(W,1) peer(clk,rst,valid,clear,base,src,dst,stride_hi,pc,pf);
        phase15_miter #(2) miter(rst,{collision,fault},{pc,pf});
    end else begin
        reg disjoint, idle, hold_quiet, cleared;
        // One-hop protocol checks. The sticky relation is inductive over
        // any sequence of known-benign requests since a clear/reset.
        always @(posedge clk) begin
            disjoint <= !rst && valid && src!=dst;
            idle <= !rst && !valid;
            hold_quiet <= !rst && !clear && !fault && (!valid || src!=dst);
            cleared <= !rst && clear;
        end
        phase15_check #(4,MUTATE) check_p(rst,
            {!cleared || !fault, !hold_quiet || !fault,
             !idle || !collision, !disjoint || !collision},
            {cleared,hold_quiet,idle,disjoint});
    end endgenerate
endmodule

module energy_phase15 #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid, clear,
    input [W-1:0] sample_a, sample_b
);
    wire alarm, fault;
    energy_datapath #(W,VIEW==1) dut(clk,rst,valid,clear,sample_a,sample_b,alarm,fault);
    generate if (VIEW==2) begin
        wire pa,pf;
        energy_datapath #(W,1) peer(clk,rst,valid,clear,sample_a,sample_b,pa,pf);
        phase15_miter #(2) miter(rst,{alarm,fault},{pa,pf});
    end else begin
        reg matched, silent, cleared, hold_fault;
        always @(posedge clk) begin
            matched <= !rst && valid && sample_a==sample_b;
            silent <= !rst && !valid;
            cleared <= !rst && clear;
            hold_fault <= !rst && !clear && fault;
        end
        phase15_check #(4,MUTATE) check_p(rst,
            {!hold_fault || fault, !cleared || !fault,
             !silent || !alarm, !matched || !alarm},
            {hold_fault,cleared,silent,matched});
    end endgenerate
endmodule

module complex_phase15 #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid,
    input signed [W-1:0] ar, ai, br, bi
);
    localparam [W-1:0] MIN = {1'b1,{(W-1){1'b0}}};
    wire vo;
    wire signed [2*W+1:0] re, im;
    complex_datapath #(W,VIEW==1) dut(clk,rst,valid,ar,ai,br,bi,vo,re,im);
    generate if (VIEW==2) begin
        wire pv;
        wire signed [2*W+1:0] pr, pi;
        complex_datapath #(W,1) peer(clk,rst,valid,ar,ai,br,bi,pv,pr,pi);
        phase15_miter #(4*W+5) miter(rst,{vo,re,im},{pv,pr,pi});
    end else begin
        reg conjugate, expected;
        always @(posedge clk) begin
            conjugate <= !rst && valid && ar==br && ai==-bi && ai!=MIN;
            expected <= !rst && valid;
        end
        phase15_check #(3,MUTATE) check_p(rst,
            {vo==expected, !conjugate || !re[2*W+1], !conjugate || im==0},
            {expected,conjugate && vo,conjugate && vo});
    end endgenerate
endmodule

module dualgain_phase15 #(parameter W=16, VIEW=0, MUTATE=0) (
    input clk, rst, valid, input [W-1:0] x, y, gain
);
    wire vo;
    wire signed [2*W:0] error;
    dualgain_datapath #(W,VIEW==1) dut(clk,rst,valid,x,y,gain,vo,error);
    generate if (VIEW==2) begin
        wire pv;
        wire signed [2*W:0] pe;
        dualgain_datapath #(W,1) peer(clk,rst,valid,x,y,gain,pv,pe);
        phase15_miter #(2*W+2) miter(rst,{vo,error},{pv,pe});
    end else begin
        reg matched, muted, expected;
        always @(posedge clk) begin
            matched <= !rst && valid && x==y;
            muted <= !rst && valid && gain==0;
            expected <= !rst && valid;
        end
        phase15_check #(3,MUTATE) check_p(rst,
            {vo==expected, !muted || error==0, !matched || error==0},
            {expected,muted && vo,matched && vo});
    end endgenerate
endmodule
