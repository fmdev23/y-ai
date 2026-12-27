# Y-AI — Hướng dẫn tiếp quản cho Claude Code

> Tài liệu này là điểm vào hiện hành để tiếp tục dự án. Nó được đối chiếu với workspace ngày 26/12/2026 (giờ Việt Nam). Đây là bản đồ và trạng thái bàn giao, không thay thế source code, manifest hay raw evidence. Khi có mâu thuẫn, ưu tiên source/runtime hiện tại, rồi manifest/dữ liệu, log chạy được, báo cáo phase tương ứng, cuối cùng mới đến ghi chú cũ.

## 1. Workspace, Git và quy tắc an toàn

- Workspace duy nhất: D:\NCTU\AI\medical_expert_system
- Repository remote: fmdev23/y-ai
- Branch: main
- HEAD và local origin/main ref tại lúc lập tài liệu: 36e3ea54764ea041fd3c59e0314c30400c895e8a
- Phase 6.5 chưa commit. Working tree đang có thay đổi địa phương được liệt kê trong mục 11; phải bảo toàn. Không reset, clean, stash, checkout, rebase, stage, commit hoặc push trừ khi người dùng yêu cầu rõ ở lượt sau.
- Không clone, tạo worktree, bản demo mới hoặc ZIP. Không pull/fetch đồng bộ remote trong khi đang tiếp quản.
- Không xóa, di chuyển hoặc ghi đè dataset, checkpoint, training output, fixture lịch sử, SQLite người dùng hay artifacts. Thư mục artifacts bị Git ignore và có nhiều bằng chứng chỉ lưu local.
- Không huấn luyện lại model khi chưa có lý do kỹ thuật rõ và yêu cầu phù hợp.
- Không mở hoặc in nội dung .env. Không đưa khóa/token vào source, prompt, report, log hoặc Git. Khóa dịch vụ từng được người dùng dán vào hội thoại trong quá khứ; coi các khóa đó là bí mật đã lộ trong hội thoại, không sử dụng lại và đề nghị người dùng rotate/revoke trực tiếp tại provider nếu còn hiệu lực.
- Không gọi dịch vụ cloud hoặc gửi hội thoại sức khỏe ra ngoài nếu chưa được người dùng yêu cầu rõ. Mặc định kiểm thử offline, provider disabled, SQLite test riêng.
- Tất cả trao đổi/báo cáo dự án dùng tiếng Việt. Giữ thuật ngữ và tên API/code tiếng Anh khi cần.

## 2. Sản phẩm và giới hạn

Y-AI là ứng dụng Flask/SQLite hỗ trợ người dùng trình bày và đối chiếu triệu chứng tiếng Việt. Hệ thống kết hợp NLP/rules, state hội thoại, Safety, Knowledge Base có nguồn và model phụ trợ có kiểm soát. Đây là đồ án/nghiên cứu kỹ thuật, không phải bác sĩ; chưa có validation lâm sàng. Không trình bày score classifier như xác suất mắc bệnh, không chẩn đoán chắc chắn, không bịa nguyên nhân hay hướng dẫn điều trị.

Mục tiêu sản phẩm: tiếp nhận tiếng Việt tự nhiên (bao gồm cách nói miền Nam/miền Tây, câu ngắn, phủ định, quá khứ, sửa lời và nhiều người kể), quản lý facts/state chính xác, hỏi rõ khi cần, giữ Safety ưu tiên và chạy offline. Không buộc người dùng nói theo biểu mẫu.

## 3. Trạng thái hiện hành

### Phase

- Phases 1–5.3.7: triển khai lịch sử; xem các báo cáo và checkpoint bên dưới, không coi số cũ là kết quả lần chạy hiện tại.
- Phase 6.0–6.4: có báo cáo/checkpoint lịch sử; Phase 6.4 commit hiện tại là HEAD nêu trên.
- Phase 6.5: mã và test đang sửa trong working tree, báo cáo kỹ thuật ghi đạt các cổng đã chạy trong phạm vi. Chưa commit.
- Những phần chưa đóng: người rà soát dữ liệu thứ hai chưa được chỉ định; fixture tổng hợp còn needs_second_review; training provenance DDXPlus chưa tái lập; tên đề tài Đồ án 2 chưa được giảng viên/chủ dự án xác nhận; chưa có thẩm định lâm sàng. Không biến kết quả fixture thành bằng chứng tổng quát hóa hay hiệu quả y khoa.
- Người dùng muốn chuyển tiếp sang Claude Code để hoàn tất dự án và viết báo cáo Đồ án 2. Không tự đoán tên đề tài; có ba tên trong tài liệu lịch sử và chưa có quyết định cuối.

### Phase 6.5 đã làm và bằng chứng

Tài liệu chính:
- docs/phases/phase_6_5/01_KIEM_KE_VA_CHUAN_HOA.md
- docs/phases/phase_6_5/02_BAO_CAO_KIEM_THU.md
- docs/phases/phase_6_5/03_DANH_MUC_MINH_CHUNG.md
- docs/phases/phase_6_5/CHECKPOINT.md

Evidence local, ignored by Git:
- artifacts/phase_6_5/36e3ea5-01/
- final_summary.json, source_inventory.json, dependency_map.json, assets_metadata.json, model_runtime_status.json
- unittest_release_final.log: 321 tests, 0 failure/error/skip, 54.315 seconds
- backend-final-02/command_status.jsonl: 22 historical regression command groups, all exit 0
- phase64-api-final/: revised API evaluator 81/81
- timeout-recheck/: simulated semantic timeout; no network call
- chrome-phase64-final-02/: Chrome 158, Phase 6.4 revision, 81 turns, 50 sessions, 69 screenshots, zero captured browser errors
- phase63-scope-final-02/: Phase 6.2/6.3 combined evaluator, 236 API and Chrome turns, zero state/DOM mismatches, 108 test SQLite sessions, 149 screenshots
- phase63-scope-final/: first browser attempt failed before UI because YAI_PLAYWRIGHT_PATH was missing; retained as evidence. The corrected rerun above passed.
- phase64_second_review_blind_packet.json and phase64_second_review_answer_key.json: separate files; no reviewer assigned. Keep blinded packet separate.
- Fixture source: tests/fixtures/phase_6_4/scope.jsonl SHA-256 5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e (unchanged).
- Phase 6.5 development revision: tests/fixtures/phase_6_5/scope.jsonl SHA-256 c52602da2efacd48afdb89b5d0d8b0dfa3284183ce4a5bc1da533daa271e4b23, manifest matches, parent is Phase 6.4, status needs_second_review. This is not an independent holdout.

## 4. Verified Phase 6.5 findings

- B1, P1: Phase 6.4 evaluator changed expected cough state based on actual runtime result. This was self-validating. The original fixture was kept unchanged. Strict independent score: original 80/81, with one A31/T02 oracle mismatch; a separate revision explicitly declares pending target cough, answer target cough, and cough absent, scoring 81/81. Do not present as two independent datasets.
- B2, P1: itch_location could return after an early recovery clause and miss a later location/state. It now processes clauses in order; tests cover recovery, continued itch, unrelated cough, subject isolation and multiple clauses.
- B3, P1: same-turn explicit correction could leave a rejected age in profile. A clear correction is now applied; unrelated numbers and relative ages are not self age.
- B4, P2: contextual first-person question about a known symptom could fall back despite session facts. A narrowly scoped symptom_certainty route now answers from current fact state without creating a fact. Standalone ambiguous questions still clarify.
- B5: tested negation/cause and original span examples; no further defect verified, no broad regex rewrite.
- B6: self Safety remains sticky in tested detours; relative facts do not enter self. Other-person alert flags are turn-scoped, with no stable identity key for several relatives; documented limit.
- Regressions found and fixed during implementation: accent-folding confused họng/hông; uncertainty phrase “không biết mình còn ho không” was treated as a direct yes/no symptom question; standalone “Tôi có khó nuốt không?” was routed as contextual certainty without context. Tests now cover these counterexamples.
- No Safety thresholds/rules changed. No model retrained.

## 5. Runtime architecture map

Main flow (verify current call sites before further edits):

1. templates/index.html and static/app.js send chat via Flask JSON/SSE API in app.py.
2. app.py loads/creates session through storage.py and coordinates conversation processing.
3. conversation.py / nlp.py / nlp_text.py parse turn, subject, symptom mentions, assertion, temporal/context, age and short answers.
4. intent_router.py chooses intent/dialogue move and manages context/pending association.
5. Safety assessment in safety.py takes priority. User facts and other-person reports must remain separate.
6. chatbot.py and Knowledge Base modules choose sourced guidance, assessment status and next question; response_plan.py helps form response.
7. assertion_model.py may support symptom assertion state; response/API/session metadata are persisted via storage.py.
8. API response/SSE is rendered by static/app.js; sidebar and session restoration must agree with API and SQLite.

Important components:
- app.py: Flask routes, API orchestration, status and session handling.
- conversation.py: turn understanding, facts merge, age, temporal/context utilities.
- nlp_text.py, nlp.py, medical_entities.py: normalize/text spans, symptom extraction and medical entities.
- intent_router.py: intent and conversational action.
- chatbot.py, symptom_slots.py, turn_semantics.py, response_plan.py: question selection, assessment/reply composition/state integration.
- safety.py: threat/urgent logic; do not weaken.
- knowledge_base.py, knowledge_base/: sourced patient guidance and rule metadata.
- diagnosis.py: checkpoint/eligible model interface; distinguish from experiment modules.
- diagnosis_data.py, diagnosis_training.py, engine.py, rules_vie.py, train.py: research/training/legacy inference tools; not all are web runtime.
- assertion_model.py: assertion models and guarded artifact loading.
- providers.py, semantic_cloud.py, semantic_reconciliation.py, cloud_api.py, shadow_mode.py: optional provider paths. No cloud is required for default offline use.
- storage.py: SQLite persistence and session separation.
- static/, templates/: web interface.
- tests/, scripts/, data/: test harness, reproducible experiment/evaluation, manifests and fixtures.

Static import audit found 360 internal edges and one deferred-import SCC. App startup and tests pass; don’t refactor just for visual cleanliness. Existing entry points and paths are intentionally at repository root because Flask/static, __file__ paths, artifacts and tests depend on them.

## 6. Model and dataset facts

The three datasets remain separate. The required inputs were present and hashes matched manifests in the Phase 6.5 audit. Do not collapse label spaces or treat the 21 experiments as 21 runtime models.

| Data/model | Research selection | Runtime status |
|---|---|---|
| DDXPlus English v2 | BernoulliNB; checkpoint artifacts/ddxplus_best.joblib SHA-256 325d6c144f92c565768afecc48f2a911d343c76b02c7209001bb036c4093310c; input zip SHA-256 a46f2a7671223149b85b34c15674a4b985f793b1602a38712243a31d57127e67 | API auto verifies/loads metadata, but research_only because data/ddxplus_model_manifest.json runtime_policy is empty. Not used to rank/corroborate diseases in current runtime. Manifest training_commit is null: UNKNOWN / NOT REPRODUCED. |
| UCI Early Stage Diabetes | ExtraTrees selected; source CSV SHA-256 fba09cdce359ada29bf87d8def1a7a32d956f793e2176c9fdcf7d004aba2f76e | Research; not called by chatbot. |
| UCI Acute Inflammations | Logistic Regression selected; source files SHA-256 6862d26b3bf425012dba13d41a5647b3b4cafed73440639ab7635e3667bee6ec and a22d671f93ebc63235896ee55cd442ffed05c0c4b65933df813ed88823a8d2e0 | Research; not called by chatbot. |
| Assertion LogisticRegression | artifacts/assertion_ml.joblib SHA-256 0e26cecffa7ca3578cd2505777ce514c77954a6ac0ebf2722894a1d8a7b9fe2b | Ready and called as method ml in chatbot assertion enrichment. |
| Assertion MLP | artifacts/assertion_mlp.joblib SHA-256 d24aade90d970384ed5ac2e976cbc32a426feb369601c332a5863c237066c0ef | Ready when explicitly probed; not called by runtime chatbot. |

Dataset manifest: data/datasets.json. DDX manifest: data/ddxplus_model_manifest.json. Historical experiment files: artifacts/experiments.csv and artifacts/experiments.json. Raw dataset directory is data/raw and is ignored; do not inspect large payloads unnecessarily or modify it. The optional data/raw/ddxplus.zip was absent; data/raw/ddxplus-v2.zip was present and matched expected hash.

## 7. Test and startup instructions

PowerShell, from the workspace root:
- Prefer .\.venv\Scripts\python.exe; bare python may resolve to the WindowsApps alias in this environment.
- Run app locally with .\.venv\Scripts\python.exe app.py after setting test-only environment variables. Default port in README/project docs is 10000; verify port is free, use a separate YAI_STORE_PATH for tests.
- Offline setup: CHAT_PROVIDER=disabled, ALLOW_CLOUD_CHAT=false. DIAGNOSIS_MODEL=auto reports DDXPlus research_only. DIAGNOSIS_MODEL=disabled skips checkpoint handling. Do not use a real user SQLite database for QA.
- Full suite: .\.venv\Scripts\python.exe -B -m unittest -v
- Phase 6.4/6.5 API revision:
  .\.venv\Scripts\python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_5/<new-run-dir>
- Simulated provider timeout, no external API:
  .\.venv\Scripts\python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_5/<new-run-dir> --timeout
- Browser test runner in this environment needs YAI_PLAYWRIGHT_PATH pointing at an existing local Playwright package. Phase 6.5 evidence driver is under artifacts/phase_6_5/36e3ea5-01/browser-driver/node_modules/playwright. Use a new output directory each run; evaluators refuse to overwrite.
- Historical test suite commands/results: docs/phases/phase_6_5/02_BAO_CAO_KIEM_THU.md and artifacts/phase_6_5/36e3ea5-01/backend-final-02/command_status.jsonl.
- CI workflow: .github/workflows/yai-offline-tests.yml. It parses locally; remote Actions was not run in Phase 6.5.

## 8. Research and documentation map

- README.md: start/install/config/test entry points. It is not the authoritative historical report.
- docs/architecture/PROJECT_STRUCTURE.md: current path/module conventions and runtime map.
- Y_AI_PROJECT_CONTEXT.md: older long-form audit from 05/12/2026. Useful historical context only; several statements predate Phase 6 and must be checked against current source.
- Y_AI_PHASE3_AUDIT_AND_ROADMAP.md: historical audit/roadmap.
- context_y-ai/MASTER_PROMPT_READ_ONLY_YAI_AUDIT.md: source context for an earlier read-only audit.
- docs/phases/phase_5_3_4 through phase_5_3_7: integration and conversation milestones.
- docs/phases/phase_6_0 through phase_6_5: phase checkpoints/evidence; 6.5 report is latest.
- docs/PHASE1_IMPLEMENTATION_REPORT.md through Phase 5 reports and Phase 3 follow-up reports: historical reports; validate claims against artifacts/source before reusing in thesis.
- data/datasets.json, model manifests, experiment metadata and raw hashes: source/role/provenance records.
- docs/phases/phase_6_5/03_DANH_MUC_MINH_CHUNG.md: evidence index.

Do not assume that an old report describes current behavior. A result counts only if its run log/artifact and evaluated code/data can be identified. Distinguish synthetic test data, source dataset, model experiment, runtime, and clinical evidence.

## 9. Open decisions and next steps for Claude Code

1. Read this file, then check git status and read Phase 6.5 report/checkpoint. Preserve current dirty changes.
2. Review the complete final diff. Confirm the new tests and workflow step remain appropriate; do not stage or commit without a fresh user instruction.
3. If asked to continue Phase 6.5, don’t repeat work already recorded unless evidence is stale. Current technical gates pass; independent second review is still unassigned.
4. Prepare the independent reviewer packet only with a real human reviewer. Do not mark samples reviewed on AI inspection alone.
5. For the thesis, create a fact ledger linking each claim to source, manifest, log and artifact. Mark title and supervisor approval pending; don’t invent them. Use only defensible claims, clearly label synthetic and technical results, and state no clinical validation.
6. Before future training/runtime model changes, establish a new run directory, preserve current checkpoints, inspect split leakage and use validation for selection. Never use final test to tune thresholds/policy.
7. Continue offline first. If a live provider is later requested, use only credentials supplied securely through local environment, never this Markdown; make a redacted smoke test and do not send real health conversations.

## 10. Historical performance and limits

Previously reported metrics vary by phase and evaluator; don’t average them into a single quality number. Phase 6.5 latest verified software results are listed above. Catalogue history remains 1,225/1,302 with 77 discrepancies; no bulk change was made. Phase 3 Follow-up reports 33/33 under its evaluator, with intent Macro-F1 0.8571 and strict span F1 1.0, so the pass rate does not mean every metric is perfect.

Known limits:
- Vietnamese intent/symptom generalization beyond technical fixtures is not independently established.
- Most dialogue fixtures are synthetic/Codex-authored and need second-person review.
- DDXPlus is English synthetic data mapped to Vietnamese symptom codes; it is research_only in current runtime.
- UCI tasks have separate labels/scopes and are not broad medical diagnosis systems.
- User-reported condition state, uncertain evidence, relative identity persistence and long-dialogue context remain areas for careful verification.
- No clinical validation or evidence of real-world diagnostic benefit.
- No confirmed final thesis title.

## 11. Working-tree changes present at handoff

The following local changes existed before creating this CLAUDE.md and must not be lost:

Modified:
- .github/workflows/yai-offline-tests.yml
- README.md
- chatbot.py
- conversation.py
- intent_router.py
- tests/test_clause_boundaries.py
- docs/PHASE2_1_2_1_HARDENING_HANDOFF.md
- docs/PHASE5_1_IMPLEMENTATION_REPORT.md
- docs/PHASE5_IMPLEMENTATION_REPORT.md
- docs/PHASE_5_3_1_AUDIT_AND_HARDENING_REPORT.md
- docs/PHASE_5_3_2_IMPLEMENTATION_REPORT.md

Untracked:
- docs/phases/phase_6_5/ (four documents)
- tests/fixtures/phase_6_5/ (revision and manifest)
- tests/test_phase_6_5_audit.py

This CLAUDE.md is a new untracked handoff file. Artifacts remain ignored and are preserved. Git HEAD is not changed.
