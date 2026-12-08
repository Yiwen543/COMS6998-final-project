; (distinct (ite (= input.rst #b1) #x00000000 input.c)
;           (ite (= input.rst #b1) #x00000000 input.c))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
