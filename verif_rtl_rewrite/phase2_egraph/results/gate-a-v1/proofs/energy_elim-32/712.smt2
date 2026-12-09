; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (declare-fun input.sample_a () (_ BitVec 32))
; (assert (let ((a!1 (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
;                          ((_ zero_extend 34) input.sample_a))
;                   (bvmul ((_ zero_extend 34) input.sample_b)
;                          ((_ zero_extend 34) input.sample_b)))))
;   (= (ite (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
;                  a!1)
;           #b1
;           #b0)
;      (ite (bvsgt a!1
;                  #b000000000000000000000000000000000000000000000000000000000000000000)
;           #b1
;           #b0))))
; (assert (= (ite (bvugt input.sample_a input.sample_b) #b1 #b0)
;    (ite (bvugt input.sample_a input.sample_b) #b1 #b0)))
; (assert (let ((a!1 (bvsgt (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
;                                 ((_ zero_extend 34) input.sample_a))
;                          (bvmul ((_ zero_extend 34) input.sample_b)
;                                 ((_ zero_extend 34) input.sample_b)))
;                   #b000000000000000000000000000000000000000000000000000000000000000000)))
;   (= a!1 (bvugt input.sample_a input.sample_b))))
; (assert (let ((a!1 (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
;                   (bvsub (bvmul ((_ zero_extend 34) input.sample_a)
;                                 ((_ zero_extend 34) input.sample_a))
;                          (bvmul ((_ zero_extend 34) input.sample_b)
;                                 ((_ zero_extend 34) input.sample_b))))))
;   (not (= (ite a!1 #b1 #b0) (ite (bvugt input.sample_a input.sample_b) #b1 #b0)))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_1029 () (_ BitVec 66))
(declare-fun phase15_cut_1028 () (_ BitVec 66))
(declare-fun input.sample_b () (_ BitVec 32))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (= (ite (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
               (bvsub phase15_cut_1028 phase15_cut_1029))
        #b1
        #b0)
   (ite (bvsgt (bvsub phase15_cut_1028 phase15_cut_1029)
               #b000000000000000000000000000000000000000000000000000000000000000000)
        #b1
        #b0)))
(assert (= (ite (bvugt input.sample_a input.sample_b) #b1 #b0)
   (ite (bvugt input.sample_a input.sample_b) #b1 #b0)))
(assert (= (bvsgt (bvsub phase15_cut_1028 phase15_cut_1029)
          #b000000000000000000000000000000000000000000000000000000000000000000)
   (bvugt input.sample_a input.sample_b)))
(assert (let ((a!1 (= (ite (bvslt #b000000000000000000000000000000000000000000000000000000000000000000
                          (bvsub phase15_cut_1028 phase15_cut_1029))
                   #b1
                   #b0)
              (ite (bvugt input.sample_a input.sample_b) #b1 #b0))))
  (not a!1)))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
