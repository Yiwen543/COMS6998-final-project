; (and (= input.rst #b1)
;      (distinct #x00000000 (ite (= input.rst #b1) #x00000000 input.c)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.c () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (and (= input.rst #b1) (not (or (= input.rst #b1) (= input.c #x00000000)))))

(check-sat)
