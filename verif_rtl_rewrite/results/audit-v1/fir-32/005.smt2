; (let ((a!1 (bvmul ((_ sign_extend 32)
;                     (bvadd ((_ sign_extend 1) input.x1)
;                            ((_ sign_extend 1) input.x2)))
;                   ((_ sign_extend 33) input.c1))))
;   (and (= input.rst #b1)
;        (distinct #b00000000000000000000000000000000000000000000000000000000000000000
;                  (ite (= input.rst #b1)
;                       #b00000000000000000000000000000000000000000000000000000000000000000
;                       a!1))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.c1 () (_ BitVec 32))
(declare-fun input.x2 () (_ BitVec 32))
(declare-fun input.x1 () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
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
(let ((a!3 (= (bvmul a!2
                     (concat ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             ((_ extract 31 31) input.c1)
                             input.c1))
              #b00000000000000000000000000000000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!3)))))))

(check-sat)
