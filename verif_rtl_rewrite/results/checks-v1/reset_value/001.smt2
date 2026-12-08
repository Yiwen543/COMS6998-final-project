; (let ((a!1 (bvmul ((_ sign_extend 16)
;                     (bvadd ((_ sign_extend 1) input.x0)
;                            ((_ sign_extend 1) input.x3)))
;                   ((_ sign_extend 17) input.c0))))
;   (and (= input.rst #b1)
;        (distinct #b000000000000000000000000000000000
;                  (ite (= input.rst #b1) ((_ zero_extend 32) #b1) a!1))))
(set-logic QF_BV)
(set-option :timeout 5000)
(declare-fun input.rst () (_ BitVec 1))
(declare-fun input.c0 () (_ BitVec 16))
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
(let ((a!3 (= (bvmul a!2
                     (concat ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             ((_ extract 15 15) input.c0)
                             input.c0))
              #b000000000000000000000000000000000)))
(let ((a!4 (not (and a!3 (not (= input.rst #b1))))))
  (and (= input.rst #b1) a!4))))))
(model-add input.rst () (_ BitVec 1) #b1)

(check-sat)
