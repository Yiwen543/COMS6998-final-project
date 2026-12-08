; (let ((a!1 (bvadd (bvmul (bvadd (bvmul state.as_ state.xs) state.bs) state.xs)
;                   state.cs)))
; (let ((a!2 (distinct #x00000000
;                      (ite (= input.rst #b1)
;                           #x00000000
;                           (bvadd (bvmul a!1 state.xs) state.ds)))))
;   (and (= input.rst #b1) a!2)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun state.xs () (_ BitVec 32))
(declare-fun state.as_ () (_ BitVec 32))
(declare-fun state.bs () (_ BitVec 32))
(declare-fun state.cs () (_ BitVec 32))
(declare-fun state.ds () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (or (= input.rst #b1)
               (= (bvadd state.ds
                         (bvmul state.cs state.xs)
                         (bvmul state.bs state.xs state.xs)
                         (bvmul state.as_ state.xs state.xs state.xs))
                  #x00000000))))
  (and (= input.rst #b1) (not a!1))))

(check-sat)
