(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 55) ((_ extract 10 0) input.sample_a))
                  (ite (= ((_ extract 11 11) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000100000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 54) ((_ extract 11 0) input.sample_a)) a!1))))

(check-sat)
