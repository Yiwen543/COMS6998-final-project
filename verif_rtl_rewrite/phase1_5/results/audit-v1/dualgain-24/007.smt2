(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.error () (_ BitVec 49))
(assert (not (= state.error state.error)))

(check-sat)
