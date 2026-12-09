(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 27 27) (concat input.gain_hi #b1)) #b1)
                #x0000000008000000
                #x0000000000000000)))
(let ((a!2 (bvadd ((_ zero_extend 37)
                    ((_ extract 26 0) (concat input.gain_hi #b1)))
                  a!1)))
(let ((a!3 (= ((_ zero_extend 36) ((_ extract 27 0) (concat input.gain_hi #b1)))
              a!2)))
  (not a!3)))))

(check-sat)
