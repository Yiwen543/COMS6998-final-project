(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.im () (_ BitVec 66))
(assert (not (= state.im state.im)))

(check-sat)
