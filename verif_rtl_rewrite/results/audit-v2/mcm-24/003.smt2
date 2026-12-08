; (let ((a!1 (concat (concat (concat (concat #x000000 #b1) #b0) #b1) #b0)))
; (let ((a!2 (distinct #b00000000000000000000000000000
;                      (ite (= input.rst #b1)
;                           #b00000000000000000000000000000
;                           (bvmul ((_ zero_extend 5) input.sample_i)
;                                  (concat a!1 #b1))))))
;   (and (= input.rst #b1) a!2)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.sample_i () (_ BitVec 24))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (or (= input.rst #b1)
               (= (bvmul #b00000000000000000000000010101
                         (concat #b00000 input.sample_i))
                  #b00000000000000000000000000000))))
  (and (= input.rst #b1) (not a!1))))

(check-sat)
