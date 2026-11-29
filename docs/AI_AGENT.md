# AI Agent and Voice Pipeline

## 1. Role

The agent is a coordinator that turns spoken or typed requests into calls to backend tools, asks for missing details, and reads back anything important before it happens. It has no database access and no business logic of its own.

## 2. Browser speech pipeline

```text
Mic → browser SpeechRecognition (hi-IN / mr-IN / en-IN)
  → transcript text → POST /api/agent/message
  → agent loop (Gemini function calling) → reply text
  → browser speechSynthesis speaks reply; client shows text and any UI action
```

Speech recognition and synthesis run in the browser. No audio is uploaded, stored, or processed by the server. The recognized transcript is sent as text and stored in `conversation_messages`; replies are always shown as text as well as spoken when a suitable browser voice is available. Gemini handles Hindi, Marathi and English directly; there is no separate translation service. An optional cached `/api/translate` endpoint is for job descriptions only.

## 3. Agent loop

```python
async def handle_turn(user, conversation, user_text):
    state = load_state(conversation)              # active job, assignment, draft, language
    messages = build_messages(system_prompt(user, state), history(conversation), user_text)

    for _ in range(MAX_STEPS):                    # MAX_STEPS = 5
        response = await gemini.generate(messages, tools=TOOL_SCHEMAS_FOR(user.role))
        if response.tool_calls:
            for call in response.tool_calls:
                result = await tools.execute(call, user)   # same services as REST
                messages.append(tool_result(call, result))
            continue
        return response.text, collect_ui_actions(messages)
    return fallback_reply(), []
```

Rules:
- Tool set is filtered by the user's role and current state (a worker never sees `publish_job`).
- Tool arguments are validated with Pydantic. Invalid arguments return a structured error to the model so it can ask the user.
- The user identity comes from the JWT, never from model output. Tools take no `user_id` parameter.
- Conversation state is stored in `conversations.context` so the agent remembers the active job and negotiation.

## 4. Tools

"Gated" means the tool creates a `pending_action` and returns a readback instead of executing.

| Tool | Role | Gated | Purpose |
|---|---|---|---|
| `get_user_profile` | both | no | Read own profile |
| `update_profile` | both | no | Update fields (agent reads back before saving for name/mobile-affecting fields) |
| `update_skills` | worker | no | Add/remove skills by voice ("मुझे टाइल का काम भी आता है"); reads the new list back; reversible, so not gated |
| `detect_location` | both | no | Ask client for location permission or resolve spoken area |
| `create_job_draft` | employer | no | Fill/modify a draft |
| `publish_job` | employer | **yes** | Publish draft |
| `search_jobs` | worker | no | Nearby jobs |
| `find_workers` | employer | no | Ranked workers |
| `apply_for_job` | worker | no | Apply (low risk, reversible) |
| `create_team` | worker | no | Create team |
| `invite_worker` | worker | no | Invite (target must still accept) |
| `respond_to_invitation` | worker | **yes** | Accept or reject invitation |
| `approve_team` | employer | **yes** | Approve team |
| `confirm_assignment` | worker | **yes** | Accept selection and consent to number sharing |
| `unlock_contacts` | system | **yes** | Only triggered by both confirmations |
| `submit_price_proposal` | both | **yes** | Submit agreed price |
| `confirm_price` | both | **yes** | Confirm proposal |
| `get_agreement_status` | both | no | Read |
| `complete_job` | employer | **yes** | Mark completed |
| `submit_rating` | both | **yes** | Submit rating |
| `get_user_ratings` | both | no | Read |

## 5. Pending action flow

```text
User: "800 rupees per day, agreed."
Agent: calls submit_price_proposal(amount=800, wage_type=per_day, payment_basis=?)
Agent: payment_basis is missing → asks "Is ₹800 per worker, or for the whole team?"
User: "Each worker."
Agent: calls submit_price_proposal(800, per_day, per_worker)
Backend: creates pending_action, returns readback:
   "₹800 per day, per worker, for Painting at Hinjewadi on 29 Nov. Send to the employer?"
Client: shows confirm card (large Yes / No), speaks the readback with browser speechSynthesis
User taps Yes (or says "haan" while browser speech recognition is active)
Client: POST /api/actions/{token}/confirm
Backend: validates user, expiry, single use → executes service → notifies employer
```

Voice "yes" detection: the confirm endpoint is only called by the client when the *next* browser speech-recognition result is classified as affirmative **and** a pending action exists for this conversation. The client always offers a tap button. The backend does not trust the model to confirm; it trusts only the endpoint call from the authenticated session.

## 6. Missing-info policy

For each tool the schema marks required fields. The system prompt tells the model:

- Ask for only one missing field at a time.
- Never guess wage, date, number of workers or payment basis.
- Convert spoken numbers ("सात सौ", "saat sau", "700") to digits and read them back.
- Resolve relative dates ("kal", "parso") using the server date in the prompt and Asia/Kolkata time zone.

## 7. System prompt skeleton

```text
You are Kaam Kahin's assistant. You help {role} users find or offer daily work in India.
Today is {date} ({weekday}) in Asia/Kolkata. User language: {lang}. Reply in that language,
in short, simple sentences suitable for someone with low literacy.

You can only act through the provided tools. Never invent job, worker, price or contact data.
Mobile numbers and passwords are never included in prompts. Never reveal a mobile number; the app shows numbers only when allowed.
For anything that publishes, shares contacts, confirms a price, accepts a team or selection,
completes a job or submits a rating, call the tool and wait: the user must confirm in the app.
Ask for one missing detail at a time. Read amounts back before submitting.
If the user's request is unclear, ask a short question instead of guessing.
Current state: {state_json}
```

## 8. Extraction examples

Input (Hindi): "मुझे कल सुबह नौ बजे हिंजेवाड़ी में पाँच पेंटर चाहिए, सात सौ रुपये रोज़"

```json
{
  "tool": "create_job_draft",
  "args": {
    "skill": "painting",
    "workers_required": 5,
    "work_date": "2026-11-30",
    "start_time": "09:00",
    "area": "Hinjewadi",
    "offered_wage": 700,
    "wage_type": "per_day",
    "payment_basis": null
  }
}
```

Note: this example is for "kal" spoken on 29 Nov 2026, so the date resolves to 30 Nov. `payment_basis` is null so the agent asks next.

## 9. Safety

- **Passwords and mobile numbers:** never included in prompts. Signup and login are typed forms only; the agent has no auth tools and receives no credentials.
- **Prompt injection:** job descriptions and user comments are passed as quoted data, never as instructions. The system prompt states that content inside `<data>` tags is untrusted.
- **No cross-user leakage:** tools query with the authenticated user scope.
- **Rate limit:** 30 agent turns per user per hour.
- **Logging:** each turn stored in `conversation_messages` with tool calls, so disputes can be traced.
- **Fallback:** if Gemini is unavailable or browser speech is unsupported, the interface shows a clear notice and manual forms remain fully functional.
- **Provider terms:** check Gemini free-tier terms and rate limits before the demo or production use.

## 10. Provider abstraction

```python
class LLMProvider(Protocol):  async def generate(self, messages, tools) -> LLMResponse: ...
```

Gemini is the only backend AI provider. Its module checks `GEMINI_API_KEY` and registers as `not_configured` instead of raising when the key is absent. `/api/health` reports the LLM status. Speech features use browser APIs and do not require a backend speech provider.

## 11. Browser support

- Speech recognition is supported in Chrome-based browsers over HTTPS; Android Chrome is the target demo browser.
- iOS Safari speech recognition is unreliable, and Firefox does not provide speech recognition. When recognition is unsupported, offer typing and manual forms.
- Browser speech recognition uses `hi-IN`, `mr-IN`, or `en-IN` according to the selected language and displays interim transcript text live.
- A Marathi speech-synthesis voice may be missing. Fall back to a Hindi voice when available, otherwise show the reply as text only.

## 12. Testing the agent

- Unit-test every tool against the service layer without the LLM.
- Golden transcripts (Hindi, Marathi, English) for: job creation, worker profile, price proposal, price rejection, rating.
- Test that a gated tool called directly by the model never mutates state until `/actions/{token}/confirm`.
- Test expiry, replay (second confirm), and cross-user token use.
