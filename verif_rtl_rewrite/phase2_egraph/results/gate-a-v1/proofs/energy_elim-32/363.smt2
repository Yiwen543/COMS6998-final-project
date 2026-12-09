; Original instantiated premises and negated claim
; (declare-fun input.sample_b () (_ BitVec 32))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
;             ((_ zero_extend 34) input.sample_b))
;      (bvmul a!1 ((_ zero_extend 34) input.sample_b)))))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)))
;       (a!2 (bvmul (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_b))))
;   (= (bvmul a!1 ((_ zero_extend 34) input.sample_b))
;      (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                    ((_ zero_extend 34) input.sample_b))
;             a!2))))
; (assert (let ((a!1 (bvmul (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_b))))
;   (= a!1
;      (ite (= ((_ extract 0 0) input.sample_b) #b1)
;           (bvshl ((_ zero_extend 34) input.sample_b)
;                  #b000000000000000000000000000000000000000000000000000000000000000000)
;           #b000000000000000000000000000000000000000000000000000000000000000000))))
; (assert (let ((a!1 (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                          ((_ zero_extend 34) input.sample_b))
;                   (ite (= ((_ extract 0 0) input.sample_b) #b1)
;                        (bvshl ((_ zero_extend 34) input.sample_b)
;                               #b000000000000000000000000000000000000000000000000000000000000000000)
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
; (let ((a!2 (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_b))
;                      ((_ zero_extend 34) input.sample_b))
;               a!1)))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_521 () (_ BitVec 66))
(declare-fun phase15_cut_520 () (_ BitVec 66))
(declare-fun phase15_cut_523 () (_ BitVec 66))
(declare-fun phase15_cut_522 () (_ BitVec 66))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (= phase15_cut_520 phase15_cut_521))
(assert (= phase15_cut_521 (bvadd phase15_cut_522 phase15_cut_523)))
(assert (= phase15_cut_523
   (ite (= ((_ extract 0 0) input.sample_b) #b1)
        (bvshl ((_ zero_extend 34) input.sample_b)
               #b000000000000000000000000000000000000000000000000000000000000000000)
        #b000000000000000000000000000000000000000000000000000000000000000000)))
(assert (let ((a!1 (bvadd phase15_cut_522
                  (ite (= ((_ extract 0 0) input.sample_b) #b1)
                       (bvshl ((_ zero_extend 34) input.sample_b)
                              #b000000000000000000000000000000000000000000000000000000000000000000)
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= phase15_cut_520 a!1))))

(check-sat)
