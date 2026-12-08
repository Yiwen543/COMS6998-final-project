(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.br () (_ BitVec 32))
(declare-fun input.ai () (_ BitVec 32))
(declare-fun input.bi () (_ BitVec 32))
(declare-fun input.ar () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b000000000000000000000000000000000000000000000000000000000000000000
                (bvadd (bvmul ((_ sign_extend 34) input.ar)
                              ((_ sign_extend 34) input.bi))
                       (bvmul ((_ sign_extend 34) input.ai)
                              ((_ sign_extend 34) input.br))))))
  (not (=> (= input.rst #b1)
           (= #b000000000000000000000000000000000000000000000000000000000000000000
              a!1)))))

(check-sat)
