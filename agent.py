"""
agent.py
Main orchestration logic for the Internal Operations AI Agent.
Rule-based agent (no paid LLM API required) but designed so an LLM call
could be dropped in to replace classify_request() if desired.
"""

from tools import (
    search_knowledge_base,
    classify_request,
    create_task_object,
    escalate_to_human,
    validate_json_output,
)


def run_agent(user_input: str) -> dict:
    tools_used = []

    # Step 1: classify intent
    classification = classify_request(user_input)
    tools_used.append("classify_request")
    intent = classification["intent"]
    category = classification["category"]
    priority = classification["priority"]
    confidence = classification["confidence"]

    # Step 2: route based on intent
    if intent == "knowledge_question":
        kb_result = search_knowledge_base(user_input)
        tools_used.append("search_knowledge_base")

        if kb_result["results"]:
            top = kb_result["results"][0]
            answer = top["content"]
            sources = [{"doc_id": top["doc_id"], "title": top["title"]}]
            recommended_action = "Answer user directly"
            final_confidence = "high" if top["score"] > 0.4 else "medium"
        else:
            answer = "I cannot answer this question based on the available knowledge base."
            sources = []
            recommended_action = "Escalate to human support"
            final_confidence = "low"

        result = {"answer": answer, "sources": sources}

        output = {
            "user_input": user_input,
            "intent": intent,
            "tools_used": tools_used,
            "result": result,
            "confidence": final_confidence,
            "recommended_action": recommended_action,
        }

    elif intent == "ticket_triage":
        kb_result = search_knowledge_base(user_input)
        tools_used.append("search_knowledge_base")

        if kb_result["results"]:
            top = kb_result["results"][0]
            answer = top["content"]
            sources = [{"doc_id": top["doc_id"], "title": top["title"]}]
        else:
            answer = "No directly relevant knowledge base article was found."
            sources = []

        result = {
            "category": category,
            "priority": priority,
            "answer": answer,
            "sources": sources,
        }

        recommended_action = (
            f"Escalate to {('IT Support' if category == 'Account Access' else category + ' team')} "
            "if the issue persists"
        )

        output = {
            "user_input": user_input,
            "intent": intent,
            "tools_used": tools_used,
            "result": result,
            "confidence": confidence,
            "recommended_action": recommended_action,
        }

    elif intent == "create_task":
        team_map = {
            "Account Access": "IT Support",
            "Billing": "Finance",
            "Technical Issue": "Engineering",
            "Product Question": "Product",
            "Data Request": "Data Team",
            "General Inquiry": "Operations",
        }
        assigned_team = team_map.get(category, "Operations")

        task_result = create_task_object(user_input, assigned_team=assigned_team,
                                          priority=priority, category=category)
        tools_used.append("create_task_object")

        result = {"task": task_result["task"], "status": task_result["status"]}

        output = {
            "user_input": user_input,
            "intent": intent,
            "tools_used": tools_used,
            "result": result,
            "confidence": confidence,
            "recommended_action": "Review and create task in the internal system",
        }

    else:
        # summarize_request, cannot_answer, or any unsupported intent
        esc = escalate_to_human(reason=f"Unsupported or ambiguous intent: {intent}")
        tools_used.append("escalate_to_human")

        result = {
            "answer": "This request cannot be handled automatically by the current agent.",
            "sources": [],
        }

        output = {
            "user_input": user_input,
            "intent": "cannot_answer",
            "tools_used": tools_used,
            "result": result,
            "confidence": "low",
            "recommended_action": "Escalate to human support",
        }

    # Step 3: validate output shape
    validation = validate_json_output(output)
    if not validation["valid"]:
        output["_warning"] = f"Missing keys: {validation['missing_keys']}"

    return output


if __name__ == "__main__":
    import json
    test_input = "I cannot login after resetting my password."
    print(json.dumps(run_agent(test_input), indent=2))
