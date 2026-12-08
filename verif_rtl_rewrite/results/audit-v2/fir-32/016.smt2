; (let ((a!1 (ite (= input.rst #b1)
;                 #b000000000000000000000000000000000000000000000000000000000000000000
;                 (bvadd ((_ sign_extend 1) state.s0)
;                        ((_ sign_extend 1) state.s1)))))
;   (distinct a!1 a!1))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
