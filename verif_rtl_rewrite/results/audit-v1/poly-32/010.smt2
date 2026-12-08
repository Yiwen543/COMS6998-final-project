; (and (= input.rst #b1)
;      (distinct #x00000000 (ite (= input.rst #b1) #x00000000 input.d)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.d () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (and (= input.rst #b1) (not (or (= input.rst #b1) (= input.d #x00000000)))))

(check-sat)
