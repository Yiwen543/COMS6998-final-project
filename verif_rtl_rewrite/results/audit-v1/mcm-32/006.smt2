; (let ((a!1 (distinct #b0000000000000000000000000000000000000
;                      (ite (= input.rst #b1)
;                           #b0000000000000000000000000000000000000
;                           (bvmul ((_ zero_extend 5) input.sample_i)
;                                  ((_ zero_extend 35) #b11))))))
;   (and (= input.rst #b1) a!1))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.sample_i () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (or (= input.rst #b1)
               (= (bvmul #b0000000000000000000000000000000000011
                         (concat #b00000 input.sample_i))
                  #b0000000000000000000000000000000000000))))
  (and (= input.rst #b1) (not a!1))))

(check-sat)
