(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.c0 () (_ BitVec 16))
(declare-fun input.x3 () (_ BitVec 16))
(declare-fun input.x0 () (_ BitVec 16))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 ((_ sign_extend 17)
             ((_ extract 15 0)
               (bvadd ((_ sign_extend 1) input.x0) ((_ sign_extend 1) input.x3))))))
(let ((a!2 (= #b000000000000000000000000000000000
              (ite (= input.rst #b1)
                   #b000000000000000000000000000000000
                   (bvmul a!1 ((_ sign_extend 17) input.c0))))))
  (not (=> (= input.rst #b1) a!2)))))

(check-sat)
