; (distinct ((_ sign_extend 32)
;             (bvadd ((_ sign_extend 1) input.x1) ((_ sign_extend 1) input.x2)))
;           (bvadd #b00000000000000000000000000000000000000000000000000000000000000000
;                  ((_ sign_extend 33) input.x1)
;                  ((_ sign_extend 33) input.x2)))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.x2 () (_ BitVec 32))
(declare-fun input.x1 () (_ BitVec 32))
(assert (let ((a!1 ((_ extract 32 32)
             (bvadd (concat ((_ extract 31 31) input.x1) input.x1)
                    (concat ((_ extract 31 31) input.x2) input.x2)))))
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
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   a!1
                   (bvadd (concat ((_ extract 31 31) input.x1) input.x1)
                          (concat ((_ extract 31 31) input.x2) input.x2)))))
(let ((a!3 (= a!2
              (bvadd (concat ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             ((_ extract 31 31) input.x1)
                             input.x1)
                     (concat ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             ((_ extract 31 31) input.x2)
                             input.x2)))))
  (not a!3)))))

(check-sat)
