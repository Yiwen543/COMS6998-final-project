; Original instantiated premises and negated claim
; (declare-fun input.sample_a () (_ BitVec 32))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
;   (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_a))
;             ((_ zero_extend 34) input.sample_a))
;      (bvmul a!1 ((_ zero_extend 34) input.sample_a)))))
; (assert (let ((a!1 (bvadd #b000000000000000000000000000000000000000000000000000000000000000000
;                   (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)))
;       (a!2 (bvmul (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_a))))
;   (= (bvmul a!1 ((_ zero_extend 34) input.sample_a))
;      (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                    ((_ zero_extend 34) input.sample_a))
;             a!2))))
; (assert (let ((a!1 (bvmul (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        #b000000000000000000000000000000000000000000000000000000000000000001
;                        #b000000000000000000000000000000000000000000000000000000000000000000)
;                   ((_ zero_extend 34) input.sample_a))))
;   (= a!1
;      (ite (= ((_ extract 0 0) input.sample_a) #b1)
;           (bvshl ((_ zero_extend 34) input.sample_a)
;                  #b000000000000000000000000000000000000000000000000000000000000000000)
;           #b000000000000000000000000000000000000000000000000000000000000000000))))
; (assert (let ((a!1 (bvadd (bvmul #b000000000000000000000000000000000000000000000000000000000000000000
;                          ((_ zero_extend 34) input.sample_a))
;                   (ite (= ((_ extract 0 0) input.sample_a) #b1)
;                        (bvshl ((_ zero_extend 34) input.sample_a)
;                               #b000000000000000000000000000000000000000000000000000000000000000000)
;                        #b000000000000000000000000000000000000000000000000000000000000000000))))
; (let ((a!2 (= (bvmul ((_ zero_extend 65) ((_ extract 0 0) input.sample_a))
;                      ((_ zero_extend 34) input.sample_a))
;               a!1)))
;   (not a!2))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_3 () (_ BitVec 66))
(declare-fun phase15_cut_2 () (_ BitVec 66))
(declare-fun phase15_cut_5 () (_ BitVec 66))
(declare-fun phase15_cut_4 () (_ BitVec 66))
(declare-fun input.sample_a () (_ BitVec 32))
(assert (= phase15_cut_2 phase15_cut_3))
(assert (= phase15_cut_3 (bvadd phase15_cut_4 phase15_cut_5)))
(assert (= phase15_cut_5
   (ite (= ((_ extract 0 0) input.sample_a) #b1)
        (bvshl ((_ zero_extend 34) input.sample_a)
               #b000000000000000000000000000000000000000000000000000000000000000000)
        #b000000000000000000000000000000000000000000000000000000000000000000)))
(assert (let ((a!1 (bvadd phase15_cut_4
                  (ite (= ((_ extract 0 0) input.sample_a) #b1)
                       (bvshl ((_ zero_extend 34) input.sample_a)
                              #b000000000000000000000000000000000000000000000000000000000000000000)
                       #b000000000000000000000000000000000000000000000000000000000000000000))))
  (not (= phase15_cut_2 a!1))))

(check-sat)
