(set-logic QF_BV)
(set-option :timeout 4000)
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
                                ((_ zero_extend 34) input.sample_b))))))
(let ((a!2 (ite (and (distinct input.valid #b0)
                     (distinct (ite a!1 #b1 #b0) #b0))
                #b1
                #b0)))
(let ((a!3 (ite (= input.rst #b1)
                #b0
                (ite (= input.clear #b1) #b0 (ite (= a!2 #b1) #b1 state.fault)))))
  (not (=> (= input.rst #b1) (= #b0 a!3)))))))

(check-sat)
