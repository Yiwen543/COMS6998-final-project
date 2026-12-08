; (let ((a!1 ((_ extract 64 32)
;              (bvadd (bvmul ((_ zero_extend 33) input.a)
;                            ((_ zero_extend 33) input.gain))
;                     (bvmul ((_ zero_extend 33) input.b)
;                            ((_ zero_extend 33) input.gain))
;                     ((_ zero_extend 33) input.bias))))
;       (a!2 (bvadd (bvmul (bvadd #b00000000000000000000000000000000000000000000000000000000000000000
;                                 ((_ zero_extend 33) input.a)
;                                 ((_ zero_extend 33) input.b))
;                          ((_ zero_extend 33) input.gain))
;                   ((_ zero_extend 33) input.bias))))
; (let ((a!3 (ite (= input.rst #b1)
;                 #b0
;                 (ite (distinct ((_ extract 64 32) a!2)
;                                #b000000000000000000000000000000000)
;                      #b1
;                      #b0))))
;   (distinct (ite (= input.rst #b1)
;                  #b0
;                  (ite (distinct a!1 #b000000000000000000000000000000000)
;                       #b1
;                       #b0))
;             a!3)))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
