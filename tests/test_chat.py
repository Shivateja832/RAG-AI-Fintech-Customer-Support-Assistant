from types import SimpleNamespace

from backend.app.llm.answer_generator import AnswerGenerator
from backend.app.retrieval.query_rewriter import rewrite_query


def test_answer_generator_forwards_model_stream_tokens():
    observed = []

    class Completions:
        def create(self, **kwargs):
            assert kwargs["stream"] is True
            return iter(
                [
                    SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Grounded "))]),
                    SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="answer."))]),
                ]
            )

    client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    answer, model = AnswerGenerator(client).generate(
        "Question",
        [{"citation": "Policy, page 1", "text": "Grounded context."}],
        on_token=observed.append,
    )

    assert observed == ["Grounded ", "answer."]
    assert answer == "Grounded answer."
    assert model


def test_short_follow_up_is_rewritten_with_previous_question():
    query = rewrite_query(
        "What about the fee?",
        [{"role": "user", "content": "What is the FinBase Neo annual fee?"}],
    )

    assert query == "What is the FinBase Neo annual fee? What about the fee?"


def test_chat_answers_with_sources_and_abstains_outside_the_corpus(rag_service):
    answer = rag_service.answer("How long is the UPI cooling period after a PIN reset?")
    out_of_scope = rag_service.answer("What is the weather forecast for Mars?")

    assert "24" in answer["answer"]
    assert "PIN reset" in answer["answer"]
    assert answer["answer"].count("security cooling period") == 1
    assert "■" not in answer["answer"]
    assert answer["sources"][0]["source"] == "sample_2.pdf"
    assert out_of_scope["answer"] == "I couldn't find this information in the provided knowledge base."
    assert out_of_scope["sources"] == []


def test_chat_abstains_for_personal_account_data_and_missing_live_prices(rag_service):
    account_balance = rag_service.answer("Can you tell me my current account balance?")
    live_price = rag_service.answer("What is today's Bitcoin price?")

    assert account_balance["answer"] == "I couldn't find this information in the provided knowledge base."
    assert account_balance["sources"] == []
    assert live_price["answer"] == "I couldn't find this information in the provided knowledge base."
    assert live_price["sources"] == []


def test_chat_lists_all_source_documents_for_kyc(rag_service):
    answer = rag_service.answer("Which official identity documents does FinBase accept for KYC?")

    for document in ("Aadhaar Card", "PAN Card", "Indian Passport", "Driving License", "Voter ID Card"):
        assert document in answer["answer"]
    assert answer["sources"][0]["source"] == "sample_6.pdf"


def test_chat_answers_personal_loan_age_and_foreclosure_terms(rag_service):
    age_answer = rag_service.answer(
        "What minimum age is required for borrowers to apply for a personal loan?"
    )
    foreclosure_answer = rag_service.answer(
        "Can a personal loan be foreclosed within the first six months?"
    )
    fee_answer = rag_service.answer(
        "What is the FinBase Neo late payment fee for a balance between 501 and 5,000?"
    )

    assert "21 years" in age_answer["answer"]
    assert "not permitted" in foreclosure_answer["answer"]
    assert "6 months" in foreclosure_answer["answer"]
    assert "400 + GST" in fee_answer["answer"]
