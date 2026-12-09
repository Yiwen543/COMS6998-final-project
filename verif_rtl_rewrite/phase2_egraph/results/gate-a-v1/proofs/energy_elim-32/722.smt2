(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.fault () (_ BitVec 1))
(assert (not (= state.fault state.fault)))

(check-sat)
