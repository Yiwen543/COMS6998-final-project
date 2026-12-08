; (let ((a!1 (bvmul ((_ sign_extend 24)
;                     (bvadd ((_ sign_extend 1) input.x1)
;                            ((_ sign_extend 1) input.x2)))
;                   ((_ sign_extend 25) input.c1))))
;   (and (= input.rst #b1)
;        (distinct #b0000000000000000000000000000000000000000000000000
;                  (ite (= input.rst #b1)
;                       #b0000000000000000000000000000000000000000000000000
;                       a!1))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.c1 () (_ BitVec 24))
(declare-fun input.x2 () (_ BitVec 24))
(declare-fun input.x1 () (_ BitVec 24))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 ((_ extract 24 24)
             (bvadd (concat ((_ extract 23 23) input.x1) input.x1)
                    (concat ((_ extract 23 23) input.x2) input.x2)))))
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
                   (bvadd (concat ((_ extract 23 23) input.x1) input.x1)
                          (concat ((_ extract 23 23) input.x2) input.x2)))))
(let ((a!3 (= (bvmul a!2
                     (concat ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             ((_ extract 23 23) input.c1)
                             input.c1))
              #b0000000000000000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!3)))))))

(check-sat)
