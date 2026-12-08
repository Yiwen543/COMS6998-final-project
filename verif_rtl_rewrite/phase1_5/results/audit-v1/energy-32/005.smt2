(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun state.fault () (_ BitVec 1))
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.clear () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
                  (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
                                ((_ zero_extend 34) input.sample_a))
                         (bvmul ((_ zero_extend 34) input.sample_b)
                                ((_ zero_extend 34) input.sample_b)))))
      (a!4 (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
                  (bvmul (bvadd ((_ zero_extend 34) input.sample_a)
                                ((_ zero_extend 34) input.sample_b))
                         (bvsub ((_ zero_extend 34) input.sample_a)
                                ((_ zero_extend 34) input.sample_b))))))
(let ((a!2 (ite (and (distinct input.valid #b0)
                     (distinct (ite a!1 #b1 #b0) #b0))
                #b1
                #b0))
      (a!5 (ite (and (distinct input.valid #b0)
                     (distinct (ite a!4 #b1 #b0) #b0))
                #b1
                #b0)))
(let ((a!3 (ite (= input.rst #b1)
                #b0
                (ite (= input.clear #b1) #b0 (ite (= a!2 #b1) #b1 state.fault))))
      (a!6 (ite (= input.rst #b1)
                #b0
                (ite (= input.clear #b1) #b0 (ite (= a!5 #b1) #b1 state.fault)))))
  (not (= a!3 a!6))))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
