; (let ((a!1 (concat (concat (concat (concat #x00000000 #b1) #b0) #b1) #b0))
;       (a!2 ((_ extract 35 0)
;              (bvsub (concat (concat #b00 input.sample_i) #b000)
;                     ((_ zero_extend 5) input.sample_i)))))
; (let ((a!3 (bvadd (concat a!2 #b0)
;                   (bvsub (concat (concat #b00 input.sample_i) #b000)
;                          ((_ zero_extend 5) input.sample_i)))))
;   (distinct (ite (= input.rst #b1)
;                  #b0000000000000000000000000000000000000
;                  (bvmul ((_ zero_extend 5) input.sample_i) (concat a!1 #b1)))
;             (ite (= input.rst #b1) #b0000000000000000000000000000000000000 a!3))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun k!414 () Bool)
(declare-fun input.rst () (_ BitVec 1))
(declare-fun input.sample_i () (_ BitVec 32))
(assert (let ((a!1 (concat (bvadd (bvmul #xfffffffff (concat #x0 input.sample_i))
                          (concat #b0 input.sample_i #b000))
                   #b0)))
(let ((a!2 (ite (= input.rst #b1)
                #b0000000000000000000000000000000000000
                (bvadd (bvmul #b1111111111111111111111111111111111111
                              (concat #b00000 input.sample_i))
                       a!1
                       (concat #b00 input.sample_i #b000)))))
(let ((a!3 (= (ite (= input.rst #b1)
                   #b0000000000000000000000000000000000000
                   (bvmul #b0000000000000000000000000000000010101
                          (concat #b00000 input.sample_i)))
              a!2)))
  (not a!3)))))
(model-del k!414)
(model-add input.rst () (_ BitVec 1) (ite k!414 #b1 (bvnot #b1)))

(check-sat)
