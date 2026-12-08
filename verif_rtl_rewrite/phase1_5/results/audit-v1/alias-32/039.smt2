(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.dst_index () (_ BitVec 32))
(declare-fun input.src_index () (_ BitVec 32))
(declare-fun input.stride_hi () (_ BitVec 31))
(declare-fun input.base () (_ BitVec 32))
(assert (let ((a!1 (= (bvadd input.base
                     (bvmul input.src_index (concat input.stride_hi #b1)))
              (bvadd input.base
                     (bvmul input.dst_index (concat input.stride_hi #b1)))))
      (a!2 (ite (= (bvmul (concat input.stride_hi #b1)
                          (bvsub input.src_index input.dst_index))
                   #x00000000)
                #b1
                #b0)))
  (= (ite a!1 #b1 #b0) a!2)))
(assert (= (ite (= (bvsub input.src_index input.dst_index) #x00000000) #b1 #b0)
   (ite (= input.src_index input.dst_index) #b1 #b0)))
(assert (= (= (bvmul (concat input.stride_hi #b1)
             (bvsub input.src_index input.dst_index))
      #x00000000)
   (= (bvsub input.src_index input.dst_index) #x00000000)))
(assert (let ((a!1 (= (bvadd input.base
                     (bvmul input.src_index (concat input.stride_hi #b1)))
              (bvadd input.base
                     (bvmul input.dst_index (concat input.stride_hi #b1))))))
  (not (= (ite a!1 #b1 #b0) (ite (= input.src_index input.dst_index) #b1 #b0)))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
