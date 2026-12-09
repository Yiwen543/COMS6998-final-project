; Original instantiated premises and negated claim
; (declare-fun input.dst_index () (_ BitVec 32))
; (declare-fun input.src_index () (_ BitVec 32))
; (declare-fun input.stride_hi () (_ BitVec 31))
; (declare-fun input.base () (_ BitVec 32))
; (declare-fun state.fault () (_ BitVec 1))
; (declare-fun input.valid () (_ BitVec 1))
; (declare-fun input.clear () (_ BitVec 1))
; (declare-fun input.rst () (_ BitVec 1))
; (assert (let ((a!1 (= (bvadd input.base
;                      (bvmul input.src_index (concat input.stride_hi #b1)))
;               (bvadd input.base
;                      (bvmul input.dst_index (concat input.stride_hi #b1))))))
;   (= (ite a!1 #b1 #b0) (ite (= input.src_index input.dst_index) #b1 #b0))))
; (assert (let ((a!1 (= (bvadd input.base
;                      (bvmul input.src_index (concat input.stride_hi #b1)))
;               (bvadd input.base
;                      (bvmul input.dst_index (concat input.stride_hi #b1)))))
;       (a!4 (and (distinct input.valid #b0)
;                 (distinct (ite (= input.src_index input.dst_index) #b1 #b0) #b0))))
; (let ((a!2 (ite (and (distinct input.valid #b0)
;                      (distinct (ite a!1 #b1 #b0) #b0))
;                 #b1
;                 #b0))
;       (a!5 (ite (= input.clear #b1)
;                 #b0
;                 (ite (= (ite a!4 #b1 #b0) #b1) #b1 state.fault))))
; (let ((a!3 (ite (= input.rst #b1)
;                 #b0
;                 (ite (= input.clear #b1) #b0 (ite (= a!2 #b1) #b1 state.fault)))))
;   (not (= a!3 (ite (= input.rst #b1) #b0 a!5)))))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_40 () (_ BitVec 1))
(declare-fun phase15_cut_39 () (_ BitVec 1))
(declare-fun state.fault () (_ BitVec 1))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.clear () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (= phase15_cut_39 phase15_cut_40))
(assert (let ((a!1 (= (ite (and (distinct input.valid #b0)
                        (distinct phase15_cut_39 #b0))
                   #b1
                   #b0)
              #b1))
      (a!2 (= (ite (and (distinct input.valid #b0)
                        (distinct phase15_cut_40 #b0))
                   #b1
                   #b0)
              #b1)))
(let ((a!3 (= (ite (= input.rst #b1)
                   #b0
                   (ite (= input.clear #b1) #b0 (ite a!1 #b1 state.fault)))
              (ite (= input.rst #b1)
                   #b0
                   (ite (= input.clear #b1) #b0 (ite a!2 #b1 state.fault))))))
  (not a!3))))

(check-sat)
