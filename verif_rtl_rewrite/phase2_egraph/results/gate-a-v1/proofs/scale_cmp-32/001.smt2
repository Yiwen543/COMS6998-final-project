(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 0 0) (concat input.gain_hi #b1)) #b1)
                #x0000000000000001
                #x0000000000000000)))
(let ((a!2 (= ((_ zero_extend 63) ((_ extract 0 0) (concat input.gain_hi #b1)))
              (bvadd #x0000000000000000 a!1))))
  (not a!2))))

(check-sat)
