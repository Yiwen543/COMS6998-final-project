(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (not (= (ite (= input.rst #b1) #b0 input.valid)
        (ite (= input.rst #b1) #b0 input.valid))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
