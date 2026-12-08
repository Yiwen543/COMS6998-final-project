; (distinct ((_ zero_extend 32)
;             (bvadd ((_ zero_extend 1) input.a) ((_ zero_extend 1) input.b)))
;           (bvadd #b00000000000000000000000000000000000000000000000000000000000000000
;                  ((_ zero_extend 33) input.a)
;                  ((_ zero_extend 33) input.b)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.b () (_ BitVec 32))
(declare-fun input.a () (_ BitVec 32))
(assert (let ((a!1 (= (concat #x00000000
                      (bvadd (concat #b0 input.a) (concat #b0 input.b)))
              (bvadd (concat #b000000000000000000000000000000000 input.a)
                     (concat #b000000000000000000000000000000000 input.b)))))
  (not a!1)))

(check-sat)
