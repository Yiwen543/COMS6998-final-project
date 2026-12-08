(set-logic QF_BV)
(set-option :timeout 1000)
(declare-fun input.valid () (_ BitVec 1))
(declare-fun state.valid_s () (_ BitVec 1))
(declare-fun input.rst () (_ BitVec 1))
(assert (let ((a!1 (ite (= input.rst #b1)
                #b0
                (ite (and (distinct state.valid_s #b0)
                          (distinct input.valid #b0))
                     #b1
                     #b0))))
  (not (= (ite (= input.rst #b1) #b0 state.valid_s) a!1))))

(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))
