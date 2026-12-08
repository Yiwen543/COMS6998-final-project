; (let ((a!1 ((_ extract 64 32)
;              (bvadd (bvmul ((_ zero_extend 33) input.a)
;                            ((_ zero_extend 33) input.gain))
;                     (bvmul ((_ zero_extend 33) input.b)
;                            ((_ zero_extend 33) input.gain))
;                     ((_ zero_extend 33) input.bias)))))
; (let ((a!2 (distinct #b0
;                      (ite (= input.rst #b1)
;                           #b0
;                           (ite (distinct a!1
;                                          #b000000000000000000000000000000000)
;                                #b1
;                                #b0)))))
;   (and (= input.rst #b1) a!2)))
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
  (and (= input.rst #b1)
       (not (or (= input.rst #b1) (= a!1 #b000000000000000000000000000000000))))))

(check-sat)
