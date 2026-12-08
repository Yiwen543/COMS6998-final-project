; (let ((a!1 (bvmul ((_ sign_extend 32)
;                     (bvadd ((_ sign_extend 1) input.x0)
;                            ((_ sign_extend 1) input.x3)))
;                   ((_ sign_extend 33) input.c0))))
;   (and (= input.rst #b1)
;        (distinct #b00000000000000000000000000000000000000000000000000000000000000000
;                  (ite (= input.rst #b1)
;                       #b00000000000000000000000000000000000000000000000000000000000000000
;                       a!1))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.c0 () (_ BitVec 32))
(declare-fun input.x3 () (_ BitVec 32))
(declare-fun input.x0 () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 ((_ extract 32 32)
             (bvadd (concat ((_ extract 31 31) input.x0) input.x0)
                    (concat ((_ extract 31 31) input.x3) input.x3)))))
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
                   (bvadd (concat ((_ extract 31 31) input.x0) input.x0)
                          (concat ((_ extract 31 31) input.x3) input.x3)))))
(let ((a!3 (= (bvmul a!2
                     (concat ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             ((_ extract 31 31) input.c0)
                             input.c0))
              #b00000000000000000000000000000000000000000000000000000000000000000)))
  (and (= input.rst #b1) (not (or (= input.rst #b1) a!3)))))))

(check-sat)
