; (let ((a!1 (bvadd (bvmul ((_ zero_extend 17) input.a)
;                          ((_ zero_extend 17) input.gain))
;                   (bvmul ((_ zero_extend 17) input.b)
;                          ((_ zero_extend 17) input.gain))
;                   ((_ zero_extend 17) input.bias)))
;       (a!3 (bvadd (bvmul (bvadd #b000000000000000000000000000000000
;                                 ((_ zero_extend 17) input.a)
;                                 ((_ zero_extend 17) input.b))
;                          ((_ zero_extend 17) input.gain))
;                   ((_ zero_extend 17) input.bias))))
; (let ((a!2 (= (ite (distinct ((_ extract 32 16) a!1) #b00000000000000000)
;                    #b1
;                    #b0)
;               #b1))
;       (a!4 (= (ite (distinct ((_ extract 32 16) a!3) #b00000000000000000)
;                    #b1
;                    #b0)
;               #b1)))
;   (distinct (ite (= input.rst #b1)
;                  #x0000
;                  (ite a!2 #xffff ((_ extract 15 0) a!1)))
;             (ite (= input.rst #b1)
;                  #x0000
;                  (ite a!4 #xffff ((_ extract 15 0) a!3))))))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
