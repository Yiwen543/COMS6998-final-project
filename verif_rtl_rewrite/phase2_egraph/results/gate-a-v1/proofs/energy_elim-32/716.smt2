; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (declare-fun input.sample_a () (_ BitVec 32))
; (declare-fun input.valid () (_ BitVec 1))
; (declare-fun input.rst () (_ BitVec 1))
; (assert (let ((a!1 (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
;                   (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
;                                 ((_ zero_extend 34) input.sample_a))
;                          (bvmul ((_ zero_extend 34) input.sample_b)
;                                 ((_ zero_extend 34) input.sample_b))))))
;   (= (ite a!1 #b1 #b0) (ite (bvugt input.sample_a input.sample_b) #b1 #b0))))
; (assert (let ((a!1 (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
;                   (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
;                                 ((_ zero_extend 34) input.sample_a))
;                          (bvmul ((_ zero_extend 34) input.sample_b)
;                                 ((_ zero_extend 34) input.sample_b)))))
;       (a!3 (and (distinct input.valid #b0)
;                 (distinct (ite (bvugt input.sample_a input.sample_b) #b1 #b0)
;                           #b0))))
; (let ((a!2 (ite (and (distinct input.valid #b0)
;                      (distinct (ite a!1 #b1 #b0) #b0))
;                 #b1
;                 #b0)))
;   (not (= (ite (= input.rst #b1) #b0 a!2)
;           (ite (= input.rst #b1) #b0 (ite a!3 #b1 #b0)))))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_1031 () (_ BitVec 1))
(declare-fun phase15_cut_1030 () (_ BitVec 1))
(declare-fun input.valid () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (= phase15_cut_1030 phase15_cut_1031))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b0
                (ite (and (distinct input.valid #b0)
                          (distinct phase15_cut_1030 #b0))
                     #b1
                     #b0)))
      (a!2 (ite (= input.rst #b1)
                #b0
                (ite (and (distinct input.valid #b0)
                          (distinct phase15_cut_1031 #b0))
                     #b1
                     #b0))))
  (not (= a!1 a!2))))

(check-sat)
