from app.services.chatbot_service import chatbot_service


def test_chatbot_kb_match_hours():
    res = chatbot_service.generate_response(
        "What are your store hours?",
    )
    assert res["intent"] == "store_hours"
    assert res["abstained"] is False
    assert res["citations"] and res["citations"][0]["kb_id"] == "KB-V1-HOURS"
    assert len(res["bot_response"]) > 10


def test_chatbot_kb_match_returns():
    res = chatbot_service.generate_response(
        "How do I return a product?",
    )
    assert res["intent"] == "returns"
    assert res["abstained"] is False
    assert res["citations"] and res["citations"][0]["kb_id"] == "KB-V1-RETURNS"


def test_chatbot_abstains_on_out_of_domain():
    res = chatbot_service.generate_response(
        "zzqx random unformatted gibberish tokens 999",
    )
    assert res["abstained"] is True
    assert res["citations"] == []
    assert res["intent"] == "unknown_query"
    assert len(res["bot_response"]) > 0


def test_chatbot_abstains_on_generic_stopword_query():
    res = chatbot_service.generate_response("What to do here?")
    assert res["abstained"] is True
    assert res["citations"] == []
    assert res["intent"] == "unknown_query"
