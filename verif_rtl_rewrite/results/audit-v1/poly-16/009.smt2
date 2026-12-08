; (and (= input.rst #b1) (distinct #x0000 (ite (= input.rst #b1) #x0000 input.d)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.d () (_ BitVec 16))
(declare-fun input.rst () (_ BitVec 1))
(assert (and (= input.rst #b1) (not (or (= input.rst #b1) (= input.d #x0000)))))

(check-sat)
