# samplemix-lab

Bao nhiêu mẫu để một agent chơi được cân bằng hỗn hợp?

Lấy cảm hứng từ bài báo *How Many Samples Does an LLM Agent Need to Play a Mixed Equilibrium?* (Kumar Sanatan, Ayush Kumar Singh, Satendra Kumar, Sarmistha Das, Sriparna Saha, arXiv:2612.38412, nộp 23/12/2026). Lab này **chỉ đọc abstract**: khẳng định của tác giả (đường cong exploitability exact cho năm quy tắc gộp mẫu, tập chiến lược trung bình đạt được bằng quy tắc chỉ chơi action đã lấy mẫu đúng bằng `{x : x(B) ≥ π(B)ⁿ mọi tập action B}`, ngân sách tối thiểu n*, quy tắc tốt nhất phụ thuộc đối thủ thấy mẫu hay chỉ biết model, số liệu thực nghiệm trên LLM thật) chưa được tái lập ở đây. Toàn bộ số liệu dưới đây là mô phỏng exact độc lập quy mô nhỏ: π và payoff là `Fraction`, liệt kê vector đếm multinomial, hệ tuyến tính giải exact. Năm quy tắc trong lab là tự định nghĩa (plurality vote hòa đều, plurality hòa theo chỉ số, tần suất thực nghiệm, ranking ưu tiên đều, giải game giới hạn trên action đã lấy mẫu) cộng ranking **chỉnh phân phối** giải bằng liệt kê cơ sở LP exact.

## Phát hiện chính

- **Plurality vote càng nhiều mẫu càng tệ**: Matching Pennies π=(9/10,1/10), exploitability (đối thủ chỉ biết model) tăng đơn điệu 0,8000 (n=1) → 0,9440 (n=3) → 0,9999 (n=16); RPS π=(1/2,1/3,1/6): 0,3333 → 0,7374. Census 80 π ngẫu nhiên: 584/880 bước n→n+1 làm plurality tệ hơn, chỉ 11 bước tốt hơn. Tần suất thực nghiệm thì đứng yên tuyệt đối (chơi trung bình đúng π mọi n, exploitability không đổi từng đơn vị exact).
- **Ranking đều tốt dần nhưng không bao giờ chạm cân bằng tại n***: MP π=(9/10,1/10) n*=7 nhưng ranking đều còn exploitability 0,4783 tại n=7, giảm hình học về sau (0,1853 tại n=16). Muốn chạm đúng cân bằng phải **chỉnh phân phối trên thứ tự ưu tiên**: LP exact khả thi đúng từ n* và bất khả thi tại n*−1 ở cả 4 game thử (MP n*=7, RPS n*=3, weighted duel n*=5, cyclic 4 action n*=3), nghiệm đỉnh chỉ cần 2–4 thứ tự ưu tiên. Đây là mặt xây dựng của đặc trưng `x(B) ≥ π(B)ⁿ` trong abstract, kiểm chứng exact thay vì trích dẫn.
- **Ràng buộc chặt thường là tập con, không phải singleton**: RPS π=(1/2,1/3,1/6) n*=3 do cặp B={0,1} ((5/6)²=25/36 > 2/3 ở n=2), duel do B={1,2}, cyclic-4 do bộ ba. Chỉ nhìn từng action sẽ tính thiếu ngân sách.
- **n* nổ khi π lệch cực đoan**: MP π₀=3/5→n*=2, 9/10→7, 19/20→14, 99/100→69, 999/1000→693. Ngân sách nhạy logarit với xác suất action hiếm — ước lượng π sai một chút là n* sai hàng chục mẫu (định tính khớp cảnh báo trong abstract về ngân sách 83 mẫu, khoảng tin cậy 15–3286; lab không tái lập số liệu LLM).
- **Quy tắc tốt nhất phụ thuộc thông tin của đối thủ** (định tính khớp abstract): đối thủ thấy mẫu thì game giới hạn tối ưu từng điểm — census 120 ca ngẫu nhiên restricted thắng/hòa 120/120 khi thấy mẫu nhưng chỉ 88/120 khi đối thủ chỉ biết model. Weighted duel n=3: ranking đều thắng phía model (1,0260 so 1,1903) nhưng thua phía thấy mẫu (1,7210 so 1,3993); tới n=8 restricted thắng cả hai phía. Riêng Matching Pennies, restricted và ranking đều **trùng hệt nhau** mọi n cả hai phía (cùng chỉ phụ thuộc tập action đã xuất hiện).
- **Mẫu tương quan giết ngân sách**: mẫu sốc chung (với xác suất ρ mọi mẫu bằng một lần rút, còn lại i.i.d.) cho chặn `x(B) ≥ ρ·π(B) + (1−ρ)·π(B)ⁿ`. MP π=(9/10,1/10): ρ=0→n*=7, 1/10→8, 1/4→10, 1/2→22, và ρ ≥ 5/9 thì cân bằng **không đạt được ở bất kỳ n nào** vì giới hạn ρ·π({0}) ≥ 1/2. Mẫu chung context chỉ thu hẹp tập đạt được, đúng hướng abstract khẳng định, ở đây có ngưỡng exact.
- **Lệch support thì cân bằng không bao giờ đạt đúng, nhưng exploitability vẫn về 0 được**: game 3 action cân bằng (1/2,1/2,0), π đều: n* không tồn tại vì x₂ ≥ (1/3)ⁿ > 0; plurality/ranking đều/tần suất kẹt exploitability đúng 2/3 mọi n, riêng restricted giảm đúng 2/3ⁿ (n=12: 2/531441). Ngược lại π không bao giờ rút action cân bằng cần (π=(1/2,1/2,0) cho RPS) cũng bất khả thi tuyệt đối.
- **Chi phí mẫu**: MP π=(9/10,1/10), tối thiểu exploitability + c·n: c=1/100 plurality tốt nhất ở n=1 (0,8100), ranking đều n=22 (0,3185), ranking chỉnh n=7 (0,0700); c=1/5 thì mọi quy tắc không chỉnh đều dừng ở n=1 còn ranking chỉnh (1,4000) thua — mua đủ mẫu chỉ đáng khi giá mẫu đủ rẻ so payoff.
- **Kiểm chứng đặc trưng đạt được**: census 1.500 ca (π,n,quy tắc) ngẫu nhiên, 0 vi phạm `x(B) ≥ π(B)ⁿ`, 196 ca chặt exact ở tập con thực sự. Hòa plurality theo chỉ số (lex) tệ hơn hòa đều rõ rệt phía thấy mẫu (exploitability 1,0000 mọi n ở MP/RPS).

Bắt/sửa trong lúc làm: cân bằng weighted duel ban đầu ghi sai (1/2,1/3,1/6) — kiểm exact bắt được, đúng là (3/8,3/8,1/4); ngân sách shock tại ρ=5/9 treo vì lũy thừa Fraction phình khi kiểm tra bất khả thi — sửa bằng điều kiện giới hạn + lũy thừa tăng dần; nhãn worse/better của census đơn điệu bị đảo và tập B đầy đủ luôn chặt làm census reachable vô nghĩa — cả hai đã sửa trước khi đăng.

## Chạy

```bash
python3 -m unittest discover -s tests   # 19 test, ~4 giây
python3 -m benchmarks.bench             # 10 bảng, ~9 giây
```

Thư viện chuẩn thuần, không dependency.

## English summary

Exact small-scale simulation of sample-aggregation rules for mixed equilibria in two-player zero-sum games, inspired by arXiv:2612.38412 (abstract only; the paper's rules, proofs and LLM measurements are not reproduced). With rational π and payoffs and multinomial enumeration: plurality vote gets monotonically worse with more samples, empirical frequency is exactly flat, uniform random ranking improves geometrically but never reaches equilibrium at the budget n*, while a tuned distribution over priority orders (exact LP basis enumeration) reaches it exactly from n* and is infeasible at n*−1 in all four games tested. Binding constraints are often subsets, not singletons; n* explodes as π skews (99/100 → 69, 999/1000 → 693); the restricted game is pointwise optimal against an opponent who sees the samples (120/120 census) but not against a model-only opponent (88/120); common-shock correlated samples raise n* and make equilibrium unreachable past an exact threshold ρ ≥ 5/9; support mismatch makes exact equilibrium impossible while restricted play still drives exploitability down as 2/3ⁿ.

## Giấy phép

MIT.
