; (let ((a!1 (ite (= input.rst #b1)
;                 #x00000000
;                 (bvadd (bvmul state.as_ (bvmul state.xs state.xs) state.xs)
;                        (bvmul state.bs (bvmul state.xs state.xs))
;                        (bvmul state.cs state.xs)
;                        state.ds)))
;       (a!2 (bvadd (bvmul (bvadd (bvmul state.as_ state.xs) state.bs) state.xs)
;                   state.cs)))
;   (distinct a!1
;             (ite (= input.rst #b1)
;                  #x00000000
;                  (bvadd (bvmul a!2 state.xs) state.ds))))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
