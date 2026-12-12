# Thí nghiệm cải tiến có căn cứ

1. Kiểm độ nhạy ranking trước thay scalar input. T1 có 29 inversions và đổi top-1 khi thay một leaf. Chốt top-1, Kendall τ-b, margin và log phép toán trước so sánh. [T1](A1_MUTATION_BEHAVIOR_ANALYSIS.md).
2. Tách feature scaling thành một thử nghiệm. T×T chi phối score ở mốc T1; protected division và clip không xuất hiện tại mốc này. Các guard vẫn cần một suite số học riêng, gồm các mẫu gần 0 đã ghi. [Phân bố feature](FEATURE_DISTRIBUTION.csv).
3. Kiểm fitness và tie-breaking khi chọn cây trên holdout độc lập. T4/T5 cùng Train J nhưng khác route và Validation. Dùng nhiều seed/instance và giữ development Validation20 cho phát triển. [Ties](FITNESS_TIE_BEHAVIOR_ANALYSIS.md).
4. Đo redundancy theo hành vi trước khi đặt phạt bloat. T3 giữ ranking trên panel dù score khác. Dữ liệu hiện tại chưa đủ để chọn thay đổi cụ thể trong feature, fitness, selection, crossover hay mutation.
