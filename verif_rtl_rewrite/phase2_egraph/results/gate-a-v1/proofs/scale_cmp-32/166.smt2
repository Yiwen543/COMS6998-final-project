(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 15 15) (concat input.gain_hi #b1)) #b1)
                #x0000000000008000
                #x0000000000000000)))
(let ((a!2 (bvadd ((_ zero_extend 49)
                    ((_ extract 14 0) (concat input.gain_hi #b1)))
                  a!1)))
(let ((a!3 (= ((_ zero_extend 48) ((_ extract 15 0) (concat input.gain_hi #b1)))
              a!2)))
  (not a!3)))))

(check-sat)
