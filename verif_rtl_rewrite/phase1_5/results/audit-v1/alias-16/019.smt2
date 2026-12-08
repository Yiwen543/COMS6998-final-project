; Original instantiated premises and negated claim
; (declare-fun input.dst_index () (_ BitVec 16))
; (declare-fun input.src_index () (_ BitVec 16))
; (assert (let ((a!1 (or (= #b1 ((_ extract 0 0) (bvsub input.src_index input.dst_index)))
;                (= #b10
;                   ((_ extract 1 0) (bvsub input.src_index input.dst_index)))
;                (= #b100
;                   ((_ extract 2 0) (bvsub input.src_index input.dst_index)))
;                (= #x8 ((_ extract 3 0) (bvsub input.src_index input.dst_index)))
;                (= #b10000
;                   ((_ extract 4 0) (bvsub input.src_index input.dst_index)))
;                (= #b100000
;                   ((_ extract 5 0) (bvsub input.src_index input.dst_index)))
;                (= #b1000000
;                   ((_ extract 6 0) (bvsub input.src_index input.dst_index)))
;                (= #x80
;                   ((_ extract 7 0) (bvsub input.src_index input.dst_index)))
;                (= #b100000000
;                   ((_ extract 8 0) (bvsub input.src_index input.dst_index)))
;                (= #b1000000000
;                   ((_ extract 9 0) (bvsub input.src_index input.dst_index)))
;                (= #b10000000000
;                   ((_ extract 10 0) (bvsub input.src_index input.dst_index)))
;                (= #x800
;                   ((_ extract 11 0) (bvsub input.src_index input.dst_index)))
;                (= #b1000000000000
;                   ((_ extract 12 0) (bvsub input.src_index input.dst_index)))
;                (= #b10000000000000
;                   ((_ extract 13 0) (bvsub input.src_index input.dst_index)))
;                (= #b100000000000000
;                   ((_ extract 14 0) (bvsub input.src_index input.dst_index)))
;                (= #x8000
;                   ((_ extract 15 0) (bvsub input.src_index input.dst_index))))))
;   (not (= (distinct (bvsub input.src_index input.dst_index) #x0000) a!1))))
(set-logic QF_BV)
(set-option :timeout 4000)
(declare-fun phase15_cut_16 () (_ BitVec 16))
(assert (let ((a!1 (= (distinct phase15_cut_16 #x0000)
              (or (= #b1 ((_ extract 0 0) phase15_cut_16))
                  (= #b10 ((_ extract 1 0) phase15_cut_16))
                  (= #b100 ((_ extract 2 0) phase15_cut_16))
                  (= #x8 ((_ extract 3 0) phase15_cut_16))
                  (= #b10000 ((_ extract 4 0) phase15_cut_16))
                  (= #b100000 ((_ extract 5 0) phase15_cut_16))
                  (= #b1000000 ((_ extract 6 0) phase15_cut_16))
                  (= #x80 ((_ extract 7 0) phase15_cut_16))
                  (= #b100000000 ((_ extract 8 0) phase15_cut_16))
                  (= #b1000000000 ((_ extract 9 0) phase15_cut_16))
                  (= #b10000000000 ((_ extract 10 0) phase15_cut_16))
                  (= #x800 ((_ extract 11 0) phase15_cut_16))
                  (= #b1000000000000 ((_ extract 12 0) phase15_cut_16))
                  (= #b10000000000000 ((_ extract 13 0) phase15_cut_16))
                  (= #b100000000000000 ((_ extract 14 0) phase15_cut_16))
                  (= #x8000 ((_ extract 15 0) phase15_cut_16))))))
  (not a!1)))

(check-sat)
