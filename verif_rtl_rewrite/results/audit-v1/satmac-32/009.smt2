; (let ((a!1 (bvadd (bvmul ((_ zero_extend 33) input.a)
;                          ((_ zero_extend 33) input.gain))
;                   (bvmul ((_ zero_extend 33) input.b)
;                          ((_ zero_extend 33) input.gain))
;                   ((_ zero_extend 33) input.bias)))
;       (a!3 (bvadd (bvmul (bvadd #b00000000000000000000000000000000000000000000000000000000000000000
;                                 ((_ zero_extend 33) input.a)
;                                 ((_ zero_extend 33) input.b))
;                          ((_ zero_extend 33) input.gain))
;                   ((_ zero_extend 33) input.bias))))
; (let ((a!2 (= (ite (distinct ((_ extract 64 32) a!1)
;                              #b000000000000000000000000000000000)
;                    #b1
;                    #b0)
;               #b1))
;       (a!4 (= (ite (distinct ((_ extract 64 32) a!3)
;                              #b000000000000000000000000000000000)
;                    #b1
;                    #b0)
;               #b1)))
;   (distinct (ite (= input.rst #b1)
;                  #x00000000
;                  (ite a!2 #xffffffff ((_ extract 31 0) a!1)))
;             (ite (= input.rst #b1)
;                  #x00000000
;                  (ite a!4 #xffffffff ((_ extract 31 0) a!3))))))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
