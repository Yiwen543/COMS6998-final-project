(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 63) ((_ extract 2 0) input.sample_b))
                  (ite (= ((_ extract 3 3) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000001000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 62) ((_ extract 3 0) input.sample_b)) a!1))))

(check-sat)
