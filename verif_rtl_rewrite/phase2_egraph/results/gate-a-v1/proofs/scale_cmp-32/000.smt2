(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.sample_a () (_ BitVec 32))
(declare-fun input.sample_b () (_ BitVec 32))
(assert (let ((a!1 (= (bvugt (bvmul #x0000000000000000
                            ((_ zero_extend 32) input.sample_a))
                     (bvmul #x0000000000000000
                            ((_ zero_extend 32) input.sample_b)))
              (and (distinct #x0000000000000000 #x0000000000000000)
                   (bvugt input.sample_a input.sample_b))))
      (a!2 (= (bvugt (bvmul #x0000000000000000
                            ((_ zero_extend 32) input.sample_b))
                     (bvmul #x0000000000000000
                            ((_ zero_extend 32) input.sample_a)))
              (and (distinct #x0000000000000000 #x0000000000000000)
                   (bvugt input.sample_b input.sample_a)))))
(let ((a!3 (and (bvule (bvmul #x0000000000000000
                              ((_ zero_extend 32) input.sample_a))
                       #x00000000ffffffff)
                (bvule (bvmul #x0000000000000000
                              ((_ zero_extend 32) input.sample_b))
                       #x00000000ffffffff)
                a!1
                a!2)))
  (not a!3))))

(check-sat)
