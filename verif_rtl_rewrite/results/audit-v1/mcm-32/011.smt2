; (let ((a!1 (ite (= input.rst #b1)
;                 #b0000000000000000000000000000000000000
;                 (bvsub (concat (concat #b00 input.sample_i) #b000)
;                        ((_ zero_extend 5) input.sample_i)))))
;   (distinct (ite (= input.rst #b1)
;                  #b0000000000000000000000000000000000000
;                  (bvmul ((_ zero_extend 5) input.sample_i)
;                         ((_ zero_extend 34) #b111)))
;             a!1))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun k!480 () Bool)
(declare-fun input.rst () (_ BitVec 1))
(declare-fun input.sample_i () (_ BitVec 32))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b0000000000000000000000000000000000000
                (bvadd (bvmul #b1111111111111111111111111111111111111
                              (concat #b00000 input.sample_i))
                       (concat #b00 input.sample_i #b000)))))
(let ((a!2 (= (ite (= input.rst #b1)
                   #b0000000000000000000000000000000000000
                   (bvmul #b0000000000000000000000000000000000111
                          (concat #b00000 input.sample_i)))
              a!1)))
  (not a!2))))
(model-del k!480)
(model-add input.rst () (_ BitVec 1) (ite k!480 #b1 (bvnot #b1)))

(check-sat)
