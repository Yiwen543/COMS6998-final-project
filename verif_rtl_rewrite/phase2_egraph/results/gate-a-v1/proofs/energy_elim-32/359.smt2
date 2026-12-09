; Original instantiated premises and negated claim
; (declare-fun input.sample_a () (_ BitVec 32))
; (declare-fun input.sample_b () (_ BitVec 32))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
;             ((_ zero_extend 34) input.sample_a))
;      (bvmul a!1 ((_ zero_extend 34) input.sample_a)))))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)))
;       (a!2 (bvmul (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_a))))
;   (= (bvmul a!1 ((_ zero_extend 34) input.sample_a))
;      (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                    ((_ zero_extend 34) input.sample_a))
;             a!2))))
; (assert (let ((a!1 (bvmul (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_a))))
;   (= a!1
;      (ite (= ((_ extract 0 0) input.sample_b) #b1)
;           (bvshl ((_ zero_extend 34) input.sample_a)
;                  #b000000000000000000000000000000000000000000000000000000000000000000)
;           #b000000000000000000000000000000000000000000000000000000000000000000))))
; (assert (let ((a!1 (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                          ((_ zero_extend 34) input.sample_a))
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        (bvshl ((_ zero_extend 34) input.sample_a)
;                               #b000000000000000000000000000000000000000000000000000000000000000000)
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
; (let ((a!2 (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
;                      ((_ zero_extend 34) input.sample_a))
;               a!1)))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_515 () (_ BitVec 66))
(declare-fun phase15_cut_514 () (_ BitVec 66))
(declare-fun phase15_cut_517 () (_ BitVec 66))
(declare-fun phase15_cut_516 () (_ BitVec 66))
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (= phase15_cut_514 phase15_cut_515))
(assert (= phase15_cut_515 (bvadd phase15_cut_516 phase15_cut_517)))
(assert (= phase15_cut_517
   (ite (= ((_ extract 0 0) input.sample_b) #b1)
        (bvshl ((_ zero_extend 34) input.sample_a)
               #b000000000000000000000000000000000000000000000000000000000000000000)
        #b000000000000000000000000000000000000000000000000000000000000000000)))
(assert (let ((a!1 (bvadd phase15_cut_516
                  (ite (= ((_ extract 0 0) input.sample_b) #b1)
                       (bvshl ((_ zero_extend 34) input.sample_a)
                              #b000000000000000000000000000000000000000000000000000000000000000000)
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= phase15_cut_514 a!1))))

(check-sat)
