(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 63) ((_ extract 2 0) input.sample_a))
                  (ite (= ((_ extract 3 3) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000001000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 62) ((_ extract 3 0) input.sample_a)) a!1))))

(check-sat)
