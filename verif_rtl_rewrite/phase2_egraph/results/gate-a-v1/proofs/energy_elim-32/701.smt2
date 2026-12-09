; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (assert (let ((a!1 (bvadd ((_ zero_extend 35) ((_ extract 30 0) input.sample_b))
;                   (ite (= ((_ extract 31 31) input.sample_b) #b1)
;                        #b000000000000000000000000000000000010000000000000000000000000000000
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= ((_ zero_extend 34) input.sample_b) a!1)))
; (assert (let ((a!1 (bvadd ((_ zero_extend 35) ((_ extract 30 0) input.sample_b))
;                   (ite (= ((_ extract 31 31) input.sample_b) #b1)
;                        #b000000000000000000000000000000000010000000000000000000000000000000
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (not (= (bvmul ((_ zero_extend 34) input.sample_b)
;                  ((_ zero_extend 34) input.sample_b))
;           (bvmul a!1 ((_ zero_extend 34) input.sample_b))))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_1015 () (_ BitVec 66))
(declare-fun phase15_cut_1014 () (_ BitVec 66))
(assert (= phase15_cut_1014 phase15_cut_1015))
(assert (not (= (bvmul phase15_cut_1014 phase15_cut_1014)
        (bvmul phase15_cut_1015 phase15_cut_1014))))

(check-sat)
