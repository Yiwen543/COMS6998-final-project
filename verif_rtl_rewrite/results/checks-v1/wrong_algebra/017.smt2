; (distinct (ite (= input.rst #b1) #b0 input.valid)
;           (ite (= input.rst #b1) #b0 input.valid))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
