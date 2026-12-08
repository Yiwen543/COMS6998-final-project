(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun input.dst_index () (_ BitVec 24))
(declare-fun input.src_index () (_ BitVec 24))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(declare-fun input.stride_hi () (_ BitVec 23))
(declare-fun input.base () (_ BitVec 24))
(assert (let ((a!1 (= (bvadd input.base
                     (bvmul input.src_index (concat input.stride_hi #b1)))
              (bvadd input.base
                     (bvmul input.dst_index (concat input.stride_hi #b1)))))
      (a!3 (and (distinct input.valid #b0)
                (distinct (ite (= input.src_index input.dst_index) #b1 #b0) #b0))))
(let ((a!2 (ite (and (distinct input.valid #b0)
                     (distinct (ite a!1 #b1 #b0) #b0))
                #b1
                #b0)))
  (not (= (ite (= input.rst #b1) #b0 a!2)
          (ite (= input.rst #b1) #b0 (ite a!3 #b1 #b0)))))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
