; (distinct (ite (= input.rst #b1) #x0000 input.a)
;           (ite (= input.rst #b1) #x0000 input.a))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
