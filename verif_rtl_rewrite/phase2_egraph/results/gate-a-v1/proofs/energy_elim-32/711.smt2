(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (not (= (ite (bvugt input.sample_a input.sample_b) #b1 #b0)
        (ite (bvugt input.sample_a input.sample_b) #b1 #b0))))

(check-sat)
