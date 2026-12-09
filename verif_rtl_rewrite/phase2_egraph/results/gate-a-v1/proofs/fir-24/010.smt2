(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.c1 () (_ BitVec 24))
(declare-fun input.x2 () (_ BitVec 24))
(declare-fun input.x1 () (_ BitVec 24))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (bvmul ((_ sign_extend 24)
                    (bvadd ((_ sign_extend 1) input.x1)
                           ((_ sign_extend 1) input.x2)))
                  ((_ sign_extend 25) input.c1))))
(let ((a!2 (=> (= input.rst #b1)
               (= #b0000000000000000000000000000000000000000000000000
                  (ite (= input.rst #b1)
                       #b0000000000000000000000000000000000000000000000000
                       a!1)))))
  (not a!2))))

(check-sat)
