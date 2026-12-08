(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain () (_ BitVec 16))
(declare-fun input.y () (_ BitVec 16))
(declare-fun input.x () (_ BitVec 16))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b000000000000000000000000000000000
                (bvmul (bvsub ((_ zero_extend 17) input.x)
                              ((_ zero_extend 17) input.y))
                       ((_ zero_extend 17) input.gain)))))
  (not (=> (= input.rst #b1) (= #b000000000000000000000000000000000 a!1)))))

(check-sat)
