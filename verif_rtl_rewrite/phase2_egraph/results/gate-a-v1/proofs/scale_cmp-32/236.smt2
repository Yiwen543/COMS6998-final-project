(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 21 21) (concat input.gain_hi #b1)) #b1)
                #x0000000000200000
                #x0000000000000000))
      (a!2 (ite (= ((_ extract 21 21) (concat input.gain_hi #b1)) #b1)
                (bvshl ((_ zero_extend 32) input.sample_a) #x0000000000000015)
                #x0000000000000000)))
  (not (= (bvmul a!1 ((_ zero_extend 32) input.sample_a)) a!2))))

(check-sat)
