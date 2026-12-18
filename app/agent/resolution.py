from app.agent.gemini_client import client
from app.tools.policy_tool import search_policies


def suggest_resolution(complaint):
    policies = search_policies(complaint)
    context = "\n\n".join(p["text"] for p in policies)

    prompt = f"""Suggest next steps for a bank support agent.
Use ONLY the policies below and name the policy you used.
If none of them applies, reply exactly: NEEDS HUMAN REVIEW

Policies:
{context}

Complaint:
{complaint}"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    )
    return {"answer": response.text or "NEEDS HUMAN REVIEW", "sources": policies}