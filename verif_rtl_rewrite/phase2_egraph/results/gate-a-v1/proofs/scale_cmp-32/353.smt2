(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.gain_hi () (_ BitVec 31))
(assert (not (distinct (concat input.gain_hi #b1) #x00000000)))

(check-sat)
