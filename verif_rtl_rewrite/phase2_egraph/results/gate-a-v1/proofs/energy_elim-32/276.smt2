(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 41) ((_ extract 24 0) input.sample_a))
                  (ite (= ((_ extract 25 25) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000010000000000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 40) ((_ extract 25 0) input.sample_a)) a!1))))

(check-sat)
