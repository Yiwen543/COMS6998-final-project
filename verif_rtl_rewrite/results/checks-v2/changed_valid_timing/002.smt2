; (distinct ((_ sign_extend 16)
;             (bvadd ((_ sign_extend 1) input.x0) ((_ sign_extend 1) input.x3)))
;           (bvadd #b000000000000000000000000000000000
;                  ((_ sign_extend 17) input.x0)
;                  ((_ sign_extend 17) input.x3)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.x3 () (_ BitVec 16))
(declare-fun input.x0 () (_ BitVec 16))
(assert (let ((a!1 ((_ extract 16 16)
             (bvadd (concat ((_ extract 15 15) input.x0) input.x0)
                    (concat ((_ extract 15 15) input.x3) input.x3)))))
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
                   (bvadd (concat ((_ extract 15 15) input.x0) input.x0)
                          (concat ((_ extract 15 15) input.x3) input.x3)))))
(let ((a!3 (= a!2
              (bvadd (concat ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             ((_ extract 15 15) input.x0)
                             input.x0)
                     (concat ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             ((_ extract 15 15) input.x3)
                             input.x3)))))
  (not a!3)))))

(check-sat)
