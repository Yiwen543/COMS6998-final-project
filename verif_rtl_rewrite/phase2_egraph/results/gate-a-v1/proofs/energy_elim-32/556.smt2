(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvmul (ite (= ((_ extract 18 18) input.sample_b) #b1)
                       #b000000000000000000000000000000000000000000000001000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000)
                  ((_ zero_extend 34) input.sample_a))))
(let ((a!2 (= a!1
              (ite (= ((_ extract 18 18) input.sample_b) #b1)
                   (bvshl ((_ zero_extend 34) input.sample_a)
                          #b000000000000000000000000000000000000000000000000000000000000010010)
                   #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not a!2))))

(check-sat)
