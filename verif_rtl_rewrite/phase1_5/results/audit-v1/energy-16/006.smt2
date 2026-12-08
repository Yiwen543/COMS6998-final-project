(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.alarm () (_ BitVec 1))
(assert (not (= state.alarm state.alarm)))

(check-sat)
