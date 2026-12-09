(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 35) ((_ extract 30 0) input.sample_b))
                  (ite (= ((_ extract 31 31) input.sample_b) #b1)
                       #b000000000000000000000000000000000010000000000000000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= ((_ zero_extend 34) input.sample_b) a!1))))

(check-sat)
