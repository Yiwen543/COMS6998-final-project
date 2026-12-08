; (let ((a!1 (ite (= input.rst #b1)
;                 #b0
;                 (ite (and (distinct state.valid_s #b0)
;                           (distinct input.valid #b0))
;                      #b1
;                      #b0))))
;   (and (= input.rst #b1) (distinct #b0 a!1)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.valid () (_ BitVec 1))
(declare-fun state.valid_s () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (not (and (not (= state.valid_s #b0)) (not (= input.valid #b0))))))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!1)))))

(check-sat)
