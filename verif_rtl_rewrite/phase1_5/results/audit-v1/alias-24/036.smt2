(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun state.fault () (_ BitVec 1))
(declare-fun input.stride_hi () (_ BitVec 23))
(declare-fun input.dst_index () (_ BitVec 24))
(declare-fun input.base () (_ BitVec 24))
(declare-fun input.src_index () (_ BitVec 24))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.clear () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (= (bvadd input.base
                     (bvmul input.src_index (concat input.stride_hi #b1)))
              (bvadd input.base
                     (bvmul input.dst_index (concat input.stride_hi #b1))))))
(let ((a!2 (ite (and (distinct input.valid #b0)
                     (distinct (ite a!1 #b1 #b0) #b0))
                #b1
                #b0)))
(let ((a!3 (ite (= input.rst #b1)
                #b0
                (ite (= input.clear #b1) #b0 (ite (= a!2 #b1) #b1 state.fault)))))
  (not (=> (= input.rst #b1) (= #b0 a!3)))))))

(check-sat)
