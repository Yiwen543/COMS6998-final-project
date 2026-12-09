(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (bvadd ((_ zero_extend 39) ((_ extract 26 0) input.sample_b))
                  (ite (= ((_ extract 27 27) input.sample_b) #b1)
                       #b000000000000000000000000000000000000001000000000000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000)))
      (a!2 (bvmul (ite (= ((_ extract 27 27) input.sample_b) #b1)
                       #b000000000000000000000000000000000000001000000000000000000000000000
                       #b000000000000000000000000000000000000000000000000000000000000000000)
                  ((_ zero_extend 34) input.sample_a))))
(let ((a!3 (bvadd (bvmul ((_ zero_extend 39) ((_ extract 26 0) input.sample_b))
                         ((_ zero_extend 34) input.sample_a))
                  a!2)))
  (not (= (bvmul a!1 ((_ zero_extend 34) input.sample_a)) a!3)))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
