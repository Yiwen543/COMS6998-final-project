; (let ((a!1 ((_ extract 35 0)
;              (bvsub (concat (concat #b00 input.sample_i) #b000)
;                     ((_ zero_extend 5) input.sample_i)))))
; (let ((a!2 (bvadd (concat a!1 #b0)
;                   (bvsub (concat (concat #b00 input.sample_i) #b000)
;                          ((_ zero_extend 5) input.sample_i)))))
;   (and (= input.rst #b1)
;        (distinct #b0000000000000000000000000000000000000
;                  (ite (= input.rst #b1)
;                       #b0000000000000000000000000000000000000
;                       a!2)))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.sample_i () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (concat (bvadd (bvmul #xfffffffff (concat #x0 input.sample_i))
                          (concat #b0 input.sample_i #b000))
                   #b0)))
(let ((a!2 (= (bvadd (bvmul #b1111111111111111111111111111111111111
                            (concat #b00000 input.sample_i))
                     a!1
                     (concat #b00 input.sample_i #b000))
              #b0000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!2))))))

(check-sat)
