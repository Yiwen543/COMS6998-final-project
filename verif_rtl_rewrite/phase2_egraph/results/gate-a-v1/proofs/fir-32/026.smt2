(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun state.s1 () (_ BitVec 65))
(declare-fun state.s0 () (_ BitVec 65))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b000000000000000000000000000000000000000000000000000000000000000000
                (bvadd ((_ sign_extend 1) state.s0)
                       ((_ sign_extend 1) state.s1)))))
  (not (= a!1 a!1))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
