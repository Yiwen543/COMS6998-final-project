(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.re () (_ BitVec 34))
(assert (not (= state.re state.re)))

(check-sat)
