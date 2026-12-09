(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 65) ((_ extract 0 0) input.sample_a))
                  (ite (= ((_ extract 1 1) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000000010
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 64) ((_ extract 1 0) input.sample_a)) a!1))))

(check-sat)
