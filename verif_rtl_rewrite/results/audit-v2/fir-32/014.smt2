; (let ((a!1 (distinct #b000000000000000000000000000000000000000000000000000000000000000000
;                      (ite (= input.rst #b1)
;                           #b000000000000000000000000000000000000000000000000000000000000000000
;                           (bvadd ((_ sign_extend 1) state.s0)
;                                  ((_ sign_extend 1) state.s1))))))
;   (and (= input.rst #b1) a!1))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun state.s1 () (_ BitVec 65))
(declare-fun state.s0 () (_ BitVec 65))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (= (bvadd (concat ((_ extract 64 64) state.s0) state.s0)
                     (concat ((_ extract 64 64) state.s1) state.s1))
              #b000000000000000000000000000000000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!1)))))

(check-sat)
