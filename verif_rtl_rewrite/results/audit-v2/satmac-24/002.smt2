; (distinct ((_ zero_extend 24)
;             (bvadd ((_ zero_extend 1) input.a) ((_ zero_extend 1) input.b)))
;           (bvadd #b0000000000000000000000000000000000000000000000000
;                  ((_ zero_extend 25) input.a)
;                  ((_ zero_extend 25) input.b)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.b () (_ BitVec 24))
(declare-fun input.a () (_ BitVec 24))
(assert (let ((a!1 (= (concat #x000000
                      (bvadd (concat #b0 input.a) (concat #b0 input.b)))
              (bvadd (concat #b0000000000000000000000000 input.a)
                     (concat #b0000000000000000000000000 input.b)))))
  (not a!1)))

(check-sat)
