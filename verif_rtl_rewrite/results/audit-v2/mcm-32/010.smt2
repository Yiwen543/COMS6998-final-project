; (let ((a!1 (ite (= input.rst #b1)
;                 #b0000000000000000000000000000000000000
;                 (bvsub (concat (concat #b00 input.sample_i) #b000)
;                        ((_ zero_extend 5) input.sample_i)))))
;   (and (= input.rst #b1) (distinct #b0000000000000000000000000000000000000 a!1)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.sample_i () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (= (bvadd (bvmul #b1111111111111111111111111111111111111
                            (concat #b00000 input.sample_i))
                     (concat #b00 input.sample_i #b000))
              #b0000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!1)))))

(check-sat)
