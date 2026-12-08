; (distinct (= #b1 ((_ extract 0 0) (concat input.stride_hi #b1))) true)
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
