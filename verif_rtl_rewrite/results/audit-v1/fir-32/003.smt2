; (let ((a!1 (ite (= input.rst #b1)
;                 #b00000000000000000000000000000000000000000000000000000000000000000
;                 (bvadd (bvmul ((_ sign_extend 33) input.x0)
;                               ((_ sign_extend 33) input.c0))
;                        (bvmul ((_ sign_extend 33) input.x3)
;                               ((_ sign_extend 33) input.c0)))))
;       (a!2 (ite (= input.rst #b1)
;                 #b00000000000000000000000000000000000000000000000000000000000000000
;                 (bvmul (bvadd #b00000000000000000000000000000000000000000000000000000000000000000
;                               ((_ sign_extend 33) input.x0)
;                               ((_ sign_extend 33) input.x3))
;                        ((_ sign_extend 33) input.c0)))))
;   (distinct a!1 a!2))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
