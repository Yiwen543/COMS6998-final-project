(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
                  (ite (= ((_ extract 0 0) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000000001
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 65) ((_ extract 0 0) input.sample_b)) a!1))))

(check-sat)
