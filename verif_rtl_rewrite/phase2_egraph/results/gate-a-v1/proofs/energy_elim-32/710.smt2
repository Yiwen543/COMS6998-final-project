(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (let ((a!1 (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
                         ((_ zero_extend 34) input.sample_a))
                  (bvmul ((_ zero_extend 34) input.sample_b)
                         ((_ zero_extend 34) input.sample_b)))))
  (not (= (ite (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
                      a!1)
               #b1
               #b0)
          (ite (bvsgt a!1
                      #b000000000000000000000000000000000000000000000000000000000000000000)
               #b1
               #b0)))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
