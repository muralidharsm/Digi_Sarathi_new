# 🧭 DigiSaarthi

> **An Agentic AI Companion that Guides SBI Customers to Confident Digital Banking**
> SBI Hackathon · Theme: *Agentic AI & Emerging Tech* · Problem Statement: *Digital Adoption*

DigiSaarthi is not another chatbot that *answers questions*. It is a proactive,
voice-first **multi-agent system** that **senses** which digital services a customer
has not yet adopted, then **guides them step-by-step through their first transaction**
— with consent at every step — turning hesitation into habit.

---

## ✨ Why it's different

| Ordinary chatbot | DigiSaarthi |
|---|---|
| Waits to be asked | **Proactively** spots unused services & drop-offs |
| Only explains | **Completes the task with you**, step by step |
| English, text only | **Voice-first**, multiple Indian languages |
| One model | **Orchestrator + 6 specialist agents** (perceive → reason → plan → act) |

---

## 🟢 Runs out of the box (zero AI setup)

DigiSaarthi is built to **never break during a demo**. Every heavy dependency is
optional and auto-detected. If it's missing, a lightweight fallback takes over:

| Capability | Full (installed) | Fallback (default) |
|---|---|---|
| Language model | Llama 3.2 via **Ollama** | Deterministic templates |
| Semantic search | **ChromaDB** + sentence-transformers | Keyword retriever (pure Python) |
| Translation | **deep-translator** | English passthrough |
| Voice (TTS/STT) | **gTTS / Whisper** | Text only |
| Synthetic data | **Faker** | Built-in name pool |

The **agentic behaviour itself — gap detection, routing, guided flows, recommendations,
safety — is real Python and always runs.** The AI stack only makes the prose and voice nicer.
The sidebar shows live/fallback badges for each.

---

## 🚀 Quick start

```bash
git clone https://github.com/<your-username>/DigiSaarthi.git
cd DigiSaarthi

pip install -r requirements.txt   # just streamlit + plotly
python setup_demo.py              # seed synthetic customers + build knowledge base
streamlit run app.py              # open the app
```

Then in the sidebar, **Login as "Lakshmi Iyer"** (she has never used digital banking)
and watch DigiSaarthi proactively guide her through her first UPI payment.

### Unlock the full AI stack (optional)

```bash
pip install -r requirements-full.txt
# install Ollama from https://ollama.com, then:
ollama pull llama3.2
```

---

## 🧠 Architecture

```
Customer (voice / text, any language)
        → Streamlit UI
        → Language & Voice Agent   (Whisper · translate · gTTS)
        → Orchestrator Agent       (intent, plan, route)
        → Profile & Adoption-Gap Agent
        → { Education · Guided Action · Recommendation · FAQ(RAG) · Trust & Safety }
        → Decision / Response Synthesis
        → SQLite (profiles + adoption events) → SBI Analytics Dashboard
        → Personalized vernacular reply (text + voice)
```

**The agents**

- **Orchestrator** — perceives profile + message, detects intent, routes, and layers safety + recommendations.
- **Adoption-Gap** — finds never-used services & drop-offs; powers the proactive nudge.
- **Education** — explains concepts simply, grounded in the knowledge base (RAG).
- **Guided Action** — the core: a consent-driven state machine that completes a real (simulated) transaction with the user.
- **Recommendation** — suggests the next-best service after a success (cross-sell).
- **FAQ** — RAG answers from verified SBI content (prevents hallucination).
- **Trust & Safety** — fraud guardrails + consent confirmation.
- **Language & Voice** — vernacular speech-in/speech-out and translation.

---

## 🎬 Demo flow (try this)

1. Login as **Lakshmi Iyer** → DigiSaarthi proactively offers to teach UPI.
2. Click **"Yes, guide me"** → it walks her through amount → payee → consent.
3. Confirm → ✅ simulated payment completes, adoption is logged.
4. It adds a **fraud-safety tip** and recommends the **next service** (bill payment).
5. Switch the sidebar to **SBI Dashboard** → see nudges, the adoption funnel, and completion rate update live.

Login as **Ravi Kumar** to see the cross-sell story (he pays but never invests → SIP nudge).

---

## 🗂️ Project structure

```
DigiSaarthi/
├── app.py                      # Streamlit chat UI
├── dashboard.py                # SBI adoption analytics
├── run.py                      # one-command launcher
├── setup_demo.py               # seed data + build KB
├── digisaarthi/
│   ├── config.py               # paths, languages, services, branding
│   ├── llm.py                  # Ollama + template fallback
│   ├── banking_sandbox.py      # simulated transactions (no real money)
│   ├── orchestrator.py         # the brain (router + optional LangGraph)
│   ├── agents/
│   │   ├── adoption_gap_agent.py
│   │   ├── education_agent.py
│   │   ├── guided_action_agent.py
│   │   ├── recommendation_agent.py
│   │   ├── faq_agent.py
│   │   ├── safety_agent.py
│   │   └── language_agent.py
│   ├── knowledge_base/
│   │   ├── sbi_services.md      # curated, plain-language KB
│   │   └── vectorstore.py       # Chroma + keyword fallback
│   └── database/
│       ├── schema.sql · db.py · seed_data.py
└── tests/test_agents.py
```

---

## 🧪 Tests

```bash
python tests/test_agents.py        # or:  python -m pytest -q
```

Covers gap detection, the full guided-payment flow, the safety guardrail, the
`"pay now"` consent edge case, and RAG retrieval — all with no external deps.

---

## 🗺️ Roadmap

- **Phase 1 (this hackathon):** live demo with a simulated banking sandbox.
- **Phase 2:** WhatsApp + IVR channels for feature-phone / low-bandwidth users.
- **Phase 3:** secure YONO / Account Aggregator integration.
- **Phase 4:** fine-tuned Indic LLM + on-device privacy for nationwide rollout.

---

## ⚠️ Disclaimer

This is a hackathon prototype. **All banking transactions are simulated** in
`banking_sandbox.py` — no real SBI systems, accounts, or money are involved.
**All customer data is synthetic** (generated by `seed_data.py`). DigiSaarthi is
an independent project and is not affiliated with or endorsed by SBI.

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Murali Dhar** — Solo Participant, SBI Hackathon.
