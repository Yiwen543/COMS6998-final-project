; (distinct (ite (= (bvsub input.src_index input.dst_index) #x00000000) #b1 #b0)
;           (ite (= input.src_index input.dst_index) #b1 #b0))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
