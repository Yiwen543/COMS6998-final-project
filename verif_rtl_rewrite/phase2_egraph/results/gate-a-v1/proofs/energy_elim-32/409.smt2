(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 61) ((_ extract 4 0) input.sample_b))
                  (ite (= ((_ extract 5 5) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000100000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 60) ((_ extract 5 0) input.sample_b)) a!1))))

(check-sat)
