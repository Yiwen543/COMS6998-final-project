; (distinct (ite (= input.rst #b1) #b0 state.valid_s)
;           (ite (= input.rst #b1) #b0 state.valid_s))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
