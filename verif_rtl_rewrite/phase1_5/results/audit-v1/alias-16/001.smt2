(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun input.dst_index () (_ BitVec 16))
(declare-fun input.src_index () (_ BitVec 16))
(assert (let ((a!1 (= (ite (= (bvsub input.src_index input.dst_index) #x0000) #b1 #b0)
              (ite (= input.src_index input.dst_index) #b1 #b0))))
  (not a!1)))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))
