(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.error () (_ BitVec 65))
(assert (not (= state.error state.error)))

(check-sat)
