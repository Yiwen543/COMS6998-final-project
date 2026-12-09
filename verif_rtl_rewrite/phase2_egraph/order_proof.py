"""Finite-width multiplication order lemmas certified through local CLI VCs."""
import z3

from proof_chain import RING, bit, require


def extend(value, width):
    extra = width - value.size()
    require(extra >= 0, "product operands must fit")
    return z3.ZeroExt(extra, value) if extra else value


def fits(value, used):
    return z3.ULE(value, z3.BitVecVal((1 << used)-1, value.size()))


def product_order(proof, g, x, y, width):
    """Prove exact unsigned monotonicity by accumulating the low gain bits.

    Every induction claim is a theorem about concrete prefix products. The
    local transition VC abstracts those products and checks exact
    substitution, so it only needs addition, shifting and comparison.
    """
    require(x.size() == y.size() and width >= g.size()+x.size(), "product can wrap")
    data_width = x.size()
    a, b = (extend(v,width) for v in (x,y))
    gain = z3.BitVecVal(0,width)
    p, q = gain*a, gain*b

    def invariant(left, right, coeff, bits):
        return z3.And(
            fits(left,data_width+bits), fits(right,data_width+bits),
            z3.UGT(left,right) == z3.And(coeff != 0,z3.UGT(x,y)),
            z3.UGT(right,left) == z3.And(coeff != 0,z3.UGT(y,x)),
        )

    inv = proof.check("product prefix start",invariant(p,q,gain,0))
    for k in range(g.size()):
        new_gain = extend(z3.Extract(k,0,g),width) if k+1 < g.size() else extend(g,width)
        selected = z3.Extract(k,k,g) == 1
        bump = z3.If(selected,z3.BitVecVal(1 << k,width),z3.BitVecVal(0,width))
        proof.check(f"coefficient prefix split {k}",new_gain==gain+bump)
        nz = proof.check(f"coefficient prefix nonzero {k}",
                         (new_gain!=0) == z3.Or(gain!=0,selected))

        def transition(operand, current):
            next_prod = new_gain*operand
            split_prod = (gain+bump)*operand
            summand = bump*operand
            shift = z3.If(selected,operand << k,z3.BitVecVal(0,width))
            split = proof.congruence("split coefficient at product",next_prod,split_prod)
            expand = proof.check("distribute one product term",
                                 split_prod==current+summand,tactic=RING)
            term = proof.check("one-hot coefficient product is a shift",summand==shift)
            eq = proof.check("closed prefix product update",next_prod==current+shift,
                             deps=(split,expand,term),
                             abstract=proof.isolate((next_prod,split_prod,current,summand)))
            return next_prod,eq

        p_next,p_step = transition(a,p)
        q_next,q_step = transition(b,q)
        inv = proof.check(f"product prefix bounds and order {k+1}",
                          invariant(p_next,q_next,new_gain,k+1),
                          deps=(inv,p_step,q_step,nz),
                          abstract=proof.isolate((p_next,q_next,p,q)))
        gain,p,q = new_gain,p_next,q_next
    return p,q,inv


def positive_scale(proof, gain, a, b, width):
    p,q,order = product_order(proof,gain,a,b,width)
    positive = proof.check("scale operand strictly positive",gain!=0)
    goal = proof.check("positive full-width scaling cancels from unsigned order",
                       z3.UGT(p,q)==z3.UGT(a,b),deps=(order,positive),
                       abstract=proof.isolate((p,q)))
    return bit(z3.UGT(p,q)),bit(z3.UGT(a,b)),goal, (p,q)


def square_order(proof, a,b,width):
    product_width = 2*a.size()
    require(a.size()==b.size() and width>=product_width+1, "signed square delta can wrap")
    p,ab,a_order = product_order(proof,a,a,b,width)
    ba,q,b_order = product_order(proof,b,a,b,width)
    cross = proof.check("cross-products commute",ab==ba,tactic=RING)
    cuts = proof.isolate((p,ab,ba,q))
    order = proof.check("chained nonnegative square order",z3.UGT(p,q)==z3.UGT(a,b),
                        deps=(a_order,b_order,cross),abstract=cuts)
    signed = proof.check("bounded signed difference sign agrees with unsigned order",
                         ((p-q)>0)==z3.UGT(p,q),deps=(a_order,b_order),abstract=cuts)
    together = proof.check("closed nonnegative square comparison",
                            ((p-q)>0)==z3.UGT(a,b),deps=(order,signed),abstract=cuts)
    return bit((p-q)>0),bit(z3.UGT(a,b)),together,(p,q)
