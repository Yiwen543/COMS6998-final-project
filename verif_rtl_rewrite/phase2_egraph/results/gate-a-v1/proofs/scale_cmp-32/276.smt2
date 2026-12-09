(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 25 25) (concat input.gain_hi #b1)) #b1)
                #x0000000002000000
                #x0000000000000000)))
(let ((a!2 (bvadd ((_ zero_extend 39)
                    ((_ extract 24 0) (concat input.gain_hi #b1)))
                  a!1)))
(let ((a!3 (= ((_ zero_extend 38) ((_ extract 25 0) (concat input.gain_hi #b1)))
              a!2)))
  (not a!3)))))

(check-sat)
