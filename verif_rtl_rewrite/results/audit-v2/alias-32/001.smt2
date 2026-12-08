; (let ((a!1 (= (bvadd input.base
;                      (bvmul input.src_index (concat input.stride_hi #b1)))
;               (bvadd input.base
;                      (bvmul input.dst_index (concat input.stride_hi #b1)))))
;       (a!2 (ite (= (bvmul (concat input.stride_hi #b1)
;                           (bvsub input.src_index input.dst_index))
;                    #x00000000)
;                 #b1
;                 #b0)))
;   (distinct (ite a!1 #b1 #b0) a!2))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
