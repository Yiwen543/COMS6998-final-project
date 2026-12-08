(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.valid_s () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (=> (= input.rst #b1)
               (= #b0 (ite (= input.rst #b1) #b0 state.valid_s)))))
  (not a!1)))

(check-sat)
