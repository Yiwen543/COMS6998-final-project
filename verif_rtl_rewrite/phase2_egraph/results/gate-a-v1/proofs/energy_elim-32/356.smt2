; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (declare-fun input.sample_a () (_ BitVec 32))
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
;                      ((_ zero_extend 34) input.sample_a))
;               (bvmul a!1 ((_ zero_extend 34) input.sample_a)))))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_513 () (_ BitVec 66))
(declare-fun phase15_cut_512 () (_ BitVec 66))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (= phase15_cut_512 phase15_cut_513))
(assert (not (= (bvmul phase15_cut_512 ((_ zero_extend 34) input.sample_a))
        (bvmul phase15_cut_513 ((_ zero_extend 34) input.sample_a)))))

(check-sat)
