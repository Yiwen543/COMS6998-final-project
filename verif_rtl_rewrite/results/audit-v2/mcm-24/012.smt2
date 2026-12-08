; (distinct state.valid_o state.valid_o)
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
