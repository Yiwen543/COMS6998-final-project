(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun input.c0 () (_ BitVec 16))
(declare-fun input.x3 () (_ BitVec 16))
(declare-fun input.x0 () (_ BitVec 16))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b000000000000000000000000000000000
                (bvadd (bvmul ((_ sign_extend 17) input.x0)
                              ((_ sign_extend 17) input.c0))
                       (bvmul ((_ sign_extend 17) input.x3)
                              ((_ sign_extend 17) input.c0)))))
      (a!2 ((_ sign_extend 17)
             ((_ extract 15 0)
               (bvadd ((_ sign_extend 1) input.x0) ((_ sign_extend 1) input.x3))))))
(let ((a!3 (= a!1
              (ite (= input.rst #b1)
                   #b000000000000000000000000000000000
                   (bvmul a!2 ((_ sign_extend 17) input.c0))))))
  (not a!3))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
