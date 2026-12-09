(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 51) ((_ extract 14 0) input.sample_a))
                  (ite (= ((_ extract 15 15) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000001000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 50) ((_ extract 15 0) input.sample_a)) a!1))))

(check-sat)
