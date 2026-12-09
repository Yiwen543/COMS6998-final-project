; Original instantiated premises and negated claim
; (declare-fun input.sample_a () (_ BitVec 32))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= ((_ zero_extend 65) ((_ extract 0 0) input.sample_a)) a!1)))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
; (let ((a!2 (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_a))
;                      ((_ zero_extend 34) input.sample_a))
;               (bvmul a!1 ((_ zero_extend 34) input.sample_a)))))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_1 () (_ BitVec 66))
(declare-fun phase15_cut_0 () (_ BitVec 66))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (= phase15_cut_0 phase15_cut_1))
(assert (not (= (bvmul phase15_cut_0 ((_ zero_extend 34) input.sample_a))
        (bvmul phase15_cut_1 ((_ zero_extend 34) input.sample_a)))))

(check-sat)
