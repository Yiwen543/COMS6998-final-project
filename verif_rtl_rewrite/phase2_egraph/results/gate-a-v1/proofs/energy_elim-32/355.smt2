(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (= (distinct ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
                        #b000000000000000000000000000000000000000000000000000000000000000000)
              (or (distinct #b000000000000000000000000000000000000000000000000000000000000000000
                            #b000000000000000000000000000000000000000000000000000000000000000000)
                  (= ((_ extract 0 0) input.sample_b) #b1)))))
  (not a!1)))

(check-sat)
