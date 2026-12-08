; (let ((a!1 (= (bvadd input.base
;                      (bvmul input.src_index (concat input.stride_hi #b1)))
;               (bvadd input.base
;                      (bvmul input.dst_index (concat input.stride_hi #b1))))))
; (let ((a!2 (ite (and (distinct input.valid #b0)
;                      (distinct (ite a!1 #b1 #b0) #b0))
;                 #b1
;                 #b0)))
;   (and (= input.rst #b1) (distinct #b0 (ite (= input.rst #b1) #b0 a!2)))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.stride_hi () (_ BitVec 15))
(declare-fun input.dst_index () (_ BitVec 16))
(declare-fun input.src_index () (_ BitVec 16))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (and (not (= input.valid #b0))
                (= (bvmul input.src_index (concat input.stride_hi #b1))
                   (bvmul input.dst_index (concat input.stride_hi #b1))))))
  (and (= input.rst #b1) (not (or (= input.rst #b1) (not a!1))))))

(check-sat)
