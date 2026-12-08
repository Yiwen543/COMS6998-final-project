(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.collision () (_ BitVec 1))
(assert (not (= state.collision state.collision)))

(check-sat)
