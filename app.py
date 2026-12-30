import unicodedata
"""Y-AI research application. Core inference works without external AI services."""
import copy
import json
import logging
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode=True
PROJECT_ROOT=Path(__file__).resolve().parent

# Direct launch uses the project's Python even if the terminal uses another one.
if __name__=="__main__":
    local_python=PROJECT_ROOT/".venv"/"Scripts"/"python.exe"
    if local_python.is_file() and Path(sys.prefix).resolve()!=local_python.parent.parent.resolve():
        raise SystemExit(subprocess.call([str(local_python),"-B",str(Path(__file__).resolve()),*sys.argv[1:]]))


from environment import INFRASTRUCTURE_KEYS, load_environment

load_environment(excluded=INFRASTRUCTURE_KEYS)

from flask import Flask, Response, g, has_request_context, jsonify, render_template, request, session
from flask.sessions import SecureCookieSessionInterface
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.exceptions import HTTPException
from nlp_text import TextView
from conversation import (
    FACT_STATE_LABELS, age_scope, age_statement, bowel_observation, dialogue_move, dialogue_phrase, merge_facts, new_conversation, progress_symptom,
    reported_condition_updates, reported_condition_views, short_answer_state, understand_turn, unresolved_conflicts,
    test_result_fragment, visible_fact_items, question_context, sync_question_context, itch_location,
)
import answers
import danger_model
import followup as followup_core
from chatbot import (FIELDS, INFORMATIONAL_INTENTS, assess_case, chat_intent, compose_reply, contextual_assessment,
                     detail_duration, dialogue_reply, duration_answer, duration_kind, episode_answer, focus_reply, guidance, next_question,
                     onset_correction, onset_target, remember, reported_definitions, shared_onset, swallowing_pain_reply, symptom_details,
                     symptom_times, temperature_needed, understand_automatic, update_profile,
                     information_reply, joint_question_answer, question_answer_reply, reconcile_semantic_slots, resolve_question_answer,
                     store_question_detail, PART_NAMED)
from diagnosis import local_model, model_availability
from diagnosis_data import DDX_SOURCE, DEMO_LABELS
from intent_router import LOOKUP_INTENTS, emotion_kind, route_turn, separate_information, side_reply
from knowledge_base import get_knowledge_status
from medical_entities import original_annotations, report_entities
from nlp import (THROAT_ITCH, DIFFICULTY_SWALLOWING, SWALLOWING_PAIN, UNCERTAIN_PRESENCE, fold_assertions,
                 extract_symptoms_with_context, factual_text, fold_text, format_temperature, split_subject_views,
                 follows_other_person, OTHER_PERSON, subject_text,
                 swallowing_difficulty_state, symptoms_to_vietnamese, visible_symptom_codes, SYMPTOM_DISPLAY)
from response_plan import plan_response, render_response
from assertion_model import analyse
from safety import (CHEST_SOURCE, SELF_HARM, assess_safety, emergency_reply, medical_review, medical_review_reply, note_review_signs, red_flags, review_action, told_red_flags,
                    safety_case, safety_check_is_current, safety_report, still_urgent, other_alert_followup,
                    waiting_help, low_sugar_advice)
from semantic_reconciliation import local_sleep_report, local_urge_report, reconcile_symptom_proposals
import dialogue as understanding_layer
import intake
# Loaded up front: two first requests importing sklearn at the same time deadlock, and one of them fails.
try:
    import joblib, sklearn.decomposition, sklearn.feature_extraction.text, sklearn.linear_model  # noqa: E401,F401
    import sklearn.metrics, sklearn.naive_bayes, sklearn.neural_network, sklearn.pipeline, sklearn.preprocessing  # noqa: E401,F401
except ImportError:  # the rules work without it
    pass
import local_nlu
import pharmacy
import companion
from storage import Store
from turn_semantics import (acknowledge_affect, affect_observations, record_turn_semantics, separate_affect_mentions,
                            uncertain_complaints)
from symptom_slots import episode_length, headache_location, store_slots

app = Flask(__name__)


class TabSessions(SecureCookieSessionInterface):
    """Same signed HttpOnly session, independently named for each browser tab."""
    def get_cookie_name(self, app):
        name = super().get_cookie_name(app)
        tab = request.headers.get("X-YAI-Tab", "") if has_request_context() else ""
        return name + "_" + tab if re.fullmatch(r"[a-f0-9]{32}", tab) else name

    def get_signing_serializer(self, app):
        if app.secret_key:
            return super().get_signing_serializer(app)
        return URLSafeTimedSerializer(get_store().signing_key, salt=self.salt, serializer=self.serializer,
                                      signer_kwargs={"key_derivation": self.key_derivation,
                                                     "digest_method": self.digest_method})


app.session_interface = TabSessions()
configured_secret = os.environ.get("SECRET_KEY")
if os.environ.get("APP_ENV") == "production" and not configured_secret:
    raise RuntimeError("SECRET_KEY must be configured for production")
app.config.update(SECRET_KEY=configured_secret,
                  MAX_CONTENT_LENGTH=16_384, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("APP_ENV") == "production",
                  STORE_PATH=os.environ.get("YAI_STORE_PATH", str(Path(__file__).parent / ".runtime" / "yai.sqlite3")))
_store_cache = {}
_store_lock = threading.Lock()
_rates = defaultdict(deque)
_rate_lock = threading.Lock()


class ConcurrentTurn(Exception):
    pass


class ClosedConversation(Exception):
    pass


def get_store():
    path = app.config["STORE_PATH"]
    with _store_lock:
        if path not in _store_cache:
            _store_cache[path] = Store(path)
    return _store_cache[path]


def get_session_data():
    if "sid" not in session:
        # A signed pre-Phase-1 session can be adopted by exactly one tab on upgrade.
        legacy = request.cookies.get(app.config["SESSION_COOKIE_NAME"])
        if legacy and (tab := request.headers.get("X-YAI-Tab")):
            try:
                old = app.session_interface.get_signing_serializer(app).loads(
                    legacy, max_age=int(app.permanent_session_lifetime.total_seconds()))
                if old.get("sid") and get_store().claim_tab(old["sid"], tab):
                    session["sid"] = old["sid"]
            except BadSignature:
                pass
        session.setdefault("sid", secrets.token_urlsafe(32))
    conv, g.session_token = get_store().snapshot(session["sid"])
    if conv and conv.get("_reset"):
        if request.method == "POST":
            raise ClosedConversation
        session["sid"] = secrets.token_urlsafe(32)
        conv, g.session_token = None, None
    conv = conv or new_conversation()
    conv.setdefault("last_results", [])
    if not conv.get("pending_question"):
        conv.pop("pending_paused", None)
        conv.pop("pending_topics", None)
    if conv.get("last_results") and age_scope(conv["profile"]) != "adult":
        conv["last_results"] = []
        conv["processing"] = {"diagnosis": {"provider": "not_requested", "status": "age_ineligible"}}
    processing = conv.get("processing", {})
    historical = processing.get("diagnosis", {})
    if historical.get("provider") == "local_diagnosis_model" and model_availability()[1] != "ready":
        conv["last_results"] = [
            {**result, "sources": [source for source in result.get("sources") or [] if source.get("url") != DDX_SOURCE]}
            for result in conv.get("last_results", []) if result.get("score_type") != "research_model_rank"
        ]
        processing["diagnosis"] = {**{key: historical[key] for key in ("pattern", "action") if key in historical},
                                   "provider": "knowledge_base",
                                   "status": "shown" if conv["last_results"] else "insufficient_evidence"}
        if processing.get("response_provider") == "local_diagnosis_model":
            processing["response_provider"] = "knowledge_base"
    if not {"fever", "high_fever"}.intersection(conv["confirmed_symptoms"]):
        results = conv.get("last_results", [])
        current = [result for result in results if result["disease"] != "influenza"]
        if current != results:
            conv["last_results"] = current
            conv.pop("reply_context", None)
            processing["diagnosis"] = {"provider": "knowledge_base",
                                       "status": "shown" if current else "insufficient_evidence"}
    return conv


def save_session(conv):
    if not conv.get("pending_question"):
        conv.pop("pending_paused", None)
        conv.pop("pending_topics", None)
    if not get_store().save_if_current(session["sid"], conv, g.session_token):
        raise ConcurrentTurn


def dialogue_outcome(conv, action):
    outcome = {"action": action, "pending_paused": bool(conv.get("pending_question") and conv.get("pending_paused"))}
    conv["last_dialogue_outcome"] = outcome
    return outcome


def activate_question(conv):
    conv.pop("pending_paused", None)
    conv["pending_topics"] = list(conv["confirmed_symptoms"])


def clear_session():
    if session.get("sid"):
        get_store().delete(session["sid"])
    session.clear()


def safety_view(conv):
    self_flags = conv.get("safety_flags", [])
    other_flags = conv.get("last_other_flags", [])
    return {"urgent": bool(conv.get("urgent") or other_flags), "flags": sorted(set(self_flags + other_flags)),
            "self_flags": self_flags, "other_person_flags": other_flags, "review_status": "research_unvalidated",
            "review": medical_review(conv), "other_person_review": conv.get("last_other_review", [])}


def detect_intent(text):
    norm = fold_text(text).strip(" .,;:!?")
    if norm in {"reset", "lam lai", "bat dau lai", "xoa het", "clear"}:
        return "reset"
    if norm in {"xin chao", "chao", "hello", "hi", "hey", "start"}:
        return "greeting"
    if norm in {"help", "huong dan", "giup toi", "ho tro"}:
        return "help"
    return None


def subject_answer(text):
    """Đọc câu đáp cho câu hỏi dấu hiệu vừa kể là của ai."""
    phrase = " ".join(unicodedata.normalize("NFC", text).lower().strip(" .!…").split())
    lead = r"(?:(?:dạ|là|của là|của) )*"
    tail = r"(?: (?:đó|á|chứ|nè|ạ))*"
    if re.fullmatch(lead + r"(?:tôi|toi|tui|mình|minh|em)" + tail, phrase):
        return "self"
    if re.fullmatch(lead + r"(?:người (?:đó|ấy|kia|vừa nhắc)|nó|bé|cháu|con(?: (?:tôi|tui|mình|em))?|"
                    r"(?:mẹ|má|ba|bố|bà|ông|vợ|chồng|bạn)(?: (?:tôi|tui|mình|em))?)" + tail, phrase):
        return "other"
    return None


def unclear_owner(message, known=()):
    """Câu nối tiếp không có chủ thể ngay sau lời kể về người khác."""
    folded = re.sub(r"\b(?:nao|gi|sao|dau|ai) cung\b", " ", fold_text(message))  # "đêm nào cũng" is not "also"
    if re.search(r"\b(?:toi(?! qua| nay)|tui|minh|em)\b", folded) or not re.search(r"\b(?:cung|con|lai|nua|them)\b", folded):
        return False
    found = extract_symptoms_with_context(message)
    mentioned = {code for key in ("confirmed", "denied", "resolved", "unknown") for code in found.get(key, ())}
    # Nhắc lại dấu hiệu đã có trong hồ sơ thì đó là chuyện của chính người kể.
    if not found["confirmed"] or mentioned & set(known):
        return False
    probe = new_conversation()
    merge_facts(probe, found)
    return not assess_safety(message, safety_case(probe, found))["urgent"]


@app.before_request
def validate_origin_and_limit():
    tab = request.headers.get("X-YAI-Tab")
    if tab is not None and not re.fullmatch(r"[a-f0-9]{32}", tab):
        return jsonify(error="invalid_tab"), 400
    if request.method == "POST":
        origin = request.headers.get("Origin")
        if origin and origin.rstrip("/") != request.host_url.rstrip("/"):
            return jsonify(error="origin_not_allowed", reply="Yêu cầu không hợp lệ."), 403
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            return jsonify(error="origin_not_allowed", reply="Yêu cầu không hợp lệ."), 403
        if not app.testing:
            now = time.monotonic()
            with _rate_lock:
                if len(_rates) > 1000:
                    for key in list(_rates):
                        if not _rates[key] or now - _rates[key][-1] > 60:
                            del _rates[key]
                queue = _rates[request.remote_addr or "local"]
                while queue and now - queue[0] > 60:
                    queue.popleft()
                if len(queue) >= 60:
                    return jsonify(error="rate_limit", reply="Vui lòng chờ một lát rồi thử lại."), 429
                queue.append(now)


def payload():
    if not request.is_json:
        return None
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def bad_request():
    return jsonify(error="invalid_request", reply="Nội dung phải là chuỗi từ 1 đến 2000 ký tự.", results=[], symptoms=[]), 400


@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        return jsonify(error="invalid_request", reply="Yêu cầu không hợp lệ."), error.code
    logging.getLogger(__name__).error("Request failed: %s", type(error).__name__)
    return jsonify(error="internal_error", reply="Không xử lý được yêu cầu. Vui lòng thử lại."), 500


@app.get("/")
def index():
    from providers import chat_configuration
    settings = chat_configuration()
    return render_template("index.html", semantic_automatic=settings["semantic_automatic"])


@app.post("/api/chat")
def chat():
    data = payload()
    if data is None or not isinstance(data.get("message"), str) or not 0 < len(data["message"].strip()) <= 2000:
        return bad_request()
    consent = data.get("cloud_consent", False)
    if type(consent) is not bool:
        return bad_request()
    g.groq_consent = consent
    g.explicit_cloud_preference = "cloud_consent" in data
    if os.getenv("YAI_TRACE_TURNS", "").lower() in {"1", "true"}:
        g.trace_started = time.monotonic()
        g.trace_id = secrets.token_hex(8)
    message = data["message"].strip()
    intent = detect_intent(message)
    if intent == "reset":
        clear_session()
        return jsonify(reply="Đã làm mới hội thoại. Bạn hãy mô tả triệu chứng hiện tại.", intent="reset", symptoms=[], denied=[], resolved=[], results=[], turn=0)
    turn_id = data.get("turn_id")
    if turn_id is not None and (not isinstance(turn_id, str) or not re.fullmatch(r"[a-f0-9]{32}", turn_id)):
        return jsonify(error="invalid_turn_id", reply="Mã lượt hội thoại không hợp lệ."), 400
    context_bound = bool(short_answer_state(message) or test_result_fragment(message)
                         or dialogue_move(message) or duration_answer(message) or onset_correction(message)
                         or headache_location(message, standalone=True) or episode_length(message, answer=True))
    for _ in range(1 if context_bound else 3):
        try:
            return chat_turn(message, intent, turn_id)
        except ConcurrentTurn:
            if g.get("question_bound"):
                break
            continue
        except ClosedConversation:
            return jsonify(error="session_reset", reply="Phiên vừa được làm mới. Hãy kiểm tra phiên trước khi gửi lại."), 409
    return jsonify(error="concurrent_turn", reply="Phiên vừa thay đổi. Hãy kiểm tra ngữ cảnh trước khi gửi lại."), 409


def claim_cloud_attempt():
    if g.get("cloud_attempted"):
        return False
    g.cloud_attempted = True
    return True


def active_semantic(message, conv, *, safety_first=False):
    from providers import chat_configuration, semantic_turn
    settings = chat_configuration()
    if settings["provider"] != "semantic":
        return None, {}
    if not (settings["semantic_enabled"] or intake.active()):
        status = "missing_configuration" if settings["cloud_chat"] else "cloud_disabled"
        return None, {"semantic": {"status": status}}
    if safety_first or conv.get("safety_question"):
        return None, {"semantic": {"status": "safety_first"}}
    if intake.active() and not (understanding_layer.worth_reading(message) if understanding_layer.active() else intake.needs_model(message, conv)):
        return None, {"semantic": {"status": "not_needed"}}
    if not (g.get("groq_consent") or (settings["semantic_automatic"] and not g.get("explicit_cloud_preference"))):
        return None, {"semantic": {"status": "consent_required"}}
    snapshot = g.session_token
    if cached := g.get("semantic_cache"):
        return cached[1:] if cached[0] == snapshot else (None, {"semantic": {"status": "context_changed"}})
    if not claim_cloud_attempt():
        return None, {"semantic": {"status": "unavailable"}}
    if understanding_layer.active():
        # The same reply budget as before: a patient never waits longer for the richer reading.
        # Reading the whole conversation takes longer than one sentence: up to 7 seconds unless a shorter budget is set.
        budget = intake.reply_budget(message)
        g.dialogue, meta = understanding_layer.read(message, conv, time.monotonic() + (max(budget, 7.0) if budget >= 5 else budget))
        g.intake = understanding_layer.as_intake(g.dialogue, message) if g.dialogue else None
        if g.intake is None:
            g.dialogue = None  # without the checked reading there is no safe record of danger or risk
        g.intake_failed = g.intake is None
        proposal = None
    elif intake.active():
        g.intake, meta = intake.understand(message, conv, g.get("model_deadline"))
        g.intake_failed = g.intake is None
        proposal = None
    else:
        proposal, meta = semantic_turn(message, conv)
    g.semantic_cache = (snapshot, proposal, {"semantic": meta})
    return g.semantic_cache[1:]


def guided():
    """Complaint tracking and guided replies work with or without a model."""
    return intake.active() or local_nlu.active()


def reading(message):
    """What this turn says: the local reading, topped by the model's when one answered."""
    if local_nlu.active():
        return local_nlu.combine(g.get("intake"), local_nlu.read(message))
    return g.get("intake") or (intake.EMPTY if intake.active() else None)


def companion_model_allowed():
    """Same consent as sentence analysis; a turn no model could read gets local words."""
    from providers import chat_configuration
    settings = chat_configuration()
    return bool(intake.active() and settings["provider"] == "semantic" and not g.get("intake_failed")
                and (g.get("groq_consent") or (settings["semantic_automatic"] and not g.get("explicit_cloud_preference"))))


def heard_this_turn(conv, codes_before=()):
    """Did this turn add something about the body?"""
    return any(fact.get("turn") == conv["turn_count"] for fact in conv["facts"].values()) or any(
        item.get("turn") == conv["turn_count"] for item in conv.get("complaints", ()))


def intake_detail(message, conv):
    """Apply a standalone time or place the model read out of this turn."""
    if pharmacy.answering(message, conv):
        return None
    found = reading(message)
    if not found or found["act"] in {"ask_result", "ask_advice", "smalltalk", "emotion"} and not intake.states_cause(message):
        return None
    # Without a model, a time or place is taken only from a sentence that says little else.
    if g.get("intake") is None and not intake.only_a_detail(message, found):
        return None
    stamp = duration_answer(message)
    note = intake.apply_detail(message, conv, found, fallback_onset=stamp[0] if stamp else None)
    if not note:
        return None
    conv["pending_question"] = None
    conv.pop("pending_paused", None)
    return note + " Bạn còn khó chịu nào khác không, hay muốn mình tóm tắt lại để mang đi khám?"


def finish_processing(conv, processing, action, primary):
    previous = g.get("question_before")
    current = sync_question_context(conv, previous, answered=g.get("question_answered", False))
    # Lưu mục đích trên chính câu hỏi. Không giữ yêu cầu cũ khi câu đã đóng.
    if current and action in {"assessment", "care"} and not conv.get("last_results"):
        current["purpose"] = action
    accepted = g.get("context_answer")
    if not accepted and previous and g.get("question_answered"):
        accepted = {k: previous[k] for k in ("id", "field", "target")}
        accepted["source"] = g.get("answer_source", "local")
    understanding = record_turn_semantics(conv, g.prior_states, g.self_report, primary=primary,
                                          understood=g.turn_understood, affect=g.turn_affect, unmapped=g.turn_unmapped,
                                          answer=accepted, information=bool(g.information_query or action in {"assessment", "care"}),
                                          cloud_labels=g.turn_cloud_labels, candidates=g.turn_candidates)
    processing = {**processing, "turn_semantics": understanding}
    if g.turn_reconciliation:
        processing["semantic_reconciliation"] = g.turn_reconciliation
    if not g.get("trace_id"):
        return processing
    semantic = processing.get("semantic", {})
    before = g.trace_facts
    facts = conv["facts"]
    trace = {"id": g.trace_id, "turn": conv["turn_count"], "steps": {
        "USER_INPUT": {"status": "accepted", "characters": g.trace_size},
        "NLU_INVOCATION": {"status": semantic.get("status", "local"), "provider": semantic.get("provider")},
        "NLU_RESPONSE": {"http_status": semantic.get("http_status"), "ms": semantic.get("api_ms")},
        "NLU_VALIDATION": {"status": semantic.get("status", "not_requested"),
                           "facts": semantic.get("proposed_facts", 0), "slots": semantic.get("proposed_slots", 0),
                           "rejected": semantic.get("rejected_items", 0)},
        "CONTEXT_RESOLUTION": {"question_id": previous["id"] if previous else None,
                               "field": previous["field"] if previous else None,
                               "answer": g.get("question_answered", False), "source": g.get("answer_source"),
                               "semantic_use": g.get("semantic_use") or ("no_verified_update" if semantic.get("status") == "ok" else "local")},
        "STATE_UPDATE": {"changed": sum(facts.get(code) != before.get(code) for code in facts.keys() | before.keys()),
                         "active": len(conv["confirmed_symptoms"]),
                         "next_question": current["id"] if current else None,
                         "question_state": current["status"] if current else None},
        "RULE_DECISION": {"action": action, "provider": processing.get("response_provider")},
        "FINAL_RESPONSE": {"status": "ready", "ms": round((time.monotonic() - g.trace_started) * 1000)},
    }}
    return {**processing, "trace": trace}


def rescued(conv, message, reply):
    """A better reply when the normal answer got stuck on a reply to the app's own question."""
    if g.get("before_turn") is None or conv.get("urgent"):
        return reply
    before, codes = g.before_turn
    taken = followup_core.rescue(message, reply, before, conv, codes, model=companion_model_allowed())
    if not taken:
        return reply
    reply, _, filled = taken
    # The question on hold closes together with the pending one, or the two would disagree.
    sync_question_context(conv, before.get("question_context"), answered=bool(filled))
    if filled:
        g.question_answered, g.answer_source = True, "local"
        reply, _ = companion.voice(message, conv, reply, allow_model=companion_model_allowed(),
                                   deadline=g.get("model_deadline"))
    return reply


def dialogue_turn(conv, message, original_message, semantic_meta, conversational_intent, age_update, understood):
    """An ordinary turn, understood with the whole conversation in view. None hands the turn to the older route."""
    work = copy.deepcopy(g.before_dialogue)
    work["turn_count"] = conv["turn_count"]
    if "recent_turn_ids" in conv:
        work["recent_turn_ids"] = conv["recent_turn_ids"]
    if "age" in age_update:
        work["profile"].pop("age_group", None)
        work["profile"].pop("age_range", None)
        work["profile"]["age"] = age_update["age"]
    reply = understanding_layer.respond(work, original_message, g.dialogue, understood, age_update.get("age"))
    if noted := intake.background(original_message, work):  # a long-standing illness goes to the summary too
        reply = noted + "\n\n" + reply
    guard = assess_safety(original_message, work)
    review = medical_review(work)
    if guard["urgent"]:
        reply = emergency_reply(guard["flags"]) + "\n\n" + reply
        work.pop("awaiting", None)
    elif review:
        reply += "\n\n" + medical_review_reply(review)
    work["urgent"], work["safety_flags"] = guard["urgent"], guard["flags"]
    conv.clear()
    conv.update(work)
    reply, suspicion = danger_model.note(conv, original_message, reply, silent=not guard["urgent"])
    outcome = dialogue_outcome(conv, "emergency" if guard["urgent"] else "dialogue")
    processing = {"understanding": {"provider": semantic_meta.get("semantic", {}).get("provider") or "model"},
                  "diagnosis": {"provider": "not_requested"}, "response_provider": "dialogue_model", **semantic_meta}
    if suspicion:
        processing["danger_model"] = suspicion
    if conv.pop("same_day", None) or review:
        processing["diagnosis"]["action"] = "same_day" if not review else "prompt_review"
    processing = finish_processing(conv, processing, outcome["action"], "medical_symptom")
    conv["processing"] = processing
    reply = remember(conv, original_message, reply)
    save_session(conv)
    delivered = safety_view(conv)
    return jsonify(reply=reply, primary_intent="medical_symptom", conversation_intent=conversational_intent,
                   urgent=delivered["urgent"], safety=delivered, facts=conv["facts"],
                   symptom_details=symptom_details(conv), turn=conv["turn_count"],
                   symptoms=symptoms_to_vietnamese(conv["confirmed_symptoms"]),
                   denied=symptoms_to_vietnamese(conv["denied_symptoms"]),
                   resolved=symptoms_to_vietnamese(conv["resolved_symptoms"]),
                   unknown=symptoms_to_vietnamese(conv.get("unknown_symptoms", [])),
                   language_entities=[], reported_conditions=reported_condition_views(conv, reported_definitions()),
                   processing=processing, followup=None, dialogue=outcome,
                   pending_question=conv.get("pending_question"), results=conv.get("last_results", []),
                   complaints=intake.complaint_lines(conv), complaint_cards=intake.complaint_cards(conv))


def chat_turn(message, intent, turn_id):
    conv = get_session_data()
    if turn_id:
        recent = conv.get("recent_turn_ids", [])
        if turn_id in recent:
            return jsonify(error="duplicate_turn", reply="Lượt này đã được lưu."), 409
        conv["recent_turn_ids"] = (recent + [turn_id])[-60:]
    g.question_before = question_context(conv)
    if g.question_before:
        conv["question_context"] = g.question_before
    g.question_answered = False
    g.answer_source = None
    g.semantic_use = None
    g.context_answer = None
    g.prior_states = {code: fact["state"] for code, fact in conv["facts"].items()}
    g.turn_understood = {}
    g.turn_unmapped = []
    g.information_query = None
    g.turn_cloud_labels = []
    g.turn_candidates = []
    g.turn_reconciliation = []
    if g.get("trace_id"):
        g.trace_facts = copy.deepcopy(conv["facts"])
        g.trace_size = len(message)
    conv["method"] = "auto"
    conv["turn_count"] += 1
    g.age_before = conv.get("profile", {}).get("age")
    original_message = message
    message = followup_core.joined(message, conv) or message  # "đau" then "bụng á" is one report
    g.model_deadline = time.monotonic() + intake.reply_budget(message)
    # "Có" to the direct question about self-harm is a self-harm warning like any other.
    if companion.active() and companion.risk_answer(message, conv) == "yes":
        conv.pop("risk_check", None)
        conv["safety_flags"] = sorted(set(conv.get("safety_flags", [])) | {"self_harm_risk"})
        conv["urgent"] = True
    conv.pop("last_side_processing", None)
    child_topic = conv.get("other_child") == conv["turn_count"] - 1
    if not child_topic and conv["turn_count"] - conv.get("other_child", -99) <= 6 and (
            intake.refers_child(message) or intake.child_question(message) and not conv["facts"]):
        child_topic = True  # "bé ăn kém hẳn" after the speaker's own lost voice is still about the child
    held = conv.pop("subject_hold", None)
    owner = subject_answer(message) if held else None
    if owner:
        message = held
    follow_up = conv.get("other_topic") == conv["turn_count"] - 1
    mourned = None
    if follow_up and companion.theme(next((row["content"] for row in reversed(conv.get("messages", ()))
                                           if row["role"] == "user"), "")) == "grief":
        follow_up = mourned = False  # the relative just mourned cannot be the one with today's symptom
    self_view, other_reports = split_subject_views(message, follow_up=follow_up)
    if owner == "other":
        self_view, other_reports = TextView.from_text(""), [TextView.from_text(message)]
    # Chỉ gộp dữ kiện khi câu này nối tiếp đúng người, không nêu một người mới.
    same_person = bool(follow_up and other_reports and not OTHER_PERSON.search(subject_text(message)))
    carried = conv.get("other_topic_codes", []) if same_person else []
    unclear = bool(follow_up and not owner and not other_reports and unclear_owner(message, conv["facts"]))
    if unclear:
        conv["subject_hold"] = message
        self_view = TextView.from_text("")
    # A parent talking about a small child goes on about the child until they speak of themselves.
    if (child_topic and guided() and not (owner or other_reports or unclear) and not intake.speaks_of_self(message)
            and (intake.continues_report(message, extract_symptoms_with_context(message))
                 or intake.child_question(message)
                 or intake.refers_child(message) and (intake.child_signs(message) or intake._WHERE_TAKE.search(fold_text(message))
                                                  or intake.child_care(message, conv)))):
        self_view, other_reports = TextView.from_text(""), [TextView.from_text(message)]
    # The same holds for an adult, as long as the speaker has told nothing about themselves.
    # "Em 15 tuổi, còn má em ho", then "Em đau đầu": a speaker who calls themselves "em" is back to their own story.
    told_before = " ".join(row["content"].lower() for row in conv.get("messages", ()) if row["role"] == "user")
    own_story = bool(re.match(r"(?i)\W*em (?:cũng |đang |lại |hay |thì )*(?:bị|đau|nhức|ho|sốt|mệt|chóng|buồn|thấy|khó|ngứa)\b", message)
                     and not re.search(r"\bem (?:trai|gái|họ|út|bé|ấy|ý|chồng|vợ|dâu|rể)\b|\bem (?:tôi|tui|mình)\b", told_before))
    if (guided() and mourned is None and not own_story and not (owner or other_reports or unclear or conv["facts"] or conv.get("complaints") or intake.speaks_of_self(message))
            and conv.get("last_other_report") == conv["turn_count"] - 1 and not conv.get("other_alert")
            and (intake.continues_report(message, extract_symptoms_with_context(message))
                 or local_nlu.active() and (local_nlu.read(message) or {}).get("findings"))):
        self_view, other_reports = TextView.from_text(""), [TextView.from_text(message)]
    # "Mua thuốc hạ sốt cho bé" names the child's fever, not the buyer's.
    if pharmacy.buys_for_other(original_message, self_view.text):
        self_view, other_reports = TextView.from_text(""), [TextView.from_text(original_message)]
    # "Con bé nhà em sốt, em lo quá": the worry is about the child, so the child's report leads.
    if (other_reports and self_view.text and companion.theme(self_view.text) == "fear"
            and not (companion.risk_in(original_message) or SELF_HARM.search(fold_text(self_view.text)))
            and not intake.continues_report(self_view.text, extract_symptoms_with_context(self_view.text))):
        self_view = TextView.from_text("")
    if other_reports and (intake.about_child(original_message) or child_topic):
        conv["other_child"] = conv["turn_count"]
    # "Mà thôi, con tôi đang sốt": the opening words are not a report about the speaker.
    if other_reports and re.fullmatch(r"\W*(?:(?:ma|a|ua|u|thoi|quen|khoan|con|nhung|noi chung|that ra)\W*)+", fold_text(self_view.text)):
        self_view = TextView.from_text("")
    message = self_view.text
    g.self_report = message or original_message
    g.turn_affect = []
    other_flags = set()
    other_review_by_sign = {}
    other_entities = []
    other_codes = set()
    for report in other_reports:
        other_case = new_conversation()
        if carried:
            merge_facts(other_case, {"confirmed": carried})
        extracted = extract_symptoms_with_context(report.text, allow_other_subject=True)
        factual_report = safety_report(report.text)
        safety_extracted = extracted if factual_report == report.text else extract_symptoms_with_context(
            factual_report, allow_other_subject=True)
        merge_facts(other_case, safety_extracted)
        guarded_other = safety_case(other_case, safety_extracted)
        other_flags.update(assess_safety(factual_report, guarded_other)["flags"])
        for finding in medical_review(note_review_signs(factual_report, guarded_other)):
            if finding["sign"] not in other_review_by_sign or finding["action"] == "same_day":
                other_review_by_sign[finding["sign"]] = finding
        other_entities.extend(report_entities(report, original_message, extracted, other=True))
        other_codes.update(other_case["confirmed_symptoms"])
    if other_reports:
        other_flags.update(set(told_red_flags(original_message)) - set(red_flags(message)) - {"self_harm_risk"})
    other_review = list(other_review_by_sign.values())
    conv["last_other_flags"] = sorted(other_flags)
    if other_flags:
        conv["other_alert"] = {"flags": sorted(other_flags), "turn": conv["turn_count"]}
    conv["last_other_review"] = other_review
    if other_reports:
        conv["last_other_report"] = conv["turn_count"]
    if unclear or (other_reports and not message.strip()):
        conv["other_topic"] = conv["turn_count"]
        if other_reports:
            conv["other_topic_codes"] = sorted(other_codes)
    else:
        conv.pop("other_topic", None)
        conv.pop("other_topic_codes", None)
    definitions = reported_definitions()
    reassign = bool(other_reports and re.search(r"^khong phai (?:la )?(?:toi|tui|minh|em)\b", fold_text(message))
                    and any(re.search(r"\bmoi (?:la nguoi |la )?(?:bi|mac)\b", fold_text(report.text)) for report in other_reports))
    still_other = bool(not (other_reports or unclear or conv.get("urgent")) and other_alert_followup(original_message, conv))
    if unclear or still_other or (other_reports and (not message or reassign)):
        proposal, semantic_meta = active_semantic(original_message, conv, safety_first=bool(conv.get("urgent") or other_flags))
        if proposal is not None:
            g.semantic_use = "other_subject"
        hypothetical = not still_other and not factual_text(original_message).strip(" .,!?;:")
        if not hypothetical and (seen := set().union(*intake.danger_flags(original_message, g.get("intake")))):
            other_flags.update(seen)
            conv["last_other_flags"] = sorted(other_flags)
        delivered = safety_view(conv)
        if conv.get("pending_question"):
            conv["pending_paused"] = "other_report"
        if conv.get("urgent"):
            reply = emergency_reply(delivered["self_flags"])
            if other_flags:
                reply += "\n\n" + emergency_reply(other_flags, other_person=True)
        elif other_flags:
            alert = emergency_reply(other_flags, other_person=True)
            reply = (intake.with_first_aid(alert, original_message, conv, other_flags)
                     or "\n\n".join(filter(None, [waiting_help(original_message, other_flags, conv), alert])))
            conv["last_results"] = []
            conv["processing"] = {"diagnosis": {"provider": "safety_rules"}, "response_provider": "safety_rules"}
        elif other_review:
            reply = medical_review_reply(other_review, other_person=True)
            conv["last_side_processing"] = {"diagnosis": {"provider": "safety_rules", "action": review_action(other_review)},
                                            "response_provider": "safety_rules"}
        # "Ổng đỡ rồi" right after an emergency does not end it.
        elif (not hypothetical and (alert := conv.get("other_alert")) and conv["turn_count"] - alert["turn"] <= 6
                and not reassign):
            asked = fold_text(original_message)
            better = "Dấu hiệu bạn kể trước đó vẫn cần được nhân viên y tế xem ngay. "
            eased = r"\b(?:do|bot|het|khoi|tinh lai|tinh roi|binh thuong)\b" if original_message.isascii() else r"\b(?:đỡ|bớt|hết|khỏi|tỉnh lại|tỉnh rồi|bình thường)\b"
            if re.search(eased, asked if original_message.isascii() else unicodedata.normalize("NFC", original_message).lower()):
                better = "Dù người đó có đỡ, dấu hiệu bạn vừa kể trước đó vẫn cần được nhân viên y tế xem ngay, vì có thể quay lại. "
            if re.search(r"\b(?:doi|cho|de) (?:den |toi )?(?:chieu|toi|mai|sang mai)\b", asked):
                better = "**Đừng đợi. Hãy gọi 115 hoặc đưa đi cấp cứu ngay bây giờ.** "
            elif re.search(r"\b(?:uong|an|thuoc|cao|bam)\b", asked):
                better = ("**Gọi 115 trước đã.** Đừng tự cho người đó ăn, uống hay dùng thuốc khi người trực 115 chưa hướng dẫn. ")
            elif (re.search(r"\blam (?:gi|sao)\b", asked)
                  or re.search(r"\d ?(?:phut|gio|tieng|p|h)\b", asked) and not re.search(r"\bhet\b|\bdo\b|\bkhoi\b", asked)):
                better = ("**Gọi 115 ngay bây giờ**, đừng chờ xem có đỡ không. Bạn nói với người trực các dấu hiệu và giờ bắt đầu, rồi làm theo họ hướng dẫn. ")
            if sugar := low_sugar_advice(original_message, alert["flags"], conv):
                reply = sugar + "\n\n" + emergency_reply(alert["flags"], other_person=True)
            elif aided := intake.with_first_aid(emergency_reply(alert["flags"], other_person=True), original_message, conv, alert["flags"]):
                reply = aided
            elif breathing := waiting_help(original_message, alert["flags"], conv):
                reply = breathing + "\n\n" + emergency_reply(alert["flags"], other_person=True)
            else:
                reply = better + "Đừng để họ tự lái xe hay gắng sức.\n\n" + emergency_reply(alert["flags"], other_person=True)
        elif unclear:
            reply = ("Dấu hiệu này là của bạn hay của người bạn vừa nhắc? "
                     "Bạn trả lời “của tôi” hoặc “của người đó” giúp mình ghi đúng người.")
        elif hypothetical:
            reply = "Bạn đang hỏi một tình huống giả định về người khác. Nếu dấu hiệu thực sự đang xảy ra, hãy cho mình biết để nhận hướng dẫn phù hợp."
        elif reassign:
            named = {item["code"] for item in other_entities if item.get("entity_type") == "SYMPTOM"}
            recent = [code for code, fact in conv["facts"].items() if fact["state"] == "present" and (
                code in named or not named and fact["turn"] == conv["turn_count"] - 1)]
            if len(recent) == 1:
                merge_facts(conv, {"unknown": recent})
                conv["last_results"] = []
                conv["pending_question"] = None
                conv.pop("pending_paused", None)
                sign = symptoms_to_vietnamese(recent)[0].lower()
                reply = f"Mình hiểu {sign} là của người thân bạn vừa nhắc. Mình đã bỏ xác nhận dấu hiệu đó khỏi phần triệu chứng của bạn."
            else:
                reply = "Bạn đang đính chính dấu hiệu nào là của người thân? Mình cần biết dấu hiệu cụ thể để sửa đúng."
        else:
            reply = "Mô tả có nhắc đến người khác. Bạn có thể bắt đầu phiên mới để ghi riêng triệu chứng của người đó."
            if guided() and conv.get("other_advice") and conv["turn_count"] - conv.get("other_advice_turn", -9) <= 3:
                reply = "Mình hiểu rồi. Bạn theo dõi thêm giúp người đó; nặng lên, sốt cao, khó thở hay lơ mơ thì đưa đi khám ngay."
                if conv.get("child_told"):
                    reply = intake.child_note(original_message, conv)
            side = intake.side_question(original_message, conv)
            if side:
                reply = side
            relative = local_nlu.read(original_message) if local_nlu.active() else None
            advice = intake.relative_advice(original_message, other_codes, relative, child=child_topic, conv=conv)
            if fall := intake.fall_advice(original_message, conv) or intake.first_aid(original_message, conv):
                advice = fall
            if not advice and not side and intake.about_child(original_message):
                reply = companion.CHILD_ASK  # nothing readable about a child still needs the signs that matter
            if advice:
                conv["other_advice"], conv["other_advice_turn"] = advice, conv["turn_count"]
                reply = (advice if fall or reply.startswith(("Mình hiểu rồi.", "Mô tả có nhắc đến người khác"))
                         else advice + "\n\n" + reply)
                if companion.active() and companion.theme(original_message) == "fear":
                    reply = "Thấy người nhà khó chịu thì lo là phải.\n\n" + reply
        # "Ba tui đánh tui" names a relative, but the one hurt is the speaker.
        if companion.risk_in(original_message) == "violence" or (
                companion.theme(original_message) == "grief" and not (other_codes or other_flags or hypothetical)):
            reply, _ = companion.apply(original_message, conv, reply, urgent=bool(conv.get("urgent") or other_flags))
        elif (guided() and reply.startswith("Mô tả có nhắc đến người khác") and not (other_codes or other_flags or hypothetical)):
            if told := intake.relative_condition(original_message, conv):
                reply = told
            else:
                reply, _ = companion.apply(original_message, conv, reply.replace(
                    "Mô tả có nhắc đến người khác. Bạn có thể bắt đầu phiên mới để ghi riêng triệu chứng của người đó.",
                    intake.ABOUT_SOMEONE if companion.theme(original_message) else intake.about_someone(original_message)), allow_model=companion_model_allowed(), reading=reading(original_message),
                    deadline=g.get("model_deadline"))
        dialogue = dialogue_outcome(conv, "emergency" if conv.get("urgent") else
                                    "emergency_other" if other_flags else "medical_review" if other_review else "other_report")
        if not (hypothetical or unclear):
            reply = pharmacy.apply(original_message, conv, reply, urgent=bool(conv.get("urgent") or other_flags),
                                   self_harm="self_harm_risk" in other_flags, other=True,
                                   other_names=symptoms_to_vietnamese(sorted(other_codes)))
            reply = companion.abortion_note(original_message, reply)
        if not (hypothetical or unclear or companion.risk_in(original_message)):
            reply, _ = danger_model.note(conv, original_message, reply, silent=not (conv.get("urgent") or other_flags))
        previous_processing = conv.get("last_side_processing", conv.get("processing", {}))
        primary = "health_information" if hypothetical and not delivered["urgent"] else "medical_symptom"
        processing = finish_processing(conv, {**{key: val for key, val in previous_processing.items() if key not in {"semantic", "trace"}},
                                              **semantic_meta}, dialogue["action"], primary)
        conv["last_side_processing"] = processing
        if guided() and not (conv.get("urgent") or other_flags or other_codes or other_review or hypothetical or unclear):
            reply = intake.relative_care(original_message, conv, reply)
        reply = remember(conv, original_message, reply)
        save_session(conv)
        return jsonify(reply=reply, primary_intent=primary,
                       urgent=delivered["urgent"], safety=delivered,
                       facts=conv["facts"], symptom_details=symptom_details(conv), turn=conv["turn_count"],
                       symptoms=symptoms_to_vietnamese(conv["confirmed_symptoms"]),
                       denied=symptoms_to_vietnamese(conv["denied_symptoms"]),
                       resolved=symptoms_to_vietnamese(conv["resolved_symptoms"]),
                       unknown=symptoms_to_vietnamese(conv.get("unknown_symptoms", [])),
                       language_entities=sorted(other_entities, key=lambda item: item["span"]),
                       reported_conditions=reported_condition_views(conv, definitions),
                       processing=processing, followup=None, dialogue=dialogue,
                       pending_question=conv.get("pending_question"), results=conv.get("last_results", []))
    message, g.information_query = separate_information(message)
    g.self_report = message
    conversational_intent = chat_intent(message)
    informational = (conversational_intent in INFORMATIONAL_INTENTS
                     or conversational_intent in LOOKUP_INTENTS and answers.pure(message)
                     and answers.topic_of(message, conv)[0] is not None)  # "lo quá, có sao hông" is a feeling
    if not informational:
        g.turn_affect = affect_observations(message)
    baseline_case = copy.deepcopy(conv)
    prior_question = conv.get("pending_question") or {}
    move = dialogue_move(message)
    short = short_answer_state(message)
    paused = bool(prior_question and conv.get("pending_paused"))
    safety_pending = bool(conv.get("safety_question"))
    changes = {} if informational else reported_condition_updates(
        message, conv, definitions, allow_reference=not (paused or safety_pending or other_reports))
    excluded_terms = {alias for code in changes for alias in definitions[code]["aliases"]}
    # After a detour, explicit mentions and typed slot values still apply. Bare
    # agreement or denial cannot be bound to a question about an older topic.
    baseline_understood = understand_turn(message, baseline_case, excluded_terms=excluded_terms,
                                          allow_implicit=not (paused or safety_pending or other_reports))
    asking_itch = prior_question.get("field") == "itch_location" and not (paused or safety_pending or other_reports)
    location_reply = None
    location_evidence = message
    if not (other_reports or safety_pending or informational or message.rstrip().endswith("?")):
        location_text = message
        if (paused and prior_question.get("field") == "itch_location"
                and conv.get("last_dialogue_outcome", {}).get("action") == "location_owner"
                and len(conv.get("messages", ())) >= 2
                and re.fullmatch(r"(?:cua )?(?:toi|tui|minh|em)", dialogue_phrase(message))):
            location_text = conv["messages"][-2]["content"]
            location_evidence = location_text + " — " + message
            asking_itch = True
        location_reply = itch_location(location_text, awaiting=asking_itch,
                                       known_throat=bool(conv["profile"].get("throat_itch")),
                                       known_skin=conv["facts"].get("itching", {}).get("location") == "da cổ")
    if location_reply:
        if asking_itch:
            baseline_case["pending_question"] = None
            g.question_answered, g.answer_source = True, "local"
        if location_reply in {"skin", "both", "replace"} and not any(
                "itching" in baseline_understood.get(f, ()) for f in FIELDS.values()):
            baseline_understood.setdefault("confirmed", []).append("itching")
        if location_reply == "replace_skin" and "itching" not in baseline_understood["denied"]:
            baseline_understood["denied"].append("itching")
    if g.turn_affect:
        separate_affect_mentions(baseline_understood, g.turn_affect)
    if guided() and not informational and (taken_back := intake.corrected(message, conv, baseline_understood)):
        baseline_understood.setdefault("denied", []).extend(taken_back)
    g.turn_understood = baseline_understood
    bowel = {} if informational else bowel_observation(
        message, conv, baseline_understood, allow_reference=not (paused or safety_pending or other_reports))
    baseline_understood["bowel_update"] = bowel
    awaiting_age = prior_question.get("field") == "age" and not (paused or safety_pending or other_reports)
    # The last reply invited the age in passing: a bare "30" answers it.
    if conv.get("age_invited") == conv["turn_count"] - 1 and re.fullmatch(r"\s*(?:(?:tôi|tui|mình|em) )?\d{2}\s*[.!]?\s*", message):
        awaiting_age = True
    age_update = age_statement(message, conv["profile"], awaiting=awaiting_age,
                               confirm_group=awaiting_age and prior_question.get("group_confirmation", False),
                               in_medical_context=bool(conv["facts"]))
    baseline_understood["age_update"] = age_update
    codes = {code for field in FIELDS.values() for code in baseline_understood.get(field, ())}
    if prior_question.get("symptom") in codes and not baseline_case.get("pending_question"):
        g.question_answered = True
        g.answer_source = "local"
    pending_field = prior_question.get("field")
    blocked_slot = paused or safety_pending or bool(other_reports)
    baseline_understood["block_relative_slots"] = blocked_slot
    if not (codes or changes or informational or safety_pending or other_reports):
        if correction := onset_correction(message, conv):
            baseline_understood["onset_correction"] = correction
        if not blocked_slot and "headache" in conv["confirmed_symptoms"]:
            if pending_field == "headache_side" and (location := headache_location(message, standalone=True)):
                baseline_understood["head_slot_answer"] = {"location": location}
            if pending_field == "headache_episode" and (length := episode_length(message, answer=True)):
                baseline_understood["head_slot_answer"] = {"episode_duration": length}
    if changes or (codes and (move != "vague" or codes != set(baseline_understood.get("unknown", ())))):
        move = None
    # Build a disposable case and check Safety before choosing a response route.
    # A short answer only contributes evidence if its pending question is in scope.
    safety_text = safety_report(message)
    safety_understood = baseline_understood
    if safety_text:
        if safety_text != message:
            safety_understood = extract_symptoms_with_context(safety_text)
        merge_facts(baseline_case, safety_understood)
        note_review_signs(safety_text, baseline_case)
        note_review_signs(safety_text, conv)
    guarded_case = safety_case(baseline_case, safety_understood)
    baseline_guard = assess_safety(safety_text, guarded_case)
    baseline_review = medical_review(guarded_case)
    if not (other_reports or other_flags or conv.get("urgent") or baseline_guard["urgent"] or baseline_review
            or pharmacy.answering(message, conv) or pharmacy.wants(original_message) or companion.risk_in(original_message)):
        g.before_turn = (copy.deepcopy(conv), codes)  # in case the answer below turns out to be stuck
    # Naming a relative is not reporting for one: "đám cưới chị em" still belongs to the speaker's own story.
    if not (other_codes or other_flags or other_review or conv.get("urgent") or baseline_guard["urgent"] or baseline_review
            or pharmacy.answering(message, conv) or pharmacy.wants(original_message) or companion.risk_in(original_message)):
        g.before_dialogue = copy.deepcopy(conv)
    # A same-day sign alone still goes to the model: it may see that this is an emergency.
    proposal, semantic_meta = active_semantic(original_message, conv, safety_first=bool(
        baseline_guard["urgent"] or conv.get("urgent") or other_flags))
    general_question = safety_text != message and not safety_text.strip(" .,!?;:")
    # The model may add an emergency the rules could not phrase; it never takes one away.
    mine, theirs = set(), set()
    if not (informational or general_question or safety_pending):
        mine, theirs = intake.danger_flags(original_message, g.get("intake"))
        if theirs:
            other_flags.update(theirs)
            conv["last_other_flags"] = sorted(other_flags)
        if mine:
            baseline_guard = {**baseline_guard, "urgent": True, "flags": sorted(set(baseline_guard["flags"]) | mine)}
    age_now = age_update.get("age")
    if understanding_layer.active() and g.get("before_dialogue") is not None:
        if fixed := understanding_layer.quick_answer(original_message, conv):
            g.dialogue = {"fixed": fixed}
    if understanding_layer.active() and not g.get("dialogue") and g.get("before_dialogue") is not None:
        g.dialogue = understanding_layer.local_reading(original_message, conv, baseline_understood)
    if (g.get("dialogue") and g.get("before_dialogue") is not None and not (mine or theirs)
            and g.dialogue.get("risk", "none") == "none" and not baseline_review and not safety_pending
            and not changes  # a named illness or a test result is recorded and answered by the older route
            and not (other_reports and understanding_layer.speaks_for_others(g.dialogue, original_message))
            and not danger_model.mood(original_message, 0.92)
            and conversational_intent not in understanding_layer.LEFT_TO_RULES
            and not understanding_layer.answered_by_rules(original_message, conversational_intent)
            and not (conversational_intent == "assessment" and understanding_layer.ASKS_WHICH_DISEASE.search(fold_text(message)))
            and not (answers.pure(original_message) and answers.reply(original_message, conv))
            and not intake.glucose(original_message) and not intake.pregnancy_test(original_message)
            and not intake.blood_pressure(original_message)  # the reading is compared with the published limit
            and (age_now is None or age_now >= 16) and "age_group" not in age_update):
        return dialogue_turn(conv, message, original_message, semantic_meta, conversational_intent, age_update,
                             baseline_understood)
    conv.pop("awaiting", None)
    complaint = {"changed": False, "target": None}
    found = reading(message)
    if found and (pharmacy.answering(message, conv) or pharmacy.only_about_buying(message, found)):
        found = None
    if found:
        found = intake.unclaimed(found, message, baseline_understood)
    if found and not (informational or general_question or safety_pending or other_reports):
        # Catalogue facts come from the symptom rules; only a validated model answer may add to them.
        heard = g.get("intake") or {**found, "findings": [
            row for row in found["findings"] if row["code"] in conv["facts"] and row["state"] in {"absent", "resolved"}]}
        if heard["findings"] and (added := intake.add_findings(message, baseline_understood, heard, conv["facts"], excluded_terms)):
            codes.update(added)
            move = None
            g.semantic_use = "validated_facts"
            # Facts the model surfaced can only add warnings, never remove one.
            if safety_text == message:
                merge_facts(baseline_case, baseline_understood)
                baseline_guard = assess_safety(safety_text, safety_case(baseline_case, safety_understood))
                if mine:  # re-reading the rules must not drop what the model reported (L-297)
                    baseline_guard = {**baseline_guard, "urgent": True, "flags": sorted(set(baseline_guard["flags"]) | mine)}
                baseline_review = medical_review(safety_case(baseline_case, safety_understood))
        spoken = {**found, "findings": [row for row in found["findings"] if row["quote"] in message]}
        complaint = intake.update_complaints(message, conv, spoken, coded=bool(baseline_understood.get("confirmed")),
                                            feeling=bool(g.turn_affect), buying=pharmacy.wants(message),
                                            present={code for field in FIELDS.values()
                                                     for code in baseline_understood.get(field, ())}
                                            | set(conv["facts"]))
    if proposal:
        g.turn_cloud_labels = proposal.get("intents", [])
        if not (informational or general_question or safety_pending):
            g.turn_affect = affect_observations(message, proposal.get("affect", ()))
            added, g.turn_candidates, g.turn_reconciliation = reconcile_symptom_proposals(
                message, baseline_understood, proposal, conv["facts"], excluded_terms=excluded_terms)
            if added:
                codes.update(added)
                move = None
                g.semantic_use = "validated_facts"
                if not paused and any(m["code"] == prior_question.get("symptom") and m["code"] in added
                                      and m["temporal"] == "current" for m in baseline_understood["mentions"]):
                    baseline_case["pending_question"] = None
                    g.question_answered, g.answer_source = True, "semantic"
    if not (informational or general_question or safety_pending) and local_sleep_report(
            message, baseline_understood, excluded_terms=excluded_terms):
        codes.add("restlessness")
        move = None
    if not (informational or general_question or safety_pending) and local_urge_report(
            message, baseline_understood, conv["facts"], excluded_terms=excluded_terms):
        codes.add("frequent_urination")
        move = None
    primary, conversational_intent = route_turn(message, conv, baseline_understood, conversational_intent, move, changes,
                                                general_question=general_question, affect=g.turn_affect)
    itch = THROAT_ITCH.search(fold_text(message))
    clarify_itch = (itch and "itching" not in codes and not (informational or general_question)
                    and not re.search(r"\b(?:neu|khong|chua|het|tung)\b[^,;.!?]*$", itch.string[:itch.start()]))
    if location_reply:
        primary = "clarification" if asking_itch else "medical_symptom"
        conversational_intent = "symptoms"
    elif (asking_itch and (short and not (codes or changes or age_update)
                           or codes == {"itching"} and "itching" in baseline_understood["denied"])):
        primary, conversational_intent = "clarification", "location_retry"
    elif (paused and prior_question.get("field") == "itch_location" and not codes
          and not (safety_pending or other_reports or informational)
          and itch_location(message, awaiting=True)):
        primary, conversational_intent = "unknown", "location_owner"
    elif clarify_itch and primary == "unknown":
        primary, conversational_intent = "medical_symptom", "symptoms"
    if baseline_understood.get("past_answer"):
        primary, conversational_intent = "clarification", "symptoms"
    group_time = None
    if not (codes or changes or paused or safety_pending or other_reports or informational):
        group_time = shared_onset(conv, message)
        if group_time:
            primary, conversational_intent = "clarification", "shared_onset"
            baseline_understood["block_relative_slots"] = True
            move = None
    if not changes and not informational and test_result_fragment(message):
        primary, conversational_intent = "unknown", "condition_reference"
    if safety_pending and (short or move == "acknowledgement"):
        if short == "denied" and safety_check_is_current(conv):
            conv.pop("safety_question", None)
            primary, conversational_intent = "emotional_support", "safety_answer"
        else:
            primary, conversational_intent = "emotional_support", "safety_recheck"
    elif paused and not (codes or changes or age_update):
        trend_fragment = move in {"ongoing", "unchanged", "progress"} and not progress_symptom(conv, message)
        onset = duration_answer(message)
        active = conv["confirmed_symptoms"]
        pause_reason = conv["pending_paused"]
        clear_onset = (onset and prior_question.get("field") in {"duration", "abdominal_duration"}
                       and not (safety_pending or other_reports) and len(active) == 1
                       and conv["facts"][active[0]]["turn"] == conv["turn_count"] - 2
                       and (pause_reason == "greeting"
                            or (pause_reason == "mental_health" and fold_text(onset[0]).startswith("tu "))
                            or (pause_reason == "off_topic" and onset[1])))
        fragment = (short or trend_fragment
                    or fold_text(message).strip(" .!?") in {"roi", "chua"}
                    or (not clear_onset and ((onset and primary != "emotional_support")
                                             or (primary == "clarification" and conversational_intent == "symptoms"))))
        if fragment and not re.search(r"\b(?:lam viec|ca dem|tang ca|di lam|di hoc|thuc khuya|lam ca)\b", fold_text(message)):
            primary, conversational_intent = "unknown", "confirm_reference"
    if other_reports and primary == "unknown":
        primary, conversational_intent = "medical_symptom", "symptoms"
    context = g.question_before
    bound = None
    joint = False
    answer_scope = context and not (paused or safety_pending or changes or age_update or informational or general_question
                                    or baseline_guard["urgent"] or baseline_review or conv.get("urgent") or other_flags or other_review)
    eligible_answer = answer_scope and not other_reports
    if answer_scope and other_reports and not codes and context["field"] in {"onset", "duration", "severity", "frequency", "location"}:
        # A detached answer before a report about someone else still belongs to the active question.
        first = message.strip(" ,.;")
        if first and original_message.startswith(first) and original_message[len(first):len(first) + 1] in {",", ".", ";"}:
            bound = resolve_question_answer(first, context, None)
            if bound:
                primary, conversational_intent = "clarification", "pending_answer"
                g.question_bound = True
                move = None
    if eligible_answer and (codes or g.turn_affect or g.information_query) and conversational_intent in {"symptoms", "mental_health"}:
        bound = joint_question_answer(message, context, proposal)
        if bound and any(bound["target"] in baseline_understood.get(field, ()) for field in ("denied", "resolved", "unknown")):
            bound = None
        if bound:
            joint = bool(codes)
            g.question_bound = True
            if bound["source"] == "semantic":
                g.semantic_use = "validated_pending_answer"
            if not joint:
                primary, conversational_intent = "clarification", "pending_answer"
    if (eligible_answer and not bound and not codes and (not move or context["field"] == "severity")
            and conversational_intent in {"clarification", "symptoms", "slot_reference", "progress"}):
        bound = resolve_question_answer(message, context, proposal)
        if bound and bound["corroborated"]:
            g.semantic_use = "agrees_with_local_answer"
        legacy_answer = baseline_understood.get("head_slot_answer") or (
            context["field"] == "onset" and pending_field in {"duration", "abdominal_duration"} and duration_answer(message))
        if legacy_answer:
            # These forms already have a typed local route and established wording.
            bound = None
        if bound:
            primary, conversational_intent = "clarification", "pending_answer"
            g.question_bound = True
            move = None
            if bound["source"] == "semantic":
                g.semantic_use = "validated_pending_answer"
            if bound["field"] == "presence":
                baseline_understood.setdefault(FIELDS[bound["value"]], []).append(bound["target"])
                codes = {bound["target"]}
        elif not legacy_answer and ((proposal or {}).get("answer") or (
                context["field"] not in {"onset", "duration", "age"} and duration_answer(message))):
            primary, conversational_intent = "unknown", "pending_mismatch"
    # Mốc tự khai ngay sau một dấu hiệu mới không trả lời câu hỏi có/không.
    if (eligible_answer and not bound and not codes and context["field"] == "presence"
            and conversational_intent == "pending_mismatch" and (stamp := duration_answer(message))
            and fold_text(stamp[0]).startswith("tu ")):
        recent = [code for code in conv["confirmed_symptoms"]
                  if conv["facts"][code]["turn"] == conv["turn_count"] - 1
                  and not conv["facts"][code].get("duration")]
        if len(recent) == 1:
            baseline_understood["onset_answer"] = stamp
            baseline_understood["onset_target"] = recent[0]
            primary, conversational_intent = "clarification", "symptoms"
    if proposal and not (other_reports or paused or safety_pending or changes or move or general_question):
        if primary in {"medical_symptom", "clarification"} and conversational_intent not in INFORMATIONAL_INTENTS:
            count = sum(map(len, baseline_understood.get("fact_slot_values", {}).values()))
            reconcile_semantic_slots(message, conv, baseline_understood, proposal)
            if sum(map(len, baseline_understood.get("fact_slot_values", {}).values())) > count:
                g.semantic_use = "validated_slots"
        if conversational_intent in {"clarification", "symptoms"} and primary in {"unknown", "medical_symptom"}:
            if g.turn_candidates:
                g.semantic_use = "candidate_question"
                baseline_understood["language_suggestions"] = [item["code"] for item in g.turn_candidates]
                primary, conversational_intent = "medical_symptom", "symptoms"
            elif (not codes and not prior_question
                    and (unmapped := uncertain_complaints(message, proposal))):
                g.turn_unmapped = unmapped
                primary, conversational_intent = "unknown", "semantic_unmapped"
                g.semantic_use = "unmapped_clarification"
    if not g.turn_unmapped:
        g.turn_unmapped = uncertain_complaints(message)
    if g.turn_unmapped and primary == "unknown" and conversational_intent == "clarification":
        conversational_intent = "semantic_unmapped"
    if intent == "help":
        primary, conversational_intent = "casual", "about"
    prior_flags = set(conv.get("safety_flags", ()))
    new_flags = set(baseline_guard["flags"]) - prior_flags
    if "self_harm_risk" in new_flags:
        conv.pop("safety_question", None)
        primary, conversational_intent = "emotional_support", "mental_health"
    elif (new_flags or baseline_review and baseline_review != medical_review(conv)) and primary in {
            "casual", "off_topic", "unknown", "health_information"}:
        primary, conversational_intent = "medical_symptom", "symptoms"
        baseline_understood = safety_understood
    informational = conversational_intent in INFORMATIONAL_INTENTS or conversational_intent == "hypothetical_measurement"
    clinical = (primary in {"medical_symptom", "clarification"} and not informational
                and conversational_intent not in {"resume", "skip_question"})
    # Một phỏng đoán lúc phân tích câu chỉ là câu trả lời khi được nhận vào hồ sơ.
    if not clinical:
        g.question_answered, g.answer_source = False, None
    side_turn = primary in {"casual", "off_topic", "unknown", "emotional_support"}
    if side_turn and not (baseline_guard["urgent"] or conv.get("urgent") or other_flags or other_review):
        reply = side_reply(conv, message, conversational_intent)
        affect = [item for item in g.turn_affect if item["state"] == "present" and item["temporal"] == "current"]
        if (conversational_intent == "mental_health" and not baseline_review
                and not conv.get("safety_question") and any(item["source"] == "groq" for item in affect)):
            lead, _ = acknowledge_affect(conv, affect, ())
            reply, _ = render_response(plan_response(reply, lead, [item["kind"] for item in affect], physical=False))
        if g.information_query and not baseline_review:
            reply += "\n\n" + information_reply(g.information_query, conv)
        # Một câu hỏi ngoài lề có thể khiến câu đáp ngắn mất tham chiếu.
        competing_question = message.rstrip().endswith("?") or re.search(
            r"\b(?:khong|hong|la gi|la sao|the nao)(?: vay)?[!. ]*$|\b(?:cho (?:toi|tui|minh|em) hoi|xin hoi)\b",
            fold_text(message))
        interrupts = (conversational_intent != "off_topic" or competing_question or prior_question.get("field") == "age"
                      or conv["facts"].get(prior_question.get("symptom"), {}).get("state") == "unknown")
        keeps_context = (conversational_intent in {"acknowledgement", "confirm_reference", "condition_reference",
                                                  "pending_mismatch", "age_clarification", "description_help"}
                         or (paused and conversational_intent == "clarification"))
        if conv.get("pending_question") and interrupts and not keeps_context:
            conv["pending_paused"] = conversational_intent
        if primary == "emotional_support":
            conv["focus"] = "mental_health"
        conv["last_dialogue_move"] = move
        # "Tôi 35 tuổi, uống thuốc gì được": the question is not answered, the age is still kept.
        if conversational_intent == "medicine_advice" and "age" in baseline_understood.get("age_update", {}):
            conv["profile"].pop("age_group", None)
            conv["profile"].pop("age_range", None)
            conv["profile"]["age"] = baseline_understood["age_update"]["age"]
        if complaint["changed"]:
            reply = intake.complaint_reply(conv, reply, complaint, coded=bool(codes & set(conv["confirmed_symptoms"])))
        elif (guided() and not baseline_review and reply.startswith(intake.UNHEARD)
                and (note := intake_detail(message, conv)
                     or intake.fallback(message, reading(message) or intake.EMPTY, conv))):
            reply = note
        elif guided() and conv.get("complaints") and conversational_intent == "assessment":
            reply = intake.recap(conv, [], conv.get("last_results", []))
        if not (baseline_review or pharmacy.answering(message, conv) or pharmacy.only_about_buying(message, reading(message))):
            reply = intake.notes(message, conv, reply, bool(conv["confirmed_symptoms"]), reading(message))
            reply = intake.confirm_age(conv, reply, g.get("age_before"))
        if conversational_intent == "summary":
            reply = intake.summary_extra(conv, reply)
        side_processing = {"understanding": {"provider": "offline_intent"},
                           "diagnosis": {"provider": "not_requested"},
                           "response_provider": "offline_intent", **semantic_meta}
        if (conv.get("processing", {}).get("diagnosis", {}).get("action") == "same_day"):
            reply += "\n\nVới các dấu hiệu thể chất đã ghi nhận, khuyến nghị đi khám trong ngày vẫn áp dụng."
            side_processing["diagnosis"]["action"] = "same_day"
        elif baseline_review:
            reply += "\n\n" + medical_review_reply(baseline_review)
            side_processing["diagnosis"]["action"] = "prompt_review"
        reply, voice = companion.apply(original_message, conv, reply, intent=conversational_intent,
                                       skip=bool(baseline_review or other_flags or pharmacy.wants(original_message)
                                                 or pharmacy.answering(message, conv)),
                                       fresh=heard_this_turn(conv), reading=reading(message),
                                       allow_model=companion_model_allowed(), deadline=g.get("model_deadline"))
        if voice:
            side_processing["companion"] = voice
        if conversational_intent != "mental_health":
            reply = pharmacy.apply(original_message, conv, reply, same_day=bool(baseline_review),
                                   reports=reported_condition_views(conv, definitions))
        if not (conversational_intent == "mental_health" or companion.risk_in(original_message)):
            reply = intake.direct_answer(original_message, conv) or intake.test_needed(original_message, conv) or (
                intake.relative_severity(original_message, conv)) or intake.compare_condition(original_message, conv, reply) or (
                intake.bare_age(original_message, conv) if reply.startswith("Mình chưa hiểu rõ ý bạn") else None) or reply
            if pressure := intake.blood_pressure(original_message):
                reply = pressure
        aid = None
        if not companion.risk_in(original_message) and not baseline_review and (aid := intake.first_aid(original_message, conv)):
            reply = aid
        reply = companion.abortion_note(original_message, reply)
        dialogue = dialogue_outcome(conv, conversational_intent)
        side_processing = finish_processing(conv, side_processing, dialogue["action"], primary)
        conv["last_side_processing"] = side_processing
        if guided() and not (conv.get("urgent") or other_flags or baseline_review):
            reply = intake.relative_care(original_message, conv, reply)
        if not (conv.get("urgent") or other_flags or baseline_review):
            reply = rescued(conv, original_message, reply)
            reply = followup_core.carry_on(conv, reply, original_message)
        # The less a sentence was understood, the more it needs the emergency check: this path used to skip it.
        if not (companion.risk_in(original_message) or informational or aid):
            asked_before = reply
            reply, suspicion = danger_model.note(conv, original_message, reply,
                                                 silent=not (baseline_review or answers.pure(original_message)))
            if suspicion:
                side_processing["danger"] = suspicion
                if suspicion["status"] == "asked" and asked_before.startswith((companion.SMALL_TALK_REPLY, companion.UNREAD_REPLY[:20])):
                    reply = reply.removesuffix("\n\n" + asked_before)
        reply = remember(conv, original_message, reply)
        save_session(conv)
        return jsonify(reply=reply, primary_intent=primary, conversation_intent=conversational_intent,
                       intent=intent or primary, turn=conv["turn_count"], urgent=False, safety=safety_view(conv),
                       facts=conv["facts"], symptom_details=symptom_details(conv),
                       symptoms=symptoms_to_vietnamese(conv["confirmed_symptoms"]),
                       denied=symptoms_to_vietnamese(conv["denied_symptoms"]), resolved=symptoms_to_vietnamese(conv["resolved_symptoms"]),
                       unknown=symptoms_to_vietnamese(conv["unknown_symptoms"]), language_entities=other_entities,
                       followup=None, pending_question=conv.get("pending_question"), results=conv.get("last_results", []), dialogue=dialogue,
                       reported_conditions=reported_condition_views(conv, definitions),
                       complaints=intake.complaint_lines(conv), complaint_cards=intake.complaint_cards(conv), processing=side_processing)
    understood = baseline_understood
    conflicts = unresolved_conflicts(message, baseline_understood) if clinical else set()
    if (clinical and not move and not changes and not bowel and not conflicts and not other_flags
            and not baseline_guard["urgent"] and not conv.get("urgent") and not (baseline_review or other_review)
            and "mentions" in baseline_understood and (baseline_understood.get("unparsed_complaint")
                                                      or not contextual_assessment(baseline_case))):
        allow_external = not (other_reports or safety_pending)
        understood = understand_automatic(
            message, conv, baseline_understood,
            groq_consent=allow_external and g.get("groq_consent", False),
            claim_cloud=claim_cloud_attempt if allow_external else (lambda: False),
        )
    # Unaccented words are too ambiguous to record when the rules only dare to ask about them.
    if complaint["changed"] and g.get("intake") is None and message.isascii() and understood.get("language_suggestions"):
        conv["complaints"] = [row for row in conv.get("complaints", ()) if row["turn"] != conv["turn_count"]]
        conv.pop("complaint_question", None)
        complaint = {"changed": False, "target": None}
    g.turn_understood = understood
    clinical = clinical and conversational_intent not in INFORMATIONAL_INTENTS
    conv["profile_updates"] = {}
    onset_context = None
    episode = {}
    previous_facts = conv["facts"].copy()
    if clinical:
        conv["pending_question"] = baseline_case["pending_question"]
        understood["age_update"] = age_update
        if conflicts:
            understood = {**understood, **{field: [code for code in understood.get(field, ()) if code not in conflicts]
                                           for field in FIELDS.values()}}
            understood["unknown"].extend(sorted(conflicts))
        if conversational_intent == "onset_revision":
            understood["onset_answer"] = duration_answer(message)
        if conversational_intent == "onset_correction":
            _, understood["onset_answer"] = understood["onset_correction"]
        update_profile(conv, message, understood)
        if location_reply in {"throat", "both", "replace_skin"}:
            # Ghi nguyên mô tả ngoài từ vựng, không tạo mã ngứa da/đau họng.
            conv["profile"]["throat_itch"] = {"turn": conv["turn_count"], "evidence": location_evidence}
        elif location_reply in {"cleared", "withdrawn", "replace"}:
            conv["profile"].pop("throat_itch", None)
        merge_facts(conv, understood)
        if location_reply in {"skin", "both", "replace"} and "itching" in conv["confirmed_symptoms"]:
            store_slots(conv["facts"]["itching"], {"location": ("da cổ", location_evidence)}, conv["turn_count"])
        if group_time and conversational_intent == "shared_onset":
            targets, stamp = group_time
            for code in targets:
                fact = conv["facts"][code]
                store_slots(fact, {"duration": (stamp, message)}, conv["turn_count"])
                fact["time_kind"] = duration_kind(stamp)
            if targets and pending_field == "duration" and (not prior_question.get("target_symptom")
                                                           or prior_question["target_symptom"] in targets):
                conv["pending_question"] = None
        if bound:
            if bound["field"] == "presence" or store_question_detail(conv, bound):
                conv["pending_question"] = None
                g.question_answered = True
                g.answer_source = bound["source"]
                g.context_answer = {**bound, "id": context["id"]}
        elif (prior_question and conv["pending_question"] is None and not conflicts
              and (not prior_question.get("symptom") or prior_question["symptom"] in codes)):
            g.question_answered = True
            g.answer_source = "local"
        for code, slots in understood.get("fact_slot_values", {}).items():
            if code in conv["confirmed_symptoms"]:
                store_slots(conv["facts"][code], slots, conv["turn_count"])
        if conversational_intent == "episode_timing":
            episode = episode_answer(message)
            symptom = visible_symptom_codes(conv["confirmed_symptoms"])[0]
            conv["facts"][symptom].update(episode, turn=conv["turn_count"])
            if "recurrence" in episode and prior_question.get("field") in {"duration", "abdominal_duration"}:
                conv["pending_question"] = None
        if conversational_intent == "intermittent":
            target = onset_target(conv, prior_question)
            value = message.strip(" .!?")
            store_slots(conv["facts"][target], {"frequency": (value, value)}, conv["turn_count"])
            conv["pending_question"] = prior_question
        if conversational_intent == "onset_context":
            onset_context = re.sub(r"^m[ớo]i b[ịi] ", "", message.strip(" .!?…"), flags=re.I)
            conv["facts"][conv["confirmed_symptoms"][0]]["circumstance"] = onset_context
            conv["pending_question"] = prior_question
        # "Sáng nay uống một viên panadol rồi" times the medicine, not the symptom.
        if not codes and (onset := understood.get("onset_answer")) and not pharmacy.tells_medicine(message):
            correction = understood.get("onset_correction")
            target = correction[0] if correction else understood.get("onset_target") or onset_target(conv, prior_question)
            if target:
                fact = conv["facts"][target]
                when, onset_context = onset
                evidence = message
                if when in message:
                    tail = message[message.index(when) + len(when):]
                    endpoint = re.match(r"\s+(?:đến|den|tới|toi) (?:(?:bây|bay) )?(?:giờ|gio|nay)\b", tail, re.I)
                    evidence = when + (endpoint[0] if endpoint else "")
                store_slots(fact, {"duration": (when, evidence)}, conv["turn_count"])
                fact["time_kind"] = duration_kind(when)
                if onset_context:
                    context = fact.get("circumstance")
                    if not context:
                        fact["circumstance"] = onset_context
                    elif onset_context.casefold() not in context.casefold():
                        fact["circumstance"] = f"{context} · {onset_context}"
                if correction and target == "abdominal_pain":
                    conv["profile"]["abdominal_duration"] = when
        # Phủ định sốt đóng cả câu hỏi về sốt cao, kể cả khi đã tạm dừng.
        if ((conv.get("pending_question") or {}).get("symptom") == "high_fever"
                and conv["facts"].get("fever", {}).get("state") in {"absent", "resolved"}):
            conv["pending_question"] = None
        if conv["pending_question"] != (prior_question or None):
            conv.pop("pending_paused", None)
        pending_field = (conv.get("pending_question") or {}).get("field", "")
        if ((pending_field == "duration" and not conv["confirmed_symptoms"])
                or (pending_field.startswith("headache_") and "headache" not in conv["confirmed_symptoms"])
                or (pending_field.startswith("abdominal_") and "abdominal_pain" not in conv["confirmed_symptoms"])):
            conv["pending_question"] = None
    if changes and clinical:
        reports = conv.setdefault("reported_conditions", {})
        for code, item in changes.items():
            previous = reports.get(code, {}).get("state")
            if previous in {"test_positive", "clinician_reported"} and item["state"] in {"reported", "suspected"}:
                item["state"] = previous
            reports[code] = item
        if (conv.get("pending_question") or {}).get("condition") in changes:
            conv["pending_question"] = None
    if (conversational_intent == "information" or g.information_query) and conv.get("pending_question"):
        conv["pending_paused"] = "information"
    guarded_case = safety_case(conv, safety_understood)
    guard = assess_safety(safety_text, guarded_case)
    # A warning is retained for this session; a language model or later unrelated
    # message cannot silently dismiss an earlier safety event.
    guard["urgent"] = guard["urgent"] or baseline_guard["urgent"] or bool(conv.get("urgent"))
    guard["flags"] = sorted(set(guard["flags"] + baseline_guard["flags"] + conv.get("safety_flags", [])))
    review = medical_review(guarded_case)
    present = conv["confirmed_symptoms"]
    denied = symptoms_to_vietnamese(conv["denied_symptoms"])
    resolved = symptoms_to_vietnamese(conv["resolved_symptoms"])
    resolved_now = {code for code in conv["resolved_symptoms"]
                    if conv["facts"][code]["turn"] == conv["turn_count"]}
    newly_resolved = symptoms_to_vietnamese([c for c in conv["resolved_symptoms"] if c in resolved_now])
    display = symptoms_to_vietnamese(present)
    diagnosis = {"provider": "safety_rules" if guard["urgent"] else "not_requested"}
    inference = {"results": [], "uncertain": True, "gap": 0}
    followup = None
    executed_action = None
    if guard["urgent"]:
        executed_action = "emergency"
        conv["pending_question"] = None
        reply = (intake.with_first_aid(emergency_reply(guard["flags"]), original_message, conv, guard["flags"])
                 or still_urgent(original_message, conv, emergency_reply(guard["flags"])))
        if conversational_intent == "summary" and not other_flags:
            reply += "\n\n" + compose_reply(conv, inference, "summary", message)
        if other_flags:
            reply += "\n\n" + emergency_reply(other_flags, other_person=True)
    elif other_flags:
        executed_action = "emergency_other"
        if conv.get("pending_question"):
            conv["pending_paused"] = "other_report"
        alert = emergency_reply(other_flags, other_person=True)
        reply = (intake.with_first_aid(alert, original_message, conv, other_flags)
                 or "\n\n".join(filter(None, [waiting_help(original_message, other_flags, conv), alert])))
    elif review or other_review:
        executed_action = "medical_review"
        if review:
            conv["pending_question"] = None
        elif conv.get("pending_question"):
            conv["pending_paused"] = "other_report"
        diagnosis = {"provider": "safety_rules", "status": "assessment_recommended",
                     "action": review_action(review + other_review)}
        advice = [medical_review_reply(review), medical_review_reply(other_review, other_person=True)]
        reply = "\n\n".join(filter(None, advice))
        if conversational_intent == "summary":
            reply += "\n\n" + compose_reply(conv, inference, "summary", message)
    elif understood.get("ambiguous_reference"):
        executed_action = "clarification"
        conversational_intent = "clarification"
        reply = "Bạn đang nói triệu chứng nào đã hết? Bạn có thể nêu tên triệu chứng giúp mình."
    else:
        profile = conv.get("profile", {})
        purpose = (g.question_before or {}).get("purpose")
        continuing = (purpose in {"assessment", "care"} and clinical and not conflicts
                      and conversational_intent in {"symptoms", "pending_answer", "age_preference", "vague",
                                                    "temperature_unavailable", "onset_unknown"}
                      and (g.get("question_answered") or conversational_intent in {"temperature_unavailable", "onset_unknown"}))
        if (age_update and conv.get("last_results") and age_scope(profile) != "adult"
                and conversational_intent in {"symptoms", "age_preference"}):
            # Giải thích vì sao nhận định dành cho người lớn vừa bị rút.
            conversational_intent = "assessment"
        unavailable = conversational_intent if continuing and not g.get("question_answered") else None
        if continuing:
            conversational_intent = purpose
            move = None
            if unavailable:
                conv["pending_question"] = None
        if present or profile.get("temperature_c") is not None:
            matched = assess_case(conv, corroborate=not conflicts)
            if matched is not None:
                inference = matched
                diagnosis = matched["diagnosis"]
            else:
                inference["needs_age"] = (age_scope(profile) == "unknown" and bool(set(present) - {DIFFICULTY_SWALLOWING}) and
                                          conversational_intent in {"assessment", "care"})
                status = {"unknown": "age_unknown", "minor": "age_ineligible"}.get(age_scope(profile), "insufficient_evidence")
                diagnosis = {"provider": "knowledge_base", "status": status}
        # A letter-similarity guess must not be asked about a sentence the model has already read.
        model_read = (g.get("intake") is not None or complaint["changed"]) and not g.turn_candidates
        suggestions = [] if model_read else understood.get("language_suggestions", [])
        # "Chán ghê" is a mood; appetite is only asked about when eating is mentioned.
        if not re.search(r"\b(?:an|com|bua|ngon)\b", fold_text(original_message)):
            suggestions = [code for code in suggestions if code != "loss_of_appetite"]
        suggestions = [code for code in suggestions
                       if code not in PART_NAMED or re.search(rf"\b(?:{PART_NAMED[code]})\b", fold_text(original_message))]
        has_update = (changes or conv["profile_updates"] or understood.get("fact_slot_values")
                      or any(understood.get(field) for field in FIELDS.values()))
        clarify = (conversational_intent == "symptoms" and not has_update
                   and (not suggestions or inference.get("priority"))
                   and (present or conv.get("reported_conditions") or conv.get("pending_question")
                        or understood.get("unparsed_complaint")))
        if conflicts and not inference.get("priority"):
            executed_action = "clarification"
            inference = {"results": [], "uncertain": True, "gap": 0}
            diagnosis = {"provider": "knowledge_base", "status": "conflicting_evidence"}
            label = ", ".join(symptoms_to_vietnamese(sorted(conflicts))).lower()
            reply = f"Mình hiểu lời kể về {label} theo hai cách khác nhau. Hiện bạn còn thấy dấu hiệu nào trong số đó?"
            if len(conflicts) == 1:
                symptom = next(iter(conflicts))
                reply = f"Mình chưa rõ hiện bạn còn {label} hay đã hết. Bạn xác nhận giúp mình nhé."
                conv["pending_question"] = {"kind": "clarification", "symptom": symptom,
                                            "text": f"Hiện bạn còn {label} không?"}
                activate_question(conv)
        elif conversational_intent == "location_retry" and not inference.get("priority"):
            executed_action = "clarification"
            reply = ("Mình ghi nhận bạn không ngứa ngoài da cổ. Bạn có ngứa trong họng hay ở chỗ khác không?"
                     if "itching" in understood.get("denied", ()) else
                     "Mình chưa rõ vị trí. Bạn ngứa trong họng hay ngoài da cổ?")
        elif location_reply and not inference.get("priority"):
            executed_action = "clarification"
            if location_reply in {"cleared", "withdrawn"}:
                reply = ("Bạn đã hết ngứa trong họng. Mình đã cập nhật lại." if location_reply == "cleared"
                         else "Mình đã bỏ mô tả ngứa trong họng.")
            else:
                details = []
                if conv["profile"].get("throat_itch"):
                    details.append("ngứa trong họng")
                if "itching" in present:
                    details.append("ngứa da ở cổ")
                reply = "Mình ghi nhận " + " và ".join(details) + "."
            extra = set(understood.get("confirmed", ())) - {"itching"}
            if extra:
                reply += " Bạn cũng vừa kể là có " + ", ".join(symptoms_to_vietnamese(sorted(extra))).lower() + "."
        elif (conversational_intent == "symptoms" and not inference.get("priority")
              and clarify_itch):
            executed_action = "clarification"
            reply = "Bạn thấy ngứa bên trong họng hay ở vùng da ngoài cổ?"
            if denied_codes := understood.get("denied"):
                labels = ", ".join(symptoms_to_vietnamese(denied_codes)).lower()
                reply = f"Mình ghi nhận bạn không có {labels}. " + reply
            if not codes:
                conv["pending_question"] = {"kind": "clarification", "field": "itch_location", "text": reply}
                activate_question(conv)
            elif not present and (conv.get("pending_question") or {}).get("kind") == "differential":
                conv["pending_question"] = None
                conv.pop("pending_paused", None)
            elif conv.get("pending_question"):
                conv["pending_paused"] = "clarification"
        elif (conversational_intent == "symptoms" and not inference.get("priority")
              and re.search(r"\b(?:lo|so(?! mui\b))\b", fold_text(message))
              and (uncertain := [c for c in understood.get("unknown", ())
                                 if conv["facts"].get(c, {}).get("temporal") == "current"])):
            executed_action = "clarification"
            target = next((c for c in ("shortness_of_breath", "chest_pain") if c in uncertain), uncertain[0])
            label = symptoms_to_vietnamese([target])[0].lower()
            reply = f"Mình hiểu bạn đang lo. Ngay lúc này bạn có thực sự thấy {label} không?"
            conv["pending_question"] = {"kind": "clarification", "symptom": target, "text": reply}
            activate_question(conv)
        elif (conversational_intent == "symptoms" and len(codes) > 1 and not inference.get("priority")
              and all(conv["facts"].get(c, {}).get("temporal") == "past" for c in codes)):
            executed_action = "clarification"
            labels = ", ".join(symptoms_to_vietnamese(sorted(codes))).lower()
            reply = f"Bạn kể trước đó có {labels}. Hiện tại bạn còn gặp dấu hiệu nào?"
            if conv.get("pending_question"):
                conv["pending_paused"] = "clarification"
        elif (conversational_intent == "symptoms" and len(codes) == 1 and not inference.get("priority")
              and (past_sign := next(iter(codes))) and conv["facts"].get(past_sign, {}).get("temporal") == "past"
              and conv["facts"][past_sign]["state"] == "unknown" and not conv["confirmed_symptoms"]):
            executed_action = "clarification"
            label = symptoms_to_vietnamese([past_sign])[0].lower()
            when = (detail_duration(message) or "trước đó").lower()
            reply = f"Bạn kể {when} có {label}. Hiện tại bạn còn gặp tình trạng này không?"
            conv["pending_question"] = {"kind": "clarification", "symptom": past_sign, "text": reply}
            activate_question(conv)
        elif (conversational_intent == "symptoms" and codes and not inference.get("priority")
              and understood.get("unknown") and (UNCERTAIN_PRESENCE.search(fold_assertions(message))
                  or re.search(r"\b(?:hinh nhu|co le)\b", fold_text(message))
                  or re.search(r"\b(?:co|bi)\b.+\bhay (?:khong|hong)\b", fold_text(message)))
              and all(conv["facts"].get(c, {}).get("state") == "unknown" for c in codes)):
            executed_action = "clarification"
            label = ", ".join(symptoms_to_vietnamese(sorted(codes))).lower()
            if len(codes) > 1:
                conv["pending_question"] = None
                conv.pop("pending_paused", None)
                reply = f"Trong các dấu hiệu vừa kể ({label}), bạn nhớ rõ mình có dấu hiệu nào?"
            else:
                reply = f"Mình để {label} ở trạng thái chưa rõ. Hiện bạn có {label} không?"
                conv["pending_question"] = {"kind": "clarification", "symptom": next(iter(codes)), "text": reply}
                activate_question(conv)
        elif conversational_intent in {"swallowing_question", "swallowing_history", "swallowing_able", "swallowing_absent",
                                       "swallowing_resolved"} and not inference.get("priority"):
            reply = side_reply(conv, message, conversational_intent)
            if emotion_kind(fold_text(message)):
                reply = "Mình nghe là chuyện này cũng đang làm bạn lo. " + reply
                if conversational_intent == "swallowing_question":
                    executed_action = "empathy_and_clarify"
            if conv.get("pending_question"):
                conv["pending_paused"] = conversational_intent
        elif conversational_intent == "resume" and not inference.get("priority"):
            # Nhắc lại chủ đề không xác nhận dấu hiệu trong câu hỏi cũ.
            g.question_answered, g.answer_source = False, None
            question = conv.get("pending_question")
            topics = set(conv.get("pending_topics", ()))
            if question and question.get("symptom"):
                topics.add(question["symptom"])
            if question and paused and codes and not codes & topics:
                executed_action = "confirm_reference"
                reply = "Bạn muốn kể thêm về dấu hiệu vừa nhắc, hay quay lại câu mình hỏi trước đó? Bạn nói rõ thêm một chút nhé."
            else:
                conv.pop("pending_paused", None)
                conv.pop("last_other_report", None)
                conv["focus"] = "symptoms"
                conv["symptom_resume_turn"] = conv["turn_count"]
                reply = "Ừ, mình quay lại phần sức khỏe nhé. "
                named = [SYMPTOM_DISPLAY[code] for code in codes if code in SYMPTOM_DISPLAY]
                if named and not question:
                    reply = (f"Ừ, mình quay lại phần sức khỏe, chuyện {named[0].lower()} nhé. Bạn bổ sung giúp mình: hiện còn bị không, kéo dài bao lâu rồi "
                             "và điều gì làm nó nặng hơn?")
                else:
                    reply += question["text"] if question else "Bạn muốn bổ sung điều gì?"
        elif conversational_intent == "skip_question" and not inference.get("priority"):
            conv["pending_question"] = None
            conv.pop("pending_paused", None)
            reply = "Ừ, mình bỏ qua câu đó. Bạn có thể kể tiếp điều thấy quan trọng."
        elif age_update.get("age_unavailable") == "unsure" and not continuing and not inference.get("priority"):
            reply = ("Mình chưa đủ thông tin xác định nhóm tuổi nên chỉ có thể trao đổi thông tin chung. "
                     "Bạn vẫn có thể kể thêm triệu chứng hoặc cho biết tuổi khi chắc chắn.")
        elif conversational_intent == "age_preference" and not inference.get("priority"):
            reply = "Được, bạn có thể bỏ qua phần tuổi. Mình vẫn có thể ghi nhận dấu hiệu và trao đổi thông tin sức khỏe chung."
        elif conversational_intent == "shared_onset" and not inference.get("priority"):
            targets, stamp = group_time
            if targets:
                signs = " và ".join(symptoms_to_vietnamese(targets)).lower()
                reply = f"Mình ghi nhận {signs} bắt đầu {stamp}."
            else:
                reply = "Bạn đang nói tới hai dấu hiệu nào? Mình chưa gắn thời điểm này cho triệu chứng nào."
                if conv.get("pending_question"):
                    conv["pending_paused"] = "slot_reference"
        elif conversational_intent == "intermittent" and not inference.get("priority"):
            reply = "Mình ghi nhận triệu chứng xuất hiện từng lúc. Bạn nhớ lần đầu gặp tình trạng này là khi nào?"
        elif conversational_intent == "onset_context":
            reply = prior_question["text"]
            if inference.get("priority"):
                reply = compose_reply(conv, inference, "care", message)
        elif conversational_intent == "onset_unknown" and not inference.get("priority"):
            conv["pending_question"] = None
            reply = "Không sao, mình để trống thời điểm bắt đầu. Nếu nhớ ra, bạn có thể bổ sung sau."
        elif conversational_intent == "onset_correction" and not inference.get("priority"):
            code, (when, _) = understood["onset_correction"]
            sign = symptoms_to_vietnamese([code])[0].lower()
            reply = f"Mình đã sửa mốc bắt đầu {sign} thành “{when}”."
        elif conversational_intent == "temperature_unavailable" and not inference.get("priority"):
            conv["pending_question"] = None
            reply = "Mình ghi nhận bạn chưa có số đo. Bạn có thể bổ sung nếu đo được hoặc báo số đo khi đi khám."
        elif bound and not joint and not continuing and g.question_answered and not inference.get("priority"):
            reply = question_answer_reply(bound)
            followup = next_question(conv, inference) if not g.information_query else None
            if followup:
                activate_question(conv)
                reply += "\n\n" + followup["text"]
        elif episode and not inference.get("priority"):
            sign = symptoms_to_vietnamese([symptom])[0].lower()
            if "recurrence" in episode:
                reply = f"Mình ghi nhận bạn có {sign} vào {episode['prior_episode']} và thấy lại vào {episode['recurrence']}."
            elif "prior_episode" in episode:
                reply = f"Mình ghi nhận bạn cũng có {sign} vào {episode['prior_episode']}."
            else:
                reply = f"Mình ghi nhận bạn thấy {sign} {episode['circumstance']}."
        elif (age_update and not (present or codes or changes or inference.get("priority"))
              and set(conv["profile_updates"]) <= set(age_update)):
            reply = "Mình đã ghi nhận thông tin về tuổi. Bạn có thể kể điều muốn hỏi về sức khỏe."
            if guided() and conv.get("complaints") and conv["profile"].get("age"):
                reply = (f"Mình đã ghi: bạn {conv['profile']['age']} tuổi. Mình vẫn đang ghi: " + "; ".join(intake.complaint_lines(conv))
                         + ". Bạn muốn kể thêm hay hỏi gì về chuyện này?")
        elif bowel and not inference.get("priority") and codes <= {"diarrhea"}:
            conversational_intent = "clarification"
            reply = dialogue_reply(conv, inference, "bowel", message, understood)
        elif conversational_intent == "hypothetical_measurement":
            reply = focus_reply(conv, inference, "clarification", message)
        elif move:
            reply = dialogue_reply(conv, inference, move, message, understood)
        elif (not continuing and primary == "clarification" and age_scope(profile) == "unknown" and not inference.get("priority")
              and prior_question.get("symptom") in codes and codes == {prior_question["symptom"]}):
            symptom = prior_question["symptom"]
            label = symptoms_to_vietnamese([symptom])[0].lower()
            status = FACT_STATE_LABELS[conv["facts"][symptom]["state"]].lower()
            reply = f"Mình ghi nhận câu trả lời của bạn: {status} {label}."
        elif clarify:
            conversational_intent = "clarification"
            reply = focus_reply(conv, inference, conversational_intent, message)
        else:
            mentions = understood.get("mentions", ())
            repeated = (conversational_intent == "symptoms" and mentions and codes and not conv["profile_updates"]
                        and not changes and all(previous_facts.get(code, {}).get("state") == "present"
                            and {k: v for k, v in previous_facts[code].items() if k not in {"turn", "slot_evidence"}}
                            == {k: v for k, v in conv["facts"][code].items() if k not in {"turn", "slot_evidence"}}
                            for code in codes))
            repeated_onset = repeated and any(m.get("duration") for m in mentions)
            if not g.information_query and ((conversational_intent == "symptoms" and (present or suggestions or changes) and not repeated_onset)
                or (conversational_intent == "assessment" and (changes or not inference["results"] and temperature_needed(conv)))
                or (inference.get("needs_age") and conversational_intent in {"assessment", "care"})):
                followup = next_question(conv, inference, suggestions,
                                         requested_assessment=conversational_intent in {"assessment", "care"})
                if (conversational_intent == "assessment" and inference.get("needs_age")
                        and (conv.get("pending_question") or {}).get("field") == "age"
                        and not (safety_pending or other_reports or profile.get("age_unavailable"))):
                    activate_question(conv)
            added_signs = [code for code in present if previous_facts.get(code, {}).get("state") != "present"]
            followup_core.harvest(original_message, conv)
            if conversational_intent == "interview_help" and conv.get("pending_question") and not inference.get("priority"):
                activate_question(conv)
            reply = compose_reply(conv, inference, conversational_intent, message, added_signs=added_signs)
            if repeated_onset and not inference.get("priority"):
                reply = "Mình đã ghi thời gian bạn vừa nhắc. Bạn có thể kể thêm điều mới thấy khó chịu."
            elif repeated and not inference.get("priority") and not inference["results"]:
                if codes == {"sore_throat"} and SWALLOWING_PAIN.search(fold_text(message)):
                    reply = swallowing_pain_reply(conv)
                else:
                    labels = ", ".join(symptoms_to_vietnamese([code for code in present if code in codes]))
                    reply = f"Mình vẫn ghi nhận {labels.lower()}. Bạn có thể kể thêm nếu có thay đổi."
            elif not continuing and understood.get("onset_answer") and not inference.get("priority") and not inference["results"]:
                reply = f"Mình ghi nhận mốc thời gian bạn kể là “{understood['onset_answer'][0]}”."
            head_slot = understood.get("fact_slot_values", {}).get("headache", {})
            if (conversational_intent == "symptoms" and head_slot.keys() & {"location", "episode_duration", "frequency"}
                    and not repeated
                    and not inference.get("priority") and not inference["results"]):
                head_note = []
                if location := head_slot.get("location"):
                    head_note.append(f"vị trí đau đầu ở {location[0]}")
                if length := head_slot.get("episode_duration"):
                    head_note.append(f"mỗi cơn kéo dài {length[0]}")
                if frequency := head_slot.get("frequency"):
                    head_note.append(f"tần suất {frequency[0]}")
                if added_signs:
                    reply += "\n\nMình ghi nhận " + " và ".join(head_note) + "."
                else:
                    reply = "Mình ghi nhận " + " và ".join(head_note) + "."
            if (conversational_intent in {"assessment", "care"} and not followup and not inference.get("priority")
                    and (waiting := conv.get("pending_question")) and not conv.get("pending_paused")
                    and (waiting.get("field") == "age" or inference.get("interview_question"))):
                reply += "\n\n" + waiting["text"]
            if continuing and age_update.get("age_unavailable") == "unsure":
                reply = "Mình chưa xác định được nhóm tuổi của bạn. " + reply
            elif continuing and age_update.get("age_unavailable"):
                reply = "Mình bỏ qua phần tuổi nhé. " + reply
            elif unavailable == "temperature_unavailable":
                reply = "Mình ghi nhận bạn chưa có số đo. " + reply
            elif unavailable == "onset_unknown":
                reply = "Mình để trống thời điểm bắt đầu nhé. " + reply
            if joint and g.get("context_answer"):
                reply = question_answer_reply(bound) + "\n\n" + reply
            if followup:
                activate_question(conv)
                reply += "\n\n" + ("Để phân biệt rõ hơn: " if followup["kind"] == "differential" else "") + followup["text"]
        if not move and (has_update and clinical or conversational_intent == "assessment" and present):
            conv["focus"] = "symptoms"
        elif clarify:
            conv.pop("focus", None)
    if {"chest_pain", "shortness_of_breath"} <= resolved_now and not (guard["urgent"] or other_flags):
        reply += ("\n\nBạn nên trao đổi với nhân viên y tế về đợt đau ngực kèm khó thở vừa kể. "
                  f"Nếu đau ngực kèm khó thở trở lại, hãy gọi cấp cứu ngay. [Nguồn NHS]({CHEST_SOURCE})")
    if newly_resolved and present and not (guard["urgent"] or other_flags):
        note = "Đã ghi nhận triệu chứng đã hết: " + ", ".join(newly_resolved) + "."
        fallback = "Thông tin bạn đã cung cấp vẫn được giữ nguyên."
        reply = (note + reply[len(fallback):]) if reply.startswith(fallback) else (reply + "\n\n" + note)
    swallowing = swallowing_difficulty_state(message) if clinical else None
    if (swallowing and swallowing["state"] == "present" and conversational_intent != "swallowing_question"
            and not (guard["urgent"] or other_flags)):
        swallowing_note = (
            "Về cảm giác khó nuốt hoặc vướng khi nuốt bạn vừa nhắc: bạn thấy đau khi nuốt, "
            "hay thức ăn hoặc nước bị vướng và khó trôi? Nếu thực sự khó nuốt, bạn nên liên hệ "
            "cơ sở y tế sớm để được đánh giá. Nếu không nuốt được hoặc khó thở, hãy tìm trợ giúp khẩn cấp."
        )
        if "https://www.nhs.uk/symptoms/swallowing-problems-dysphagia/" not in reply:
            swallowing_note += "\n\n[Nguồn NHS](https://www.nhs.uk/symptoms/swallowing-problems-dysphagia/)"
        reply += "\n\n" + swallowing_note
    if onset_context and not (guard["urgent"] or other_flags):
        reply += f"\n\nMình cũng ghi nhận bối cảnh bạn kể: “{onset_context}”."
    temperature = conv["profile_updates"].get("temperature_c")
    if (temperature is not None and not (guard["urgent"] or other_flags)
            and diagnosis.get("pattern") != "high_measured_temperature"):
        reply = f"Mình ghi nhận nhiệt độ bạn báo là {format_temperature(temperature)}.\n\n" + reply
    style_used = False
    acknowledgement = ""
    if not (guard["urgent"] or other_flags or review or other_review or inference.get("priority")):
        if g.information_query:
            reply += "\n\n" + information_reply(g.information_query, conv)
        affect = [item for item in g.turn_affect if item["state"] == "present" and item["temporal"] == "current"]
        if clinical and conversational_intent != "swallowing_question" and affect:
            style = (proposal or {}).get("style")
            physical = bool(codes & set(present))
            acknowledgement, style_used = acknowledge_affect(conv, affect, physical, style=style)
            reply, _ = render_response(plan_response(reply, acknowledgement, [item["kind"] for item in affect], physical=physical))
    if other_flags:
        diagnosis = {"provider": "safety_rules"}
    wording={"status":"not_used","provider":"safety_rules" if guard["urgent"] or other_flags
             or diagnosis["provider"] == "safety_rules" else "knowledge_base"}
    if conversational_intent in {"symptoms", "assessment", "care"} and diagnosis.get("status") == "shown" and diagnosis["provider"] == "local_diagnosis_model":
        wording = {"reply": reply, "status": "ready", "provider": "local_diagnosis_model"}
    if not (guard["urgent"] or other_flags or review or other_review):
        turn_reading = reading(message) or intake.EMPTY
        asked_again = (conversational_intent == "assessment" or turn_reading["act"] == "ask_result")
        shown = any("Khả năng cần xem xét" in row["content"] for row in conv.get("messages", ()) if row["role"] == "bot")
        first_report = complaint["changed"] and not any(row["role"] == "bot" for row in conv.get("messages", ()))
        if guided() and asked_again and not first_report and (conv.get("complaints") or shown and "Khả năng cần xem xét" in reply):
            labels = [SYMPTOM_DISPLAY[code] for code in visible_symptom_codes(conv["confirmed_symptoms"])]
            reply = intake.recap(conv, labels, inference["results"])
        elif complaint["changed"]:
            coded_now = bool(codes & set(conv["confirmed_symptoms"]))
            reply = intake.complaint_reply(conv, intake.tidy(conv, reply) if coded_now and guided() else reply, complaint, coded=coded_now)
        elif not codes and guided() and (clinical and g.get("intake") is not None or reply.startswith(intake.UNHEARD)) and (
                note := intake_detail(message, conv) or intake.fallback(message, turn_reading, conv)):
            reply = note
        elif guided():
            reply = intake.tidy(conv, reply)
        if not (pharmacy.answering(message, conv) or pharmacy.only_about_buying(message, turn_reading)):
            reply = intake.notes(message, conv, reply, bool(present), turn_reading)
        if guided():
            reply = intake.fever_with(conv, reply, message)
        reply = intake.confirm_age(conv, reply, g.get("age_before"))
        if conversational_intent == "summary":
            reply = intake.summary_extra(conv, reply)
    elif guided() and not (guard["urgent"] or other_flags) and (reading(message) or {}).get("act") == "ask_advice":
        # A same-day warning alone does not say where to go.
        reply += "\n\n" + intake.next_step(conv, reading(message))
    reply, voice = companion.apply(original_message, conv, reply, intent=conversational_intent,
                                   urgent=bool(guard["urgent"]), self_harm="self_harm_risk" in guard.get("flags", ()),
                                   skip=bool(other_flags or other_codes or pharmacy.wants(original_message)
                                             or pharmacy.answering(message, conv)),
                                   fresh=heard_this_turn(conv), reading=reading(message),
                                   allow_model=companion_model_allowed(), deadline=g.get("model_deadline"))
    reply = pharmacy.apply(original_message, conv, reply, urgent=bool(guard["urgent"] or other_flags),
                           self_harm="self_harm_risk" in guard.get("flags", ()), same_day=bool(review),
                           reports=reported_condition_views(conv, definitions))
    if not (guard["urgent"] or other_flags):
        reply = intake.direct_answer(original_message, conv) or intake.compare_condition(original_message, conv, reply) or reply
        if pressure := intake.blood_pressure(original_message):
            reply = pressure if reply.startswith("Đã ghi: “") else pressure + "\n\n" + reply
    # A question asked along with a report is answered too; the report itself is recorded as usual.
    if ((conversational_intent in LOOKUP_INTENTS or answers.kind_of(original_message) == "cause")
            and not (guard["urgent"] or other_flags or answers.pure(original_message))):
        if (answer := answers.reply(original_message, conv)) and answer not in reply:
            # "Là thiếu gì" is the question itself, so its answer leads.
            reply = answer + "\n\n" + reply if answers.kind_of(original_message) == "cause" else reply + "\n\n" + answer
    reply = companion.abortion_note(original_message, reply)
    if not (guard["urgent"] or other_flags or review):
        reply = rescued(conv, original_message, reply)
        reply = followup_core.carry_on(conv, reply, original_message)
    suspicion = None
    if not (companion.risk_in(original_message) or "self_harm_risk" in guard.get("flags", ())):
        silent = not (guard["urgent"] or other_flags or review or answers.pure(original_message))
        reply, suspicion = danger_model.note(conv, original_message, reply, silent=silent)
    conv["wording_status"] = wording["status"]
    processing={"understanding":understood.get("analysis",{"provider":"dictionary"}), "diagnosis": diagnosis,
                "response_provider":wording["provider"],"response_status":wording["status"],
                "fallback_reason":wording.get("reason"),"attempts":wording.get("attempts",[]),"knowledge_grounded":True,
                **semantic_meta}
    if voice:
        processing["companion"] = voice
    if suspicion:
        processing["danger_model"] = suspicion
    if style_used:
        processing["wording_plan"] = {"provider": "groq", "status": "validated_style", "style": (proposal or {})["style"],
                                      "opening": acknowledgement}
    summaries = [{k: r.get(k) for k in ["disease", "family", "name_vi", "confidence", "score_type", "review_status", "severity", "see_doctor", "supporting", "missing_all", "sources"]} for r in inference["results"]]
    for result in summaries:
        result["supporting_names"] = symptoms_to_vietnamese(result.get("supporting") or [])
        result["missing_names"] = symptoms_to_vietnamese(result.get("missing_all") or [])
    conv["urgent"] = guard["urgent"]
    conv["safety_flags"] = guard["flags"]
    conv["last_results"] = summaries
    conv["last_dialogue_move"] = move
    dialogue = dialogue_outcome(conv, executed_action or conversational_intent)
    processing = finish_processing(conv, processing, dialogue["action"], primary)
    conv["processing"] = processing
    if guided() and not (guard["urgent"] or guard.get("review") or other_flags or other_codes):
        reply = intake.relative_care(original_message, conv, reply)
    reply = remember(conv, original_message, reply)
    save_session(conv)
    def event(item):
        return "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"
    literal_entities = sorted(other_entities + report_entities(self_view, original_message, understood),
                              key=lambda item: item["span"])
    delivered_guard = safety_view(conv)
    events = [event(dict(type="meta", symptoms=display, denied=denied, resolved=resolved,
                         urgent=delivered_guard["urgent"], safety=delivered_guard, uncertain=inference["uncertain"],
                         unknown=symptoms_to_vietnamese(conv.get("unknown_symptoms",[])),
                         turn=conv["turn_count"], intent="symptom", primary_intent=primary, conversation_intent=conversational_intent,
                         llm_fallback=wording["status"]=="fallback",processing=processing,
                         followup=followup, pending_question=conv.get("pending_question"), facts=conv["facts"],
                         symptom_details=symptom_details(conv), dialogue=dialogue,
                         language_entities=literal_entities,
                         language_candidates=original_annotations(
                             self_view, original_message, understood.get("language_candidates", ())),
                         reported_conditions=reported_condition_views(conv, definitions),
                         complaints=intake.complaint_lines(conv), complaint_cards=intake.complaint_cards(conv))),
              event(dict(type="text",content=reply)), event(dict(type="done",results=summaries))]
    return Response(iter(events), content_type="text/event-stream; charset=utf-8", headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})


@app.post("/api/reset")
def reset():
    clear_session()
    return jsonify(status="ok")


@app.get("/api/status")
def status():
    model, model_state = model_availability()
    return jsonify(status="running", version="7.0-simple", nlp_version="3.0.3", intent_router_version="phase1.4",
                   diagnostic_reasoning_version="phase2", hardening_version="2.1.2", session_type="server-side-sqlite",
                   backend="Sourced assessment + DDXPlus cross-check" if model_state == "ready" else "Sourced assessment",
                   clinical_validation="not_established",
                   disease_scope=sorted({code for topic in guidance() for code in topic["diseases"]}),
                   disease_model_status=model_state,
                   disease_model={"dataset": model["dataset"], "model": model["model"],
                                  "checkpoint_sha256": model["checkpoint_sha256"], "runtime": model_state,
                                  "disease_scope": sorted(DEMO_LABELS[label][0] for label in model["policy"])} if model else None,
                   reported_condition_scope=sorted(reported_definitions()),
                   knowledge_base=get_knowledge_status(), time=datetime.now(timezone.utc).isoformat())


@app.get("/api/case")
def case_summary():
    conv = get_session_data()
    from nlp import SYMPTOM_DISPLAY
    lines = ["Y-AI — TÓM TẮT THÔNG TIN TRƯỚC KHI KHÁM", "Số lượt: " + str(conv["turn_count"])]
    lines.extend(symptom_times(conv))
    if (temperature := conv["profile"].get("temperature_c")) is not None:
        lines.append("Nhiệt độ đã báo — " + format_temperature(temperature))
    for key,label in [("impact","Mức ảnh hưởng sinh hoạt"),("headache_quality","Tính chất đau đầu"),
                      ("bowel_form","Tính chất phân"),("bowel_frequency","Tần suất đi ngoài")]:
        if conv.get("profile",{}).get(key):
            lines.append(label+": "+str(conv["profile"][key]))
    lines += ["", "Dữ kiện hiện tại:"]
    if conv["profile"].get("throat_itch"):
        lines.append("Bạn mô tả ngứa trong họng.")
    lines += [SYMPTOM_DISPLAY.get(code,code) + ": " + FACT_STATE_LABELS[fact["state"]] for code,fact in visible_fact_items(conv)]
    if conv.get("background"):
        lines += ["", "Bệnh nền bạn cho biết: " + "; ".join(conv["background"])]
    if conv.get("complaints"):
        lines += ["", "Khó chịu khác bạn kể:", *intake.complaint_lines(conv)]
    if conv.get("notes"):
        lines += ["", "Lời bạn kể thêm:", *conv["notes"]]
    reports = reported_condition_views(conv, reported_definitions())
    if reports:
        lines += ["", "Thông tin bệnh do bạn cung cấp"]
        lines += [report["name"] + " · " + report["label"] for report in reports]
    if candidate := conv.get("unmapped_candidate"):
        lines += ["", "Mô tả cần làm rõ", *(item["evidence"] for item in candidate.get("items", [candidate]))]
    if conv.get("last_results"):
        provider = conv.get("processing", {}).get("diagnosis", {}).get("provider")
        title = "Nhận định từ mô hình DDXPlus" if provider == "local_diagnosis_model" else "Kết quả đối chiếu theo luật"
        lines += ["", title]
        lines += [r["name_vi"] for r in conv["last_results"]]
    if conv.get("urgent"):
        lines += ["", "Phiên có cảnh báo cần ưu tiên đánh giá y tế. Không chờ kết quả đối chiếu của ứng dụng."]
    elif review := medical_review(conv):
        lines += ["", medical_review_reply(review)]
    lines += ["", "Tóm tắt phục vụ trao đổi thông tin trước khi khám."]
    last_action = (conv.get("last_dialogue_outcome") or {}).get("action")
    paused = bool(conv.get("pending_question") and conv.get("pending_paused"))
    dialogue = {"action": last_action, "pending_paused": paused} if last_action or paused else None
    return jsonify(complaints=intake.complaint_lines(conv), complaint_cards=intake.complaint_cards(conv), summary_text="\n".join(lines), urgent=bool(conv.get("urgent")), safety=safety_view(conv),
                   facts=conv["facts"], symptom_details=symptom_details(conv),
                   symptoms=symptoms_to_vietnamese(conv["confirmed_symptoms"]),
                   denied=symptoms_to_vietnamese(conv["denied_symptoms"]),
                   resolved=symptoms_to_vietnamese(conv["resolved_symptoms"]),
                   unknown=symptoms_to_vietnamese(conv.get("unknown_symptoms", [])),
                   method=conv.get("method", "dictionary"), turn=conv["turn_count"],
                   results=conv.get("last_results", []), followup=conv.get("pending_question"), reported_conditions=reports,
                   messages=conv.get("messages", []), profile=conv.get("profile", {}),
                   processing=conv.get("last_side_processing", conv.get("processing", {})),
                   fact_transitions=conv.get("fact_transitions", []), affect_context=conv.get("affect_context", []),
                   affect_events=conv.get("affect_events", []),
                   historical_mentions=conv.get("historical_mentions", []),
                   dialogue=dialogue,
                   notice="Tóm tắt dữ kiện của phiên, không phải bệnh án hoặc kết luận chẩn đoán.")


@app.get("/api/pharmacy")
def pharmacy_note():
    conv = get_session_data()
    text = pharmacy.script(conv, reported_condition_views(conv, reported_definitions()))
    urgent = bool(conv.get("urgent"))
    return jsonify(text=text, urgent=urgent, missing=pharmacy.missing(conv) if text else [],
                   same_day=bool(text and not urgent and medical_review(conv)),
                   advice=pharmacy.doctor_first(conv) if text else "")


@app.get("/api/providers/status")
def provider_status():
    from providers import chat_configuration
    return jsonify(chat=chat_configuration())


def open_in_browser(host, port):
    """Open the page once the server answers, only for a person who started the app by hand on this machine."""
    if os.environ.get("YAI_OPEN_BROWSER", "true").lower() == "false" or host not in {"127.0.0.1", "localhost"} \
            or not (sys.stdin and sys.stdin.isatty() and sys.stdout.isatty()):
        return None
    opener = threading.Timer(1.5, webbrowser.open, [f"http://{host}:{port}/"])
    opener.daemon = True
    opener.start()
    return opener


if __name__ == "__main__":
    local_model()
    extract_symptoms_with_context("tôi bị đau đầu")  # loads the local NLP models
    analyse("tôi bị đau đầu", "ml")  # the assertion model alone costs the first patient 3–4 seconds
    local_nlu.read("tôi bị đau đầu")
    danger_model.suspect("tôi bị đau đầu")
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "10000"))
    open_in_browser(host, port)
    app.run(host=host,port=port,debug=False,threaded=True)
