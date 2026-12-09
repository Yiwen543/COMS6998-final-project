; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= ((_ zero_extend 65) ((_ extract 0 0) input.sample_b)) a!1)))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
; (let ((a!2 (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
;                      ((_ zero_extend 34) input.sample_b))
;               (bvmul a!1 ((_ zero_extend 34) input.sample_b)))))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_519 () (_ BitVec 66))
(declare-fun phase15_cut_518 () (_ BitVec 66))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (= phase15_cut_518 phase15_cut_519))
(assert (not (= (bvmul phase15_cut_518 ((_ zero_extend 34) input.sample_b))
        (bvmul phase15_cut_519 ((_ zero_extend 34) input.sample_b)))))

(check-sat)
