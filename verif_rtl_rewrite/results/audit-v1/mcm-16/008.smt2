; (let ((a!1 (ite (= input.rst #b1)
;                 #b000000000000000000000
;                 (bvadd (concat (concat #x0 input.sample_i) #b0)
;                        ((_ zero_extend 5) input.sample_i)))))
;   (distinct (ite (= input.rst #b1)
;                  #b000000000000000000000
;                  (bvmul ((_ zero_extend 5) input.sample_i)
;                         ((_ zero_extend 19) #b11)))
;             a!1))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun k!305 () Bool)
(declare-fun input.rst () (_ BitVec 1))
(declare-fun input.sample_i () (_ BitVec 16))
(assert (let ((a!1 (= (ite (= input.rst #b1)
                   #b000000000000000000000
                   (bvmul #b000000000000000000011
                          (concat #b00000 input.sample_i)))
              (ite (= input.rst #b1)
                   #b000000000000000000000
                   (bvadd (concat #b00000 input.sample_i)
                          (concat #x0 input.sample_i #b0))))))
  (not a!1)))
(model-del k!305)
(model-add input.rst () (_ BitVec 1) (ite k!305 #b1 (bvnot #b1)))

(check-sat)
