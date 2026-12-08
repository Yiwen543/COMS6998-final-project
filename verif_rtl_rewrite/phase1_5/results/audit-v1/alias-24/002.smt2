(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.stride_hi () (_ BitVec 23))
(assert (not (= ((_ extract 0 0) (concat input.stride_hi #b1)) #b1)))

(check-sat)
