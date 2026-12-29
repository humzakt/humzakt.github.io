#!/usr/bin/env python3
"""Build llms.txt and llms-full.txt from blog/article-meta.json and the post HTML.

llms.txt follows the llms.txt convention (H1, blockquote summary, sections of
links with one-line notes, an "Optional" section). llms-full.txt carries the
plain text of every post. Run from anywhere:  python3 scripts/generate_llms.py
"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://humzatareen.com"

# One description of Humza, used in both files. Facts come from the resume and
# engineering/research pages; keep it in step with the home page intro.
ONE_LINE = ("Humza Tareen is an AI engineer and researcher based in Islamabad, Pakistan. "
            "He builds production AI systems (LLM evaluation services, RAG retrieval, agent pipelines) "
            "and co-authored an IEEE EMBC 2025 paper on explainable glaucoma detection.")

ABOUT = [
    "Senior AI Software Engineer (contract) at Nebroo (remote, June 2026 to present): AI video tools (an AI video ad generator, Hook Machine for 3-second ad openers, Variant Multiplier, a 9:16-to-16:9 reframing tool) and an AI customer-support pipeline for an e-commerce client, including an Action Engine that can cancel orders.",
    "Forward Deployed Engineer at Turing (remote, July 2025 to present): built 10 production microservices on GCP "
    "(Cloud Run, GKE, AlloyDB, Pub/Sub, Cloud Tasks) for an AI agent evaluation platform, including the evaluation "
    "engine, an LLM-as-judge scoring service, a pgvector RAG retrieval service and an RL training arena.",
    "Earlier at Turing: Pod Lead (March to July 2025) for a team of 10+ engineers across 3 continents, and LLM Python "
    "Developer (September 2024 to March 2025): developed domain-specific LLMs for Apple, Meta and Bytedance (RLHF, "
    "prompt engineering, reasoning) and built evaluation harnesses.",
    "Royal Cyber (February 2024 to July 2025): GenAI solutions for Fortune 500 clients on MuleSoft, Salesforce, "
    "IBM iPaaS and Apache Kafka; co-built RC AI OPS, an agentic error-resolution system that improved backend efficiency by 50%.",
    "OIRRC, automation consultant (project, March to April 2026): cut clinical study document generation from 3 weeks to under 24 hours.",
    "NCAI Deep Learning Lab, researcher (September 2023 to May 2024): OptiGuard, explainable glaucoma classification, "
    "published at IEEE EMBC 2025; 1st Prize, SEECS Open House.",
    "Education: BS Computer Science, National University of Sciences and Technology (NUST), Islamabad, 2024.",
    "Certifications: IBM Certified Cloud Automation Sales Consultant, MuleSoft Certified Developer Level 1, "
    "Microsoft Power Platform Fundamentals (PL-900).",
]

PROFILES = [
    ("Home", "/", "Short introduction and the 2-minute video intro"),
    ("Engineering portfolio", "/engineering.html", "Experience, skills, education and featured articles"),
    ("Research profile", "/research.html", "Publication, research interests and research experience"),
    ("Blog index", "/blog.html", "All posts, newest first"),
]

# Off-site profiles listed under Profiles, after the site's own pages.
PROFILES_OFFSITE = [
    ("ORCID", "https://orcid.org/0009-0002-8206-2856", "Researcher identifier record (0009-0002-8206-2856)"),
]

ELSEWHERE = [
    ("OptiGuard paper (IEEE Xplore)", "https://ieeexplore.ieee.org/document/11253669",
     "OptiGuard: Generalized, Attention-Driven and Explainable Glaucoma Classification, IEEE EMBC 2025"),
    ("dev-starter-kit", "https://github.com/humzakt/dev-starter-kit",
     "Starter repo: CI quality gates, pre-commit hooks, incident runbook, AI coding tool instruction files"),
    ("ai-writing-markers", "https://github.com/humzakt/ai-writing-markers",
     "Source-backed catalogue of AI-writing patterns with a local checker; dataset and Space on Hugging Face"),
    ("GitHub", "https://github.com/humzakt", "Code"),
    ("LinkedIn", "https://www.linkedin.com/in/humzakt", "Profile"),
    ("DEV Community", "https://dev.to/humzakt", "Cross-posted articles"),
    ("Medium", "https://medium.com/@humzakt", "Cross-posted articles"),
]

# Strongest posts by topic (post ids). Everything else goes under "Optional".
TOPICS = [
    ("AI evaluation and RL training platforms", [
        "building-ai-evaluation-platform-gcp", "atlas-evaluations-core-engine", "auto-rater-service-llm-scoring",
        "rl-training-arena-code-agents", "long-horizon-rl-task-pipelines", "configurable-step-agents-golden-hashes",
        "frozen-settings-check-rules-harbor-trials", "multi-turn-agent-evaluation-persistent-state",
        "responses-api-support-agent-framework", "docker-image-hardening-ai-benchmarks"]),
    ("RAG and knowledge bases", [
        "rag-embedding-migration-zero-downtime", "rag-service-embedding-search",
        "zero-downtime-kb-manifests-chunk-atomicity"]),
    ("LLM judges and safe automation", [
        "thinking-models-safety-judge-schemas", "action-engine-closed-policy-shadow-replay",
        "llm-adjudication-dedup-false-positives"]),
    ("Cloud reliability on GCP", [
        "debugging-alloydb-ssl-connection-drops", "event-driven-architecture-gcp-pubsub",
        "idempotent-cloud-tasks-handlers-python", "dead-letter-queue-pipeline-reliability",
        "gcs-race-conditions-generation-fenced-leases", "analytics-rewrite-closed-pipeline-metrics"]),
    ("AI video generation pipeline", [
        "ai-video-generation-pipeline-architecture", "ai-critic-panel-verifying-generated-ads",
        "billing-what-the-vendor-billed", "caching-correctly-cost-experiments", "multi-presenter-cast-pipeline",
        "six-reference-sweep-eval-harness"]),
    ("Security and engineering practice", [
        "security-audit-ai-platform-25-critical-issues", "production-bug-hunting-33-issues",
        "guard-service-auth-gateway", "ci-cd-quality-gates-test-infrastructure", "dev-starter-kit-ai-coding-tools"]),
    ("Open-source tools", [
        "ai-writing-markers-huggingface-dataset", "psx-investor-fastapi-stock-tool"]),
]


class BodyText(HTMLParser):
    """Turns a post's blog-content div into plain Markdown-like text."""

    BLOCK = {"p", "li", "h2", "h3", "h4", "pre", "tr", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf = [], []
        self.depth = 0          # div depth inside blog-content
        self.inside = False
        self.done = False
        self.skip = 0           # inside blog-summary, script, style, svg
        self.pre = False
        self.cells = None
        self.summary = []
        self.in_summary = False

    def flush(self, prefix=""):
        text = "".join(self.buf)
        self.buf = []
        if not self.pre:
            text = re.sub(r"\s+", " ", text).strip()
        if text:
            self.out.append(prefix + text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "") or ""
        if self.done:
            return
        if not self.inside:
            if tag == "div" and "blog-content" in cls.split():
                self.inside, self.depth = True, 1
            return
        if tag == "div":
            self.depth += 1
            if "blog-summary" in cls.split():
                self.in_summary = True
                self.summary_depth = self.depth
        if tag in ("script", "style", "svg"):
            self.skip += 1
        if tag in ("footer",) or ("blog-footer" in cls.split()):
            self.done = True
        if tag == "pre":
            self.flush()
            self.pre = True
        if tag == "tr":
            self.cells = []
        if tag in ("td", "th") and self.cells is not None:
            self.buf = []
        if tag == "br":
            self.buf.append(" ")

    def handle_endtag(self, tag):
        if not self.inside or self.done:
            return
        if tag in ("script", "style", "svg"):
            self.skip = max(0, self.skip - 1)
            return
        if tag == "div":
            if self.in_summary and self.depth == self.summary_depth:
                self.in_summary = False
                self.summary = self.buf
                self.buf = []
            self.depth -= 1
            if self.depth == 0:
                self.flush()
                self.done = True
            return
        if self.in_summary:
            return
        if tag == "pre":
            code = "".join(self.buf).strip("\n")
            self.buf = []
            self.pre = False
            if code:
                self.out.append("~~~\n" + code + "\n~~~")
        elif tag in ("td", "th") and self.cells is not None:
            self.cells.append(re.sub(r"\s+", " ", "".join(self.buf)).strip())
            self.buf = []
        elif tag == "tr" and self.cells is not None:
            self.out.append("| " + " | ".join(self.cells) + " |")
            self.cells = None
        elif tag == "h2":
            self.flush("### ")
        elif tag in ("h3", "h4"):
            self.flush("#### ")
        elif tag == "li":
            self.flush("- ")
        elif tag in ("p", "blockquote"):
            self.flush()

    def handle_data(self, data):
        if self.inside and not self.done and not self.skip:
            self.buf.append(data)


def post_text(path):
    p = BodyText()
    p.feed(path.read_text(encoding="utf-8"))
    lines = p.out
    # Drop the "Related Articles" tail: it only repeats links.
    for i, line in enumerate(lines):
        if line.lower().startswith("### related"):
            lines = lines[:i]
            break
    summary = re.sub(r"\s+", " ", "".join(p.summary)).strip()
    summary = re.sub(r"^In short:\s*", "", summary)
    return summary, "\n\n".join(lines)


def url(pid):
    return f"{SITE}/blog/{pid}.html"


def main():
    meta = json.loads((ROOT / "blog" / "article-meta.json").read_text(encoding="utf-8"))
    meta = [m for m in meta if (ROOT / "blog" / f"{m['id']}.html").exists()]
    meta.sort(key=lambda m: m["date"], reverse=True)
    by_id = {m["id"]: m for m in meta}

    # llms.txt
    out = ["# Humza Tareen", "", "> " + ONE_LINE, "",
           "Personal site of Humza Tareen: engineering and research profiles, and a technical blog about "
           "production systems he has built.", "",
           "## About", ""]
    out += [f"- {line}" for line in ABOUT]
    out += ["", "## Profiles", ""]
    out += [f"- [{t}]({SITE}{p}): {d}" for t, p, d in PROFILES]
    out += [f"- [{t}]({u}): {d}" for t, u, d in PROFILES_OFFSITE]
    out += ["", "## Research and open source", ""]
    out += [f"- [{t}]({u}): {d}" for t, u, d in ELSEWHERE]
    listed = set()
    for topic, ids in TOPICS:
        out += ["", f"## {topic}", ""]
        for pid in ids:
            m = by_id.get(pid)
            if not m:
                continue
            listed.add(pid)
            out.append(f"- [{m['title']}]({url(pid)}): {m['summary']}")
    out += ["", "## Optional", "",
            f"- [Full text of every post]({SITE}/llms-full.txt): plain-text copy of all {len(meta)} posts",
            f"- [RSS feed]({SITE}/blog/feed.xml): new posts"]
    for m in meta:
        if m["id"] not in listed:
            out.append(f"- [{m['title']}]({url(m['id'])}) ({m['date']})")
    (ROOT / "llms.txt").write_text("\n".join(out) + "\n", encoding="utf-8")

    # llms-full.txt
    full = ["# Humza Tareen: full text of the blog", "", "> " + ONE_LINE, "", "## About", ""]
    full += [f"- {line}" for line in ABOUT]
    full += ["", f"Index: {SITE}/llms.txt", ""]
    for m in meta:
        summary, body = post_text(ROOT / "blog" / f"{m['id']}.html")
        full += ["---", "", f"## {m['title']}", "",
                 f"URL: {url(m['id'])}",
                 f"Published: {m['date']}",
                 f"Tags: {', '.join(m.get('components', []))}",
                 f"Summary: {summary or m['summary']}", "", body, ""]
    (ROOT / "llms-full.txt").write_text("\n".join(full).rstrip() + "\n", encoding="utf-8")
    print(f"llms.txt: {len(listed)} featured, {len(meta) - len(listed)} optional; llms-full.txt: {len(meta)} posts")


if __name__ == "__main__":
    main()
