(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 39) ((_ extract 26 0) input.sample_b))
                  (ite (= ((_ extract 27 27) input.sample_b) #b1)
                       #b000000000000000000000000000000000000001000000000000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 38) ((_ extract 27 0) input.sample_b)) a!1))))

(check-sat)
