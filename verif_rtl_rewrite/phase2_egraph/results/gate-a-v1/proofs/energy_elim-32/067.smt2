(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 60) ((_ extract 5 0) input.sample_a))
                  (ite (= ((_ extract 6 6) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000000001000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 59) ((_ extract 6 0) input.sample_a)) a!1))))

(check-sat)
