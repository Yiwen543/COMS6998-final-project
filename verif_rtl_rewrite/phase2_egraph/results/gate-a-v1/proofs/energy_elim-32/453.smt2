(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 57) ((_ extract 8 0) input.sample_b))
                  (ite (= ((_ extract 9 9) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000000000000001000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 56) ((_ extract 9 0) input.sample_b)) a!1))))

(check-sat)
