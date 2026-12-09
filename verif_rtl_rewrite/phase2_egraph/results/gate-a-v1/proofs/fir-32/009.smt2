(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.c1 () (_ BitVec 32))
(declare-fun input.x2 () (_ BitVec 32))
(declare-fun input.x1 () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b00000000000000000000000000000000000000000000000000000000000000000
                (bvadd (bvmul ((_ sign_extend 33) input.x1)
                              ((_ sign_extend 33) input.c1))
                       (bvmul ((_ sign_extend 33) input.x2)
                              ((_ sign_extend 33) input.c1))))))
  (not (=> (= input.rst #b1)
           (= #b00000000000000000000000000000000000000000000000000000000000000000
              a!1)))))

(check-sat)
