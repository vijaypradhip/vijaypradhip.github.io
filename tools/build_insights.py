"""Build the Insights library from the LinkedIn carousel decks.

Copies each published deck (HTML + PDF) into website/insights/decks/,
counts its slides, takes its date from the file's modified time, and
writes website/insights/catalog.js for the library, viewer and homepage.

Usage:  python website/tools/build_insights.py [source_dir]
Default source: V:/smc/linkedin-carousels

To publish a new deck: add a row to DECKS below, then re-run this script
(and tools/make_thumbs.py for its cover image).
"""
import datetime
import json
import os
import re
import shutil
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "V:/smc/linkedin-carousels"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "insights")
DECKS_OUT = os.path.join(OUT, "decks")

CATEGORIES = {
    "governance":   "Governance & Responsible AI",
    "security":     "Security & Privacy",
    "mlops":        "MLOps & LLMOps",
    "rag":          "RAG & Retrieval",
    "agents":       "Agentic AI",
    "architecture": "Architecture & Patterns",
    "cost":         "Inference & Cost",
    "internals":    "How Models Work",
    "industry":     "Industry & Trends",
}

# file, category, title, summary
DECKS = [
    ("day1-ai-governance", "governance", "Your AI Model Will Kill Your Company. Here's What Stops It", "Why governance, not more data or GPUs, decides whether AI survives production."),
    ("day2-healthcare-ai", "industry", "3 Things I Learned Deploying AI in Healthcare", "What building production ML in a regulated environment actually looks like."),
    ("day3-ai-security", "security", "6 Things to Check Before Your GenAI Goes Live", "A practitioner's security checklist from deploying AI in regulated healthcare."),
    ("day4-mlops-speed", "mlops", "How We Cut AI Deployment Time by 40%", "The unglamorous truth about shipping models faster."),
    ("day5-llm-evaluation", "mlops", "How I Actually Benchmark LLMs for Enterprise", "Seven evaluation dimensions that matter more than any public leaderboard."),
    ("day6-production-failures", "mlops", "Why Your AI Fails in Production", "Five silent killers that break ML systems after deployment."),
    ("day7-eu-ai-act", "governance", "The EU AI Act Just Made Your Indian GCC a Compliance Target", "You build AI in Hyderabad, it serves patients in Berlin. Here's what changes and what to do."),
    ("day8-model-card-template", "governance", "The Model Card I Use Before Every Deployment", "Not theory: the actual template I fill out before any model goes live."),
    ("day9-rag-vs-finetuning", "rag", "RAG vs Fine-Tuning: The Decision Framework I Use", "I've deployed both in production. Here's how to choose."),
    ("day10-red-team-llm", "security", "I Red-Teamed Our Own LLM", "Five attacks, three succeeded. What we learned and fixed."),
    ("day11-self-healing-pipeline", "mlops", "Our ML Pipeline Fixes Itself at 3 AM", "How a self-healing pipeline reduced incidents by 73%."),
    ("day12-vector-db-reality", "rag", "Vector DBs Are Overhyped", "I tested five in production. The database isn't why your RAG fails."),
    ("day13-ai-tech-stack", "architecture", "Our Enterprise AI Tech Stack", "What powers AI at scale across 5 business units and 1,000+ users."),
    ("day14-ai-observability", "mlops", "The AI Dashboard That Saved Us From 3 Silent Failures", "What we monitor, and what we almost missed."),
    ("day15-embedded-llms", "industry", "Embedded LLMs: 7 Problems Nobody Warns You About", "When the LLM lives inside your product, latency, liability, cost and failure modes all change."),
    ("day16-prompt-injection", "security", "Prompt Injection Is the New SQL Injection", "Same pattern, same mistake, different decade, and how to defend against it."),
    ("day17-ai-agents-production", "agents", "We Built an AI Agent. It Took 6 Months to Make It Reliable", "The demo took 2 days. Here's what filled the gap to production."),
    ("day18-llm-gateway", "architecture", "Stop Calling LLM APIs Directly", "The gateway pattern that prevents vendor lock-in, cost surprises and compliance gaps."),
    ("day19-ai-incident-response", "governance", "Our AI Model Failed in Production. Here's the Playbook", "Every team has incident response for servers. Almost none have one for AI."),
    ("day20-synthetic-data", "security", "We Trained a Model on 80% Synthetic Data", "Where synthetic data helps, where it's poison, and why ours outperformed the original."),
    ("day21-poc-to-production", "architecture", "87% of AI Projects Never Make It to Production", "I've shipped 14 and killed 9. Here's what separates the ones that ship."),
    ("day22-ai-cost-optimization", "cost", "How We Cut LLM Costs 10x Without Losing Quality", "From $47K to $4.2K a month across three clinical AI applications."),
    ("day23-federated-learning", "security", "Federated Learning: Train AI Without Sharing Patient Data", "How hospitals collaborate on models while every record stays on-premises."),
    ("day24-ai-supply-chain", "security", "AI Supply Chain Attacks: The Threat Nobody's Talking About", "Your model is only as secure as every dependency it was built on."),
    ("day25-feature-store", "mlops", "Feature Store: The Missing Piece in Your ML Pipeline", "Why teams duplicate work and get inconsistent results, and how a feature store fixes it."),
    ("day26-ai-ethics-board", "governance", "Building an AI Ethics Board That Actually Works", "How to give an ethics board real authority and impact in healthcare AI."),
    ("day27-multimodal-ai", "industry", "Multimodal AI in Production", "How healthcare systems combine images, text, structured data and audio."),
    ("day28-ai-technical-debt", "mlops", "AI Technical Debt: The Hidden Cost Nobody Budgets For", "Revisiting 'Hidden Technical Debt in ML Systems' for today's AI stacks."),
    ("day29-jev-vs-llms", "architecture", "Typed Decisions vs Text Generation", "Not every AI task needs a language model. Some just need a fast, typed answer."),
    ("day30-ai-architecture-patterns", "architecture", "7 AI Architecture Patterns Every Engineer Should Know", "RAG, agents, routers, feature stores, guardrails, HITL and ensembles: the essential blueprints."),
    ("day31-jev-vs-deepseek-cost", "cost", "The Real Cost of AI Decisions", "Typed decisions vs text generation: which one actually saves you money?"),
    ("tech01-transformer-architecture", "internals", "How Transformers Actually Work", "From tokens to attention to scaling laws, a first-principles walk through the architecture behind every LLM."),
    ("tech02-vector-databases", "rag", "Vector Databases Explained", "Why every AI app needs one, and how semantic search works under the hood."),
    ("tech03-llm-fine-tuning", "internals", "LLM Fine-Tuning Deep Dive: From LoRA to RLHF", "Five techniques for adapting a pretrained model without burning your GPU budget."),
    ("tech04-inference-optimization", "cost", "AI Inference Optimization", "Making models 10x faster and cheaper without touching accuracy."),
    ("tech05-autonomous-ai-agents", "agents", "From Chatbots to Action Takers", "ReAct, tool use, memory, planning and multi-agent systems explained."),
    ("tech06-mlops-pipeline", "mlops", "MLOps Pipeline Architecture", "How ML teams ship models like software: versioned, tested, automated and monitored."),
    ("tech07-edge-ai", "industry", "Edge AI: Running Intelligence Without the Cloud", "The model runs where the data is born: on the phone, the chip, the camera."),
    ("tech08-ai-to-superintelligence", "industry", "From Artificial Intelligence to Superintelligence", "ANI, AGI and ASI: where we are, what's coming, and why it matters for engineers."),
    ("tech09-mixture-of-experts", "cost", "Mixture of Experts: How Giant Models Run Cheap", "Sparse routing, total vs active parameters, and why big models use a fraction of themselves."),
    ("tech10-model-context-protocol", "agents", "Model Context Protocol: The USB-C of AI Integrations", "One open standard for connecting AI apps to tools and data."),
    ("tech11-reasoning-models", "internals", "Reasoning Models: When AI Learns to Think Longer", "How test-time compute changes the way we architect AI systems."),
    ("tech12-knowledge-graphs-graphrag", "rag", "GraphRAG: When Vectors Aren't Enough", "Similarity finds related text. Graphs find connected facts."),
    ("tech13-diffusion-models", "internals", "Diffusion Models: How AI Turns Noise Into Images", "How a network learns to carve structure out of random static."),
    ("tech14-distributed-training", "internals", "Distributed Training: How Models Train on 10,000 GPUs", "Data, tensor and pipeline parallelism, ZeRO/FSDP, and keeping it all alive."),
    ("tech15-context-engineering", "architecture", "Context Engineering: The Skill That Replaced Prompt Engineering", "What the model sees matters more than how you phrase the ask."),
    ("tech16-state-space-models", "internals", "Beyond Transformers: State Space Models & Mamba", "Why attention gets expensive on long sequences, and the linear-time alternative."),
    ("tech17-voice-ai-agents", "agents", "Voice AI Agents: The Real-Time Pipeline", "Why a voice agent is a latency problem first and a model problem second."),
    ("tech18-structured-outputs", "architecture", "Structured Outputs: Valid JSON Every Time", "From 'please respond in JSON' to constrained decoding your code can trust."),
    ("tech19-computer-use-agents", "agents", "Computer-Use Agents: AI That Clicks, Types and Browses", "When the model operates software the way a person does."),
    ("tech20-ai-coding-agents", "agents", "How AI Coding Agents Actually Work", "A model in a loop, with tools, verification and a human at the gates."),
    ("tech21-mechanistic-interpretability", "governance", "Mechanistic Interpretability: Inside the Black Box", "Features, sparse autoencoders, steering and circuits, and their limits."),
    ("tech22-time-series-foundation-models", "internals", "Time-Series Foundation Models", "One pretrained model, many series, no per-series fitting."),
    ("tech23-microsoft-365-outage", "industry", "Outlook Went Down. Here's How to Be Ready Next Time", "What happened, what we can conclude, and how to respond to a SaaS outage."),
    ("tech24-tokenization", "internals", "Tokenization: The Hidden Layer Behind Cost, Speed and Quality", "How your text is chopped into pieces, and why it decides what you pay."),
    ("tech25-rerankers-retrieval", "rag", "Rerankers: The 2-Stage Retrieval Trick That Fixes RAG", "Retrieve wide and fast, then rerank narrow and smart."),
    ("tech26-agent-to-agent-protocols", "agents", "Agent-to-Agent Protocols", "What it takes for agents from different teams and vendors to work together."),
    ("tech27-differential-privacy", "security", "Differential Privacy: Training AI Without Leaking Data", "A mathematical limit on what a model can reveal about the people in its data."),
    ("tech28-robotics-foundation-models", "industry", "Robotics Foundation Models: When AI Gets a Body", "General models that see, read an instruction and act in the physical world."),
    ("tech29-ai-chips", "cost", "AI Chips Explained: GPUs, TPUs and the Memory Wall", "What actually limits AI speed: compute, memory, precision and interconnect."),
    ("tech30-ai-watermarking-provenance", "governance", "AI Watermarking & Provenance", "Can we still tell what's real? Detectors, watermarks and content credentials."),
    ("tech31-ai-model-landscape-nov-2026", "industry", "The AI Model Landscape: November 2026", "Frontier releases, giant open-weight models and enterprise agents: what an architect should take away."),
    ("tech32-gated-frontier-models", "governance", "Gated AI: Why Frontier Labs Restrict Their Best Models", "Two versions of the same model, and what that means for your architecture."),
    ("tech33-4bit-inference-nvfp4", "cost", "The 4-Bit Era: NVFP4 and Low-Precision Inference", "How 4-bit formats are changing AI costs, and what to test before you ship."),
    ("tech34-model-optimization-2026", "cost", "The 2026 Model Optimization Stack", "Prune, distill, quantize, sparsify: which techniques are gaining ground."),
    ("tech35-open-weight-models-2026", "industry", "Open-Weight AI in 2026", "Giant MoEs, permissive licenses and sovereign AI: when open weights pay off."),
    ("tech36-enterprise-agents-nov-2026", "agents", "Agents Go Enterprise", "The story is no longer demos. It's platforms, perimeter, governance and control."),
    ("tech37-ai-power-and-pushback", "industry", "AI's Physical Footprint: Chips, Power and Pushback", "Why power, cooling and land are becoming design constraints for AI."),
    ("tech38-ai-encryption-bitcoin-crash", "security", "AI, Encryption & the Bitcoin Crash", "What actually happened, and what didn't, separated into facts and open questions."),
    ("tech39-post-quantum-cryptography", "security", "Post-Quantum Cryptography: The Migration to Plan Now", "The hard part isn't the math. It's finding every place you use public-key crypto."),
    ("tech40-embedding-models", "rag", "Embedding Models Explained", "How text becomes searchable meaning, and how to choose a model."),
    ("tech41-rope-long-context", "internals", "How LLMs Read 1M Tokens: RoPE and Long Context", "Position encoding, context extension, and whether long windows are actually used well."),
    ("tech42-kv-cache-deep-dive", "cost", "The KV Cache: The Hidden Memory Bill of Every LLM", "How MHA, MQA, GQA and MLA shrink it."),
    ("tech43-rag-chunking-strategies", "rag", "Chunking Strategies for RAG", "The most underrated decision in your retrieval pipeline."),
    ("tech44-model-routing-cascades", "architecture", "Model Routing & Cascades", "Pay frontier prices only when you need frontier answers."),
    ("tech45-ai-data-flywheel", "architecture", "The AI Data Flywheel", "How real usage becomes signals, evals and fixes that compound every week."),
]


def main():
    os.makedirs(DECKS_OUT, exist_ok=True)
    catalog = []
    for slug, cat, title, summary in DECKS:
        src_html = os.path.join(SRC, slug + ".html")
        if not os.path.exists(src_html):
            print("MISSING", slug)
            continue
        html = open(src_html, encoding="utf-8", errors="replace").read()
        slides = len(re.findall(r'class="slide[ "]', html))
        shutil.copy2(src_html, os.path.join(DECKS_OUT, slug + ".html"))
        src_pdf = os.path.join(SRC, slug + ".pdf")
        has_pdf = os.path.exists(src_pdf)
        if has_pdf:
            shutil.copy2(src_pdf, os.path.join(DECKS_OUT, slug + ".pdf"))
        m = re.match(r"(day|tech)(\d+)", slug)
        series = "Production AI" if m.group(1) == "day" else "Tech Deep Dive"
        date = datetime.date.fromtimestamp(os.path.getmtime(src_html)).isoformat()
        catalog.append({
            "slug": slug, "series": series, "num": int(m.group(2)),
            "title": title, "summary": summary,
            "category": cat, "slides": slides, "date": date, "pdf": has_pdf,
        })
    catalog.sort(key=lambda d: (d["date"], d["num"]), reverse=True)
    with open(os.path.join(OUT, "catalog.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by tools/build_insights.py. Do not edit by hand.\n")
        f.write("window.CATEGORIES = " + json.dumps(CATEGORIES, indent=1) + ";\n")
        f.write("window.CATALOG = " + json.dumps(catalog, indent=1, ensure_ascii=False) + ";\n")
    print(f"{len(catalog)} decks, {sum(d['slides'] for d in catalog)} slides, "
          f"{sum(d['pdf'] for d in catalog)} PDFs")
    for c in CATEGORIES:
        print(f"  {CATEGORIES[c]}: {sum(d['category'] == c for d in catalog)}")


if __name__ == "__main__":
    main()
