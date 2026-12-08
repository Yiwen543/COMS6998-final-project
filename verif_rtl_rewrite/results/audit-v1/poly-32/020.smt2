; (distinct (ite (= input.rst #b1) #x00000000 input.x)
;           (ite (= input.rst #b1) #x00000000 input.x))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
