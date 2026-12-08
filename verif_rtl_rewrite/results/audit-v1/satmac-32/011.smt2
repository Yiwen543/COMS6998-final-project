; (distinct state.overflow state.overflow)
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
