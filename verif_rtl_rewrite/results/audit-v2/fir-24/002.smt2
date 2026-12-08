; (distinct ((_ sign_extend 24)
;             (bvadd ((_ sign_extend 1) input.x0) ((_ sign_extend 1) input.x3)))
;           (bvadd #b0000000000000000000000000000000000000000000000000
;                  ((_ sign_extend 25) input.x0)
;                  ((_ sign_extend 25) input.x3)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.x3 () (_ BitVec 24))
(declare-fun input.x0 () (_ BitVec 24))
(assert (let ((a!1 ((_ extract 24 24)
             (bvadd (concat ((_ extract 23 23) input.x0) input.x0)
                    (concat ((_ extract 23 23) input.x3) input.x3)))))
(let ((a!2 (concat a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   (bvadd (concat ((_ extract 23 23) input.x0) input.x0)
                          (concat ((_ extract 23 23) input.x3) input.x3)))))
(let ((a!3 (= a!2
              (bvadd (concat ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             ((_ extract 23 23) input.x0)
                             input.x0)
                     (concat ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             ((_ extract 23 23) input.x3)
                             input.x3)))))
  (not a!3)))))

(check-sat)
