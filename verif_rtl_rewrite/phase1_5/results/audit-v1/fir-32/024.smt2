(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.s1 () (_ BitVec 65))
(declare-fun state.s0 () (_ BitVec 65))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (= #b000000000000000000000000000000000000000000000000000000000000000000
              (ite (= input.rst #b1)
                   #b000000000000000000000000000000000000000000000000000000000000000000
                   (bvadd ((_ sign_extend 1) state.s0)
                          ((_ sign_extend 1) state.s1))))))
  (not (=> (= input.rst #b1) a!1))))

(check-sat)
