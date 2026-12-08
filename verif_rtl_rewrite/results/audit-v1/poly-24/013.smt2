; (and (= input.rst #b1) (distinct #b0 (ite (= input.rst #b1) #b0 state.valid_s)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun state.valid_s () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (and (= input.rst #b1) (not (or (= input.rst #b1) (= state.valid_s #b0)))))

(check-sat)
