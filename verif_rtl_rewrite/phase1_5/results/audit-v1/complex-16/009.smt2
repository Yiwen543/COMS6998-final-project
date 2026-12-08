(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.valid_o () (_ BitVec 1))
(assert (not (= state.valid_o state.valid_o)))

(check-sat)
