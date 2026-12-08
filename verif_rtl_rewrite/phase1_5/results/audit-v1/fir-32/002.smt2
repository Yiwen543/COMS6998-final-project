(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun input.c0 () (_ BitVec 32))
(declare-fun input.x3 () (_ BitVec 32))
(declare-fun input.x0 () (_ BitVec 32))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b00000000000000000000000000000000000000000000000000000000000000000
                (bvadd (bvmul ((_ sign_extend 33) input.x0)
                              ((_ sign_extend 33) input.c0))
                       (bvmul ((_ sign_extend 33) input.x3)
                              ((_ sign_extend 33) input.c0)))))
      (a!2 (bvmul ((_ sign_extend 32)
                    (bvadd ((_ sign_extend 1) input.x0)
                           ((_ sign_extend 1) input.x3)))
                  ((_ sign_extend 33) input.c0))))
  (not (= a!1
          (ite (= input.rst #b1)
               #b00000000000000000000000000000000000000000000000000000000000000000
               a!2)))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
