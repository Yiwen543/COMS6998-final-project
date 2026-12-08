(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.y () (_ BitVec 50))
(assert (not (= state.y state.y)))

(check-sat)
