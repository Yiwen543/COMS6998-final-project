(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 50) ((_ extract 15 0) input.sample_b))
                  (ite (= ((_ extract 16 16) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000000010000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 49) ((_ extract 16 0) input.sample_b)) a!1))))

(check-sat)
