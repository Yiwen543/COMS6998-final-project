(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (let ((a!1 (ite (= ((_ extract 0 0) (concat input.gain_hi #b1)) #b1)
                #x0000000000000001
                #x0000000000000000)))
(let ((a!2 (= (bvmul (bvadd #x0000000000000000 a!1)
                     ((_ zero_extend 32) input.sample_b))
              (bvadd (bvmul #x0000000000000000
                            ((_ zero_extend 32) input.sample_b))
                     (bvmul a!1 ((_ zero_extend 32) input.sample_b))))))
  (not a!2))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
