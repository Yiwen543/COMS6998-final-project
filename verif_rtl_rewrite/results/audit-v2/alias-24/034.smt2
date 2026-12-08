; (let ((a!1 (and (distinct input.valid #b0)
;                 (distinct (ite (= input.src_index input.dst_index) #b1 #b0) #b0))))
; (let ((a!2 (ite (= input.clear #b1)
;                 #b0
;                 (ite (= (ite a!1 #b1 #b0) #b1) #b1 state.fault))))
;   (distinct (ite (= input.rst #b1) #b0 a!2) (ite (= input.rst #b1) #b0 a!2))))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
