from app.providers.router_model import ClassifierRouteDecision
from app.services.router_service import RouteDecision, RouterService


class StubRouterModel:
    def __init__(self, decision: ClassifierRouteDecision) -> None:
        self._decision = decision

    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> ClassifierRouteDecision:
        return self._decision


class RecordingStubRouterModel:
    def __init__(self, decision: ClassifierRouteDecision) -> None:
        self._decision = decision
        self.calls = 0

    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> ClassifierRouteDecision:
        self.calls += 1
        return self._decision


def test_router_flags_ambiguous_short_message_for_clarification() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Why?",
        history=[("user", "Tell me about PDA bump derivation.")],
    )

    assert isinstance(decision, RouteDecision)
    assert decision.route == "clarify_user"
    assert decision.needs_clarification is True
    assert decision.clarifying_question is not None


def test_router_flags_ambiguous_follow_up_for_clarification() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="How does that work?",
        history=[("user", "Tell me about PDA bump derivation.")],
    )

    assert decision.route == "clarify_user"
    assert decision.needs_clarification is True
    assert decision.clarifying_question is not None


def test_router_flags_doc_question_for_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What account constraints does Anchor support?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_flags_follow_up_for_direct_answer() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Show the Anchor version.",
        history=[
            ("user", "Tell me about Anchor version compatibility."),
            ("assistant", "Sure."),
        ],
    )

    assert decision.route == "direct_answer"
    assert decision.needs_retrieval is False


def test_router_does_not_direct_answer_anchor_version_with_irrelevant_history() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Show the Anchor version.",
        history=[("user", "Explain Solana rent."), ("assistant", "Sure.")],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_does_not_direct_answer_anchor_version_after_rent_example() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Show the Anchor version.",
        history=[
            ("user", "Can you give another example of rent?"),
            ("assistant", "Sure."),
        ],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_anchor_version_doc_question_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What Anchor version introduced init_if_needed?",
        history=[("user", "Write a web3.js PDA example."), ("assistant", "Sure.")],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_flags_live_state_requests_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Check the latest Solana devnet status.",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_current_status_query_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is Solana's current status?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_latest_epoch_query_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the latest epoch on Solana?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_current_tps_query_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the current TPS on Solana?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_current_tps_query_without_runtime_subject_for_tool_reserved(
) -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the current TPS?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_current_tps_query_without_question_mark_for_tool_reserved() -> (
    None
):
    service = RouterService()

    decision = service.decide_route(
        message="What is the current TPS",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_latest_epoch_shorthand_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="latest epoch?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_latest_epoch_shorthand_without_question_mark_for_tool_reserved(
) -> None:
    service = RouterService()

    decision = service.decide_route(
        message="latest epoch",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_latest_epoch_query_without_runtime_subject_for_tool_reserved(
) -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the latest epoch?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_latest_epoch_query_without_question_mark_for_tool_reserved(
) -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the latest epoch",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_current_tps_shorthand_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="current TPS?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_flags_solana_tps_right_now_query_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is Solana TPS right now?",
        history=[],
    )

    assert decision.route == "tool_reserved"


def test_router_does_not_treat_static_status_doc_question_as_tool_request() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What does account status mean in SPL Token?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_does_not_treat_current_status_field_question_as_tool_request() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the current status field in SPL Token?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_rpc_commitment_status_question_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the current commitment status in RPC responses?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_imperative_rpc_docs_request_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Read the Solana RPC docs for commitment status.",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_imperative_validator_docs_request_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Fetch docs for validator accounts.",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_static_solana_status_reference_question_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the Solana current status field used for in docs?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_routes_current_network_architecture_question_to_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What is the current network architecture of Solana?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_does_not_treat_doc_follow_up_as_direct_answer() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Show the account constraints for init_if_needed.",
        history=[("user", "Write a PDA example."), ("assistant", "Sure.")],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_uses_classifier_for_gray_area_messages() -> None:
    service = RouterService(
        classifier=StubRouterModel(
            ClassifierRouteDecision(
                route="direct_answer",
                reason="classifier selected direct route",
                confidence=0.82,
            )
        )
    )

    decision = service.decide_route(
        message="Can you make it shorter?",
        history=[
            ("user", "Explain rent exemption on Solana."),
            ("assistant", "Answer."),
        ],
    )

    assert decision.route == "direct_answer"
    assert decision.reason == "classifier selected direct route"


def test_router_degrades_low_confidence_classifier_results_to_retrieval() -> None:
    service = RouterService(
        classifier=StubRouterModel(
            ClassifierRouteDecision(
                route="direct_answer",
                reason="classifier is unsure",
                confidence=0.41,
            )
        )
    )

    decision = service.decide_route(
        message="Compare these two approaches.",
        history=[("user", "I asked about PDA seeds."), ("assistant", "Answer.")],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True
    assert "low-confidence" in decision.reason


def test_high_confidence_rule_result_does_not_call_classifier() -> None:
    classifier = RecordingStubRouterModel(
        ClassifierRouteDecision(
            route="direct_answer",
            reason="classifier should not run",
            confidence=0.99,
        )
    )
    service = RouterService(classifier=classifier)

    decision = service.decide_route(
        message="What account constraints does Anchor support?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert classifier.calls == 0


def test_low_confidence_rule_result_calls_classifier_when_available() -> None:
    classifier = RecordingStubRouterModel(
        ClassifierRouteDecision(
            route="direct_answer",
            reason="classifier selected direct route",
            confidence=0.82,
        )
    )
    service = RouterService(classifier=classifier)

    decision = service.decide_route(
        message="Can you make it shorter?",
        history=[
            ("user", "Explain rent exemption on Solana."),
            ("assistant", "Answer."),
        ],
    )

    assert decision.route == "direct_answer"
    assert classifier.calls == 1


def test_rule_threshold_boundary_at_point_eight_skips_classifier() -> None:
    classifier = RecordingStubRouterModel(
        ClassifierRouteDecision(
            route="direct_answer",
            reason="classifier should not run",
            confidence=0.95,
        )
    )
    service = RouterService(classifier=classifier)

    decision = service.decide_route(
        message="another example",
        history=[("user", "Explain Solana rent."), ("assistant", "Sure.")],
    )

    assert decision.route == "direct_answer"
    assert decision.confidence == 0.85
    assert classifier.calls == 0


def test_classifier_threshold_boundary_at_point_seven_keeps_classifier_route() -> None:
    service = RouterService(
        classifier=StubRouterModel(
            ClassifierRouteDecision(
                route="direct_answer",
                reason="classifier met threshold",
                confidence=0.7,
            )
        )
    )

    decision = service.decide_route(
        message="Can you make it shorter?",
        history=[
            ("user", "Explain rent exemption on Solana."),
            ("assistant", "Answer."),
        ],
    )

    assert decision.route == "direct_answer"
    assert decision.reason == "classifier met threshold"
    assert decision.needs_retrieval is False
