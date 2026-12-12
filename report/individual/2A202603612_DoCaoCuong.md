# Báo cáo cá nhân · Day26 Release gate — DoCaoCuong-2A202603612

> Các mục có dấu **[CẦN BỔ SUNG]** là phần cần ảnh chụp/trace id lấy từ giao diện Langfuse hoặc GitHub, chưa điền.

## 1. Thông tin

- Họ tên: Đỗ Cao Cường
- MSSV (trùng `student.yaml`): 2A202603612
- Email: 26ai.cuongdc@vinuni.edu.vn
- Link repository: https://github.com/cuongdc03/K5-Track2-DAY26-DoCaoCuong-2A202603612-LLMOps-AgentOps-Release-Observability
- Dataset version: `ds-26c7e8dff4`
- Hệ điều hành / Python: macOS (Darwin) / Python 3.11.14

## 2. CP1 — Trace agent ADK

- Example 4 (`adk-request`, có score `user-feedback`=1): trace id `41d1a813cd935689702f69039005ac9a`.
- Example 1 (span tool `say_hello`): trace `0cd898ada4357542f93cdd5bf861ed60`, ảnh `submission/evidence/cp1-ex1-tool.png`.
- Example 2 (`hello-agent-request`, tag `google-adk`/`cookbook`, metadata `example=named-trace`): trace `c62242b0d2eeed7e39525abf5bc4e89a` (session `demo-session-2`), ảnh `cp1-ex2-metadata.png` (thấy `langfuse.trace.name = hello-agent-request` và tags `google-adk`, `cookbook`), `cp1-ex2-named.png` và `cp1-ex2-tags.png`; **[CẦN BỔ SUNG]** ảnh thấy metadata `example = named-trace`.
- Example 3 (`research-pipeline`, span `researcher` và `writer`, tag `google-adk`/`multi-agent`): trace `0e2018f17fae3a69b84a6a2496f5a7d8`, ảnh `cp1-ex3-pipeline.png`.
- Example 4: ảnh `cp1-ex4-score.png`.
- Vì sao Example 2 phải dùng `run_async()`: `propagate_attributes` đặt tên/tag/metadata vào OTel context của luồng đang chạy. `runner.run()` đồng bộ chạy agent ở một luồng khác nên context đó không được thừa kế, attributes không đi vào span. `run_async()` chạy trong cùng event loop/context nên attributes được gắn vào span. (Đây là kiến thức từ cookbook; chưa tự kiểm chứng bằng cách so sánh trace.)

## 3. CP2 — Release unit và baseline

- Digest v1: `sha256:417e8368e80dc27a`.
- Trong digest: `model`, `params`, `prompt`, `tools` (đúng những thứ quyết định hành vi). Ngoài digest: `name`, `description`, `commit_message`, vì đổi mô tả không làm đổi hành vi nên không được làm đổi định danh bản chạy.
- Metric baseline v1 (n=20): score 70.0% [category 90.0%, priority 65.0%, escalate 55.0%], json_valid 100%, tool_error 0%, p95 1084 ms, cost/item $0.000064. Report: `submission/reports/eval-v1-417e8368.json`.
- Field yếu nhất: **escalate (55%)**, 9/20 ticket sai, theo cả hai hướng.
  - Bỏ sót escalate (hàng hỏng P1): T012 trace `2ff62df3c63fa50378927065992fcac8`, T030 trace `56557cf1b821eda1c1063b4e32a09b7d`.
  - Escalate thừa ở ca thường: T006, T010, T023.
- Sửa `v1.yaml` sau khi đăng ký: tôi đổi temperature 0.2 → 0.3 rồi chạy `eval --label production`. Lệnh từ chối: digest `sha256:f749318531a3be89` khác `sha256:417e8368e80dc27a` trong registry. Đã hoàn tác bằng `git checkout`. Đúng vì production được định danh theo digest; sửa tại chỗ thì mất cái để rollback về. Nhãn `production` di động, còn version thì bất biến.

## 4. CP3 — Eval gate

- INCONCLUSIVE: `eval --bundle release/bundles/v1.yaml --limit 10` so với baseline đầy đủ → `candidate n=10 < min_samples=15` (exit 2). Log: `submission/evidence/gate-inconclusive.log`.
- Bundle `scratch/v1-temp.yaml` (temperature 1.0): FAIL (exit 1). Chỉ `score_drop` hỏng: 0.1333 so với ngưỡng 0.02 (70.0% → 56.7%); json_valid 1.0, tool_error 0, latency ×1.0, cost ×1.0 đều đạt. Log: `submission/evidence/gate-fail-temp.log`.
- INCONCLUSIVE khác FAIL: FAIL là có đủ bằng chứng và bản mới tệ hơn; INCONCLUSIVE là chưa đủ bằng chứng để kết luận gì (mẫu ít, judge chấm thiếu). Không được coi là PASS vì "không thấy lỗi" khác "đã chứng minh không lỗi"; coi là PASS thì mẫu nhỏ nào cũng lọt.
- `score_drop` so với baseline: trường hợp temperature 1.0 vẫn có json_valid 100% và tool_error 0%, mọi ngưỡng tuyệt đối đều đạt, nhưng score tụt 13 điểm. Chỉ so với baseline mới thấy.

## 5. CP4 — Candidate và phát hành

- `v2.yaml` (digest `sha256:77d3c44a98db8b69`): chỉ đổi prompt, thêm luật priority P1/P2/P3, luật escalate (chỉ true khi P1) và 2 ví dụ; giữ model `logix-mini`, temperature 0.2, tool schema. Nhắm vào escalate 55% và priority 65% của v1. Các luật được tôi rút ra từ cách gán nhãn trong `data/tickets.jsonl`.

| Metric | v1 | v2 |
|---|---|---|
| score | 70.0% | 93.3% |
| category / priority / escalate | 90.0 / 65.0 / 55.0% | 100.0 / 95.0 / 85.0% |
| p95 latency | 1084 ms | 1171 ms |
| cost / item | $0.000064 | $0.000095 |

- Đánh đổi: latency ×1.08 (giới hạn ×1.3), cost ×1.48 (giới hạn ×2.0) do prompt dài hơn. Escalate vẫn còn 85%, chưa tối đa.
- Release `paused` (`--judge-timeout 0.3`): `rel-8adfd6fbe5`, judge chấm 16/20 (coverage 80% < 90%). `promoted`: `rel-6fcc834f15`. Evidence: `submission/reports/rel-*`.
- Link PR: https://github.com/cuongdc03/K5-Track2-DAY26-DoCaoCuong-2A202603612-LLMOps-AgentOps-Release-Observability/pull/1 — **check `eval-gate` không chạy được, xem mục 8.** Lệnh `ci` local cho v2 ra PASS.
- So sánh trace v1 và v2 trên ticket T012 (ảnh `cp4-v1-vs-v2.png`): v1 `2ff62df3c63fa50378927065992fcac8` cho priority P3, escalate false (field_accuracy 0.33); v2 `3c28ea5f3ed9cd79fa39d4299ee21dd3` (version `cand-77d3c44a`) sửa priority thành P1 nhưng escalate vẫn false (field_accuracy 0.67, json_valid 1.00). Tức v2 cải thiện priority ở ticket này nhưng chưa sửa được escalate.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, 2026-12-12): 07:24 `rel-206bd950a8` BLOCKED → 07:25 `rel-9b1d44db6e` OVERRIDE-PROMOTED (INC-2612) → 07:25 quan sát production bằng `eval --label production` thấy score 60.0% → 07:25 `rel-65844dad9b` ROLLED-BACK về v2 (INC-2613).
- **Thay đổi trong hotfix** (`diff` v2 → v3): chỉ `params.temperature` 0.2 → 1.3. Commit message "Tăng độ sáng tạo cho phần summary gửi khách" không nhắc tới tác động lên phân loại.
- **Nguyên nhân gốc:** temperature 1.3 làm mô hình trả lời ngẫu nhiên và hỏng JSON.
  - Gate (v2 → v3): score 93.3% → 60.0% (`score_drop` 0.3333 > 0.02), json_valid 100% → 90% (0.90 < 0.95); category 100 → 70%, priority 95 → 60%, escalate 85 → 50%. Latency ×0.997 và cost ×1.0 không đổi nên không thấy trên các check này.
  - Trace JSON hỏng (`"priority": P1"` thiếu ngoặc): T030 `0596da0cf9099ec4630c272e1b0bac9f`, T042 `25ca92af206304fe395c76ea57c4e6b7`. Trace sai nhãn: T005 `c332ee7a740c0750290cc1c1ad523eb1` (priority sai), T006 `f37d16536334b55d92433ed9532ea546` (escalate sai). Các trace này nằm trong `rel-206bd950a8-candidate.json`. Xác nhận trên Langfuse: `cp5-v3-T030.png` và `cp5-v3-T042.png` (cảnh báo "JSON không hợp lệ"; field_accuracy 0.00 cho T030, json_valid 0.00 cho T042), `cp5-v3-group.png` (lọc `version:cand-981077dd`).
- **Nếu policy chỉ có ngưỡng tuyệt đối:** với lỗi này vẫn bị bắt, vì json_valid 0.90 < 0.95. Nhưng `score_drop` mới thể hiện đúng mức tụt 33 điểm; thí nghiệm CP3 (temperature 1.0) cho thấy một thay đổi nhỏ hơn thì json_valid vẫn 100% và chỉ check so với baseline bắt được.
- **Override:** `emergency-promotion-v1`, reason "Sales yêu cầu lên ngay trong tối nay…", ticket INC-2612. Nên kiểm soát: chỉ đường override có tên trong policy, bắt buộc reason và ticket, ghi audit, cần người thứ hai duyệt, tự hết hạn và có kế hoạch rollback kèm theo.
- **Rollback:** `rollback --to-version 2 --reason … --ticket INC-2613`, mất khoảng 1,1 giây. Chỉ dời nhãn `production` về version bất biến đã có trong registry, không chạy eval, không build hay deploy lại code.
- **Phòng ngừa:** thêm check cho kích thước thay đổi params (ví dụ chặn temperature > 1.0 mà không có đánh giá), yêu cầu 2 người duyệt khi override, canary theo session trước khi promote toàn bộ, cảnh báo theo version trên Langfuse.
- Link PR có check đỏ: **không có**, Actions bị khoá billing (mục 8). Hotfix bị chặn bằng `release` và `ci` local (exit 1).

## 7. Bonus

- B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`): 3 test của tôi kiểm tra (1) đổi tỉ lệ 5→25→50→0 không làm đổi cohort của session nào; (2) sau `abort`, session canary đang mở vẫn được giữ còn session mới đi stable; (3) `end_session` giải phóng assignment. Hash ổn định theo session_id chưa đủ vì nếu mỗi lượt lại so `bucket < canary_percent` theo tỉ lệ hiện tại, một session có bucket giữa 5 và 25 sẽ chuyển từ stable sang canary khi tăng tỉ lệ; phải gán một lần rồi lưu.
- B2 — Drift (`src/lab/drift.py`, log `submission/evidence/drift.log`): PSI = 0.5452 → `drift` (giao_tre 30.0% → 57.5%, hang_hong 25.0% → 5.0%). `eval --label production --dataset peak` (v2, dataset `ds-2a300316dd`): score 93.3% → 91.7%, category 100% → 85.0%, escalate 85% → 95%, priority giữ 95%. Bundle không đổi nhưng metric vẫn đổi (mẫu 20 ticket nhỏ nên chỉ là gợi ý). Ngưỡng đề xuất: cảnh báo khi PSI > 0.2 kéo dài nhiều ngày liên tiếp để tránh báo động giả.

## 8. Khó khăn và cách xử lý

- GitHub Actions: workflow `eval-gate` fail sau 3 giây với annotation *"The job was not started because your account is locked due to a billing issue."* (run `48945684998`, thời điểm 2026-12-12 ~07:12 UTC). Đã bật Actions, đã thử đổi repo sang public và chạy lại, vẫn cùng lỗi. Nên không có ảnh check xanh/đỏ từ CI. Đã thay bằng lệnh `ci` local (v2 PASS; v3-hotfix FAIL, exit 1). Đề nghị coach xem xét riêng theo `RULES.md`.
- `eval --limit 10` ghi đè report baseline do cùng tên file; đã đổi tên bản limit-10 và chạy lại baseline đầy đủ (kết quả giống hệt vì mock deterministic).
- Khi chạy release local, production đã lên v2 trước khi mở PR, khiến CI sẽ báo "giống production". Đã sinh lại `registry.json` bằng `init` để PR chỉ chứa v1, sau đó khôi phục trạng thái cuối từ bản CLI đã sinh.

## 9. Tự đánh giá

- Điểm tự chấm: chưa chấm. C1 thiếu 3 ảnh trace; C4 và C5 thiếu ảnh PR do lỗi billing.
- Điều học được: gate phải so với baseline; INCONCLUSIVE là một kết quả riêng, không phải PASS; version bất biến và nhãn di động làm rollback gần như tức thì.

## 10. Tài liệu tham khảo

- Langfuse Cookbook "Observability for Google ADK"; đề lab và slide Day26.
- Công cụ AI: Claude Code (Claude) dùng để cài `compute_digest`, `decide`, `decide_and_record`, TODO CP1, thiết kế `v2.yaml`, chạy lệnh CLI và nháp báo cáo này. Tôi chịu trách nhiệm kiểm tra và giải thích lại.
