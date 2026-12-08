; (distinct #x00000000 (bvmul lemma_stride #x00000000))
(set-logic QF_BV)
(set-option :timeout 5000)
(assert false)

(check-sat)
