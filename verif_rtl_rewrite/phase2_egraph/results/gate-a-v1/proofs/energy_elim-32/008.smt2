(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
                  (ite (= ((_ extract 0 0) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000000001
                       #b000000000000000000000000000000000000000000000000000000000000000000)))
      (a!2 (bvmul (ite (= ((_ extract 0 0) input.sample_a) #b1)
                       #b000000000000000000000000000000000000000000000000000000000000000001
                       #b000000000000000000000000000000000000000000000000000000000000000000)
                  ((_ zero_extend 34) input.sample_b))))
(let ((a!3 (= (bvmul a!1 ((_ zero_extend 34) input.sample_b))
              (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
                            ((_ zero_extend 34) input.sample_b))
                     a!2))))
  (not a!3))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
