(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.c0 () (_ BitVec 32))
(declare-fun input.x3 () (_ BitVec 32))
(declare-fun input.x0 () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (bvmul ((_ sign_extend 32)
                    (bvadd ((_ sign_extend 1) input.x0)
                           ((_ sign_extend 1) input.x3)))
                  ((_ sign_extend 33) input.c0))))
(let ((a!2 (=> (= input.rst #b1)
               (= #b00000000000000000000000000000000000000000000000000000000000000000
                  (ite (= input.rst #b1)
                       #b00000000000000000000000000000000000000000000000000000000000000000
                       a!1)))))
  (not a!2))))

(check-sat)
