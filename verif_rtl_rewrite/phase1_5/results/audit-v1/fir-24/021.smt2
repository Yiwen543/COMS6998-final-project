(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (=> (= input.rst #b1)
               (= #b0 (ite (= input.rst #b1) #b0 input.valid)))))
  (not a!1)))

(check-sat)
