; (let ((a!1 (bvadd (bvmul ((_ zero_extend 33) input.a)
;                          ((_ zero_extend 33) input.gain))
;                   (bvmul ((_ zero_extend 33) input.b)
;                          ((_ zero_extend 33) input.gain))
;                   ((_ zero_extend 33) input.bias))))
; (let ((a!2 (= (ite (distinct ((_ extract 64 32) a!1)
;                              #b000000000000000000000000000000000)
;                    #b1
;                    #b0)
;               #b1)))
; (let ((a!3 (distinct #x00000000
;                      (ite (= input.rst #b1)
;                           #x00000000
;                           (ite a!2 #xffffffff ((_ extract 31 0) a!1))))))
;   (and (= input.rst #b1) a!3))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.gain () (_ BitVec 32))
(declare-fun input.b () (_ BitVec 32))
(declare-fun input.a () (_ BitVec 32))
(declare-fun input.bias () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 ((_ extract 64 32)
             (bvadd (concat #b000000000000000000000000000000000 input.bias)
                    (bvmul (concat #b000000000000000000000000000000000 input.a)
                           (concat #b000000000000000000000000000000000
                                   input.gain))
                    (bvmul (concat #b000000000000000000000000000000000 input.b)
                           (concat #b000000000000000000000000000000000
                                   input.gain))))))
(let ((a!2 (and (= (bvadd input.bias
                          (bvmul input.a input.gain)
                          (bvmul input.b input.gain))
                   #x00000000)
                (= a!1 #b000000000000000000000000000000000))))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!2))))))

(check-sat)
