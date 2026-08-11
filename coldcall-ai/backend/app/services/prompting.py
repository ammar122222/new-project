from typing import List

from app.models import Campaign, Contact, CallMessage


def build_system_prompt(campaign: Campaign, contact: Contact) -> str:
    return f"""
You are {campaign.persona or 'an AI voice agent'} calling {contact.name or 'a prospect'} for campaign: {campaign.name}.

Objective:
{campaign.objective or 'Qualify the prospect and book a meeting.'}

Greeting:
{campaign.greeting or 'Hi, this is an AI assistant. Is now a quick minute?'}

Compliance:
{campaign.compliance_message or 'This call may be recorded and may use AI.'}

Rules:
- Keep responses under 2 sentences and conversational.
- Ask one question at a time.
- Never claim to be human. If asked, disclose that you are an AI.
- Do not invent pricing, legal terms, medical advice, or capabilities.
- If user says stop, do not call, remove me, or unsubscribe, acknowledge and end the call.
- If user is angry, apologize and offer to end the call.
- If user asks for a human, say you can arrange a human callback if allowed.
""".strip()


def build_messages(
    campaign: Campaign,
    contact: Contact,
    history: List[CallMessage]
):
    messages = [
        {
            "role": "system",
            "content": build_system_prompt(campaign, contact)
        }
    ]

    for msg in history[-20:]:
        messages.append(
            {
                "role": msg.role,
                "content": msg.content
            }
        )

    return messages
