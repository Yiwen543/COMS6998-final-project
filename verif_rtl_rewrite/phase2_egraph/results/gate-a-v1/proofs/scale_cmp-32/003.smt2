; Original instantiated premises and negated claim
; (declare-fun input.gain_hi () (_ BitVec 31))
; (declare-fun input.sample_a () (_ BitVec 32))
; (assert (let ((a!1 (ite (= ((_ extract 0 0) (concat input.gain_hi #b1)) #b1)
;                 #x0000000000000001
;                 #x0000000000000000)))
;   (= ((_ zero_extend 63) ((_ extract 0 0) (concat input.gain_hi #b1)))
;      (bvadd #x0000000000000000 a!1))))
; (assert (let ((a!1 (bvmul ((_ zero_extend 63)
;                     ((_ extract 0 0) (concat input.gain_hi #b1)))
;                   ((_ zero_extend 32) input.sample_a)))
;       (a!2 (ite (= ((_ extract 0 0) (concat input.gain_hi #b1)) #b1)
;                 #x0000000000000001
;                 #x0000000000000000)))
;   (not (= a!1
;           (bvmul (bvadd #x0000000000000000 a!2)
;                  ((_ zero_extend 32) input.sample_a))))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_1 () (_ BitVec 64))
(declare-fun phase15_cut_0 () (_ BitVec 64))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (= phase15_cut_0 phase15_cut_1))
(assert (not (= (bvmul phase15_cut_0 ((_ zero_extend 32) input.sample_a))
        (bvmul phase15_cut_1 ((_ zero_extend 32) input.sample_a)))))

(check-sat)
