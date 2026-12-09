; Original instantiated premises and negated claim
; (declare-fun input.sample_a () (_ BitVec 32))
; (assert (let ((a!1 (bvadd ((_ zero_extend 35) ((_ extract 30 0) input.sample_a))
;                   (ite (= ((_ extract 31 31) input.sample_a) #b1)
;                        #b000000000000000000000000000000000010000000000000000000000000000000
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= ((_ zero_extend 34) input.sample_a) a!1)))
; (assert (let ((a!1 (bvadd ((_ zero_extend 35) ((_ extract 30 0) input.sample_a))
;                   (ite (= ((_ extract 31 31) input.sample_a) #b1)
;                        #b000000000000000000000000000000000010000000000000000000000000000000
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (not (= (bvmul ((_ zero_extend 34) input.sample_a)
;                  ((_ zero_extend 34) input.sample_a))
;           (bvmul a!1 ((_ zero_extend 34) input.sample_a))))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_497 () (_ BitVec 66))
(declare-fun phase15_cut_496 () (_ BitVec 66))
(assert (= phase15_cut_496 phase15_cut_497))
(assert (not (= (bvmul phase15_cut_496 phase15_cut_496)
        (bvmul phase15_cut_497 phase15_cut_496))))

(check-sat)
