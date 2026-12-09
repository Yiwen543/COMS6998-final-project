(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 31 31) (concat input.gain_hi #b1)) #b1)
                #x0000000080000000
                #x0000000000000000)))
(let ((a!2 (bvadd ((_ zero_extend 33)
                    ((_ extract 30 0) (concat input.gain_hi #b1)))
                  a!1)))
  (not (= ((_ zero_extend 32) (concat input.gain_hi #b1)) a!2)))))

(check-sat)
