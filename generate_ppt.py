"""
DevPilot — Premium 25-Slide Presentation Generator
────────────────────────────────────────────────────
Rich content · Layered architecture diagrams · Data tables
Professional dark-gradient theme with accent colours
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

# ══════════════════════════  DESIGN SYSTEM  ═══════════════════════

# Colours
BG         = RGBColor(0x0B, 0x0F, 0x1A)
BG_CARD    = RGBColor(0x13, 0x1A, 0x2E)
BG_CARD2   = RGBColor(0x1A, 0x23, 0x3A)
CYAN       = RGBColor(0x38, 0xBD, 0xF8)
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
SILVER     = RGBColor(0xCB, 0xD5, 0xE1)
MUTED      = RGBColor(0x94, 0xA3, 0xB8)
ORANGE     = RGBColor(0xFB, 0x92, 0x3C)
GREEN      = RGBColor(0x4A, 0xDE, 0x80)
PURPLE     = RGBColor(0xA7, 0x8B, 0xFA)
PINK       = RGBColor(0xF4, 0x72, 0xB6)
RED_C      = RGBColor(0xFB, 0x73, 0x85)
YELLOW     = RGBColor(0xFA, 0xCC, 0x15)
TEAL       = RGBColor(0x2D, 0xD4, 0xBF)

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
SW = prs.slide_width
SH = prs.slide_height

# ══════════════════════════  HELPERS  ═════════════════════════════

def _bg(slide):
    fill = slide.background.fill; fill.solid(); fill.fore_color.rgb = BG

def _rect(slide, l, t, w, h, color, radius=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, l, t, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = color; s.line.fill.background()
    return s

def _line_h(slide, l, t, w, color=CYAN, thick=Pt(2)):
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, thick)
    ln.fill.solid(); ln.fill.fore_color.rgb = color; ln.line.fill.background()
    return ln

def _txt(slide, text, l, t, w, h, size=Pt(18), color=WHITE, bold=False, align=PP_ALIGN.LEFT, wrap=True):
    tf = slide.shapes.add_textbox(l, t, w, h).text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]; p.alignment = align
    p.text = text; p.font.size = size; p.font.bold = bold; p.font.color.rgb = color
    return tf

def _title_slide(slide, title, subtitle="", number=""):
    _bg(slide)
    # Top accent bar
    _rect(slide, 0, 0, SW, Inches(0.05), CYAN, False)
    # Slide number badge (right)
    if number:
        badge = _rect(slide, Inches(12.0), Inches(0.2), Inches(1.05), Inches(0.45), BG_CARD)
        _txt(slide, number, Inches(12.0), Inches(0.23), Inches(1.05), Inches(0.4), Pt(13), MUTED, False, PP_ALIGN.CENTER)
    # Side accent line
    _rect(slide, Inches(0.55), Inches(0.5), Inches(0.06), Inches(0.85), CYAN, False)
    # Title
    _txt(slide, title, Inches(0.8), Inches(0.5), Inches(10.5), Inches(0.6), Pt(30), WHITE, True)
    if subtitle:
        _txt(slide, subtitle, Inches(0.8), Inches(1.05), Inches(10.5), Inches(0.4), Pt(15), MUTED)

def _card(slide, l, t, w, h, title, items, title_color=CYAN, border_color=None):
    """Card box with title + bullet items."""
    bx = _rect(slide, l, t, w, h, BG_CARD)
    if border_color:
        bx.line.color.rgb = border_color; bx.line.width = Pt(1.5)
    # Title
    _txt(slide, title, l + Inches(0.25), t + Inches(0.15), w - Inches(0.5), Inches(0.4), Pt(17), title_color, True)
    # Divider
    _line_h(slide, l + Inches(0.25), t + Inches(0.55), w - Inches(0.5), title_color, Pt(1))
    # Items
    tf = slide.shapes.add_textbox(l + Inches(0.25), t + Inches(0.7), w - Inches(0.5), h - Inches(0.9)).text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item; p.font.size = Pt(14); p.font.color.rgb = SILVER; p.space_after = Pt(5)

def _stat_box(slide, l, t, value, label, color=CYAN):
    _rect(slide, l, t, Inches(2.6), Inches(1.4), BG_CARD)
    _txt(slide, value, l, t + Inches(0.15), Inches(2.6), Inches(0.6), Pt(36), color, True, PP_ALIGN.CENTER)
    _txt(slide, label, l, t + Inches(0.85), Inches(2.6), Inches(0.4), Pt(13), MUTED, False, PP_ALIGN.CENTER)

def _arch_node(slide, text, x, y, w=Inches(2.2), h=Inches(0.7), fill=BG_CARD2, fc=WHITE, border=None):
    sh = _rect(slide, x, y, w, h, fill)
    if border:
        sh.line.color.rgb = border; sh.line.width = Pt(1.5)
    _txt(slide, text, x, y + Inches(0.08), w, h - Inches(0.08), Pt(12), fc, True, PP_ALIGN.CENTER)
    return sh

def _section_divider(slide, section_num, title, subtitle):
    _bg(slide)
    _rect(slide, 0, 0, SW, SH, BG_CARD, False)
    # Large number
    _txt(slide, f"0{section_num}", Inches(1.0), Inches(1.5), Inches(3), Inches(1.5), Pt(96), CYAN, True)
    # Divider line
    _line_h(slide, Inches(1.0), Inches(3.3), Inches(3.5), CYAN, Pt(3))
    _txt(slide, title, Inches(1.0), Inches(3.7), Inches(10), Inches(1.0), Pt(40), WHITE, True)
    _txt(slide, subtitle, Inches(1.0), Inches(4.6), Inches(10), Inches(0.6), Pt(18), SILVER)

def _bullets_rich(slide, items, l=Inches(0.8), t=Inches(1.8), w=Inches(11.5), sz=Pt(16)):
    tf = slide.shapes.add_textbox(l, t, w, Inches(5.2)).text_frame
    tf.word_wrap = True
    for i, (icon, text, desc) in enumerate(items):
        # Main line
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = f"{icon}  {text}"
        run.font.size = Pt(18); run.font.bold = True; run.font.color.rgb = WHITE
        p.space_before = Pt(12); p.space_after = Pt(2)
        # Description
        if desc:
            p2 = tf.add_paragraph()
            p2.text = f"      {desc}"
            p2.font.size = Pt(14); p2.font.color.rgb = MUTED; p2.space_after = Pt(6)

def _table_slide_data(slide, headers, rows, col_widths, top_start=Inches(1.8)):
    """Draw a visual table using shapes (more styleable than native tables)."""
    cols = len(headers)
    rh = Inches(0.5)
    left_margin = Inches(0.5)

    # Header row
    x = left_margin
    for ci, hdr in enumerate(headers):
        _rect(slide, x, top_start, col_widths[ci], rh, CYAN, False)
        _txt(slide, hdr, x + Inches(0.1), top_start + Inches(0.05), col_widths[ci] - Inches(0.2), rh, Pt(13), BG, True, PP_ALIGN.CENTER)
        x += col_widths[ci]

    # Data rows
    for ri, row in enumerate(rows):
        ry = top_start + rh + ri * rh
        bg_r = BG_CARD if ri % 2 == 0 else BG_CARD2
        x = left_margin
        for ci, cell in enumerate(row):
            _rect(slide, x, ry, col_widths[ci], rh, bg_r, False)
            _txt(slide, cell, x + Inches(0.1), ry + Inches(0.05), col_widths[ci] - Inches(0.2), rh, Pt(12), SILVER, False, PP_ALIGN.CENTER)
            x += col_widths[ci]


# ═══════════════════════════════════════════════════════════════════
#                           SLIDES
# ═══════════════════════════════════════════════════════════════════

# ── SLIDE 1: Title ───────────────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6]); _bg(s)
# Background accent shape
_rect(s, 0, 0, SW, Inches(0.08), CYAN, False)
_rect(s, Inches(0.8), Inches(5.8), Inches(4), Inches(0.04), CYAN, False)

# Logo-style element
_rect(s, Inches(0.8), Inches(1.8), Inches(0.12), Inches(2.5), CYAN, False)

_txt(s, "DevPilot", Inches(1.3), Inches(1.8), Inches(8), Inches(1.0), Pt(64), WHITE, True)
_txt(s, "AI-Powered End-to-End", Inches(1.3), Inches(2.9), Inches(8), Inches(0.6), Pt(30), CYAN, False)
_txt(s, "Software Development Lifecycle Automation", Inches(1.3), Inches(3.5), Inches(10), Inches(0.6), Pt(30), CYAN, False)

_txt(s, "A multi-agent platform that transforms natural language requirements into\nfully deployed, tested, and documented software — autonomously.", Inches(1.3), Inches(4.5), Inches(9), Inches(0.8), Pt(16), SILVER)

_txt(s, "February 2026  |  Phase 2 — Multi-Agent Agentic SDLC", Inches(1.3), Inches(5.9), Inches(6), Inches(0.4), Pt(14), MUTED)

# Right side stat boxes
_stat_box(s, Inches(9.8), Inches(2.0), "8", "AI Agents", CYAN)
_stat_box(s, Inches(9.8), Inches(3.7), "7", "SDLC Phases", PURPLE)
_stat_box(s, Inches(9.8), Inches(5.4), "10+", "Languages", GREEN)


# ── SLIDE 2: Agenda ──────────────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Presentation Agenda", "Comprehensive overview of the DevPilot platform", "01")

agenda = [
    ("01", "Understanding the Problem Statement", "Why current SDLC processes are broken"),
    ("02", "Need of the Project", "The business case for AI-driven automation"),
    ("03", "Domain Description", "AI-Driven Software Engineering & Multi-Agent Systems"),
    ("04", "Modules Identified", "9 core modules powering the platform"),
    ("05", "System Architecture & Design", "Layered architecture, agent fabric, data flow"),
    ("06", "Technology Stack", "Backend, frontend, AI, infrastructure"),
    ("07", "Jira-Centric SDLC Workflow", "7 automated phases from idea to deployment"),
    ("08", "Time Plan for Project Execution", "16-week implementation roadmap with Gantt"),
    ("09", "Project Work Highlights", "Key innovations and differentiators"),
    ("10", "Future Scope & Conclusion", "Roadmap, scalability, Q&A"),
]
for i, (num, title, desc) in enumerate(agenda):
    y = Inches(1.65) + Inches(i * 0.55)
    # Number badge
    _rect(s, Inches(0.7), y, Inches(0.6), Inches(0.42), CYAN)
    _txt(s, num, Inches(0.7), y + Inches(0.04), Inches(0.6), Inches(0.35), Pt(14), BG, True, PP_ALIGN.CENTER)
    # Title
    _txt(s, title, Inches(1.5), y + Inches(0.02), Inches(5.5), Inches(0.4), Pt(16), WHITE, True)
    # Description
    _txt(s, desc, Inches(7.2), y + Inches(0.05), Inches(5.5), Inches(0.35), Pt(13), MUTED)


# ── SLIDE 3: Section Divider — Problem Statement ────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_section_divider(s, 1, "Understanding the Problem Statement", "Why traditional SDLC is failing modern development teams")


# ── SLIDE 4: Problem Statement Detail ──────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "The Problem: Manual SDLC is Broken", "Key pain points that DevPilot addresses", "02")

_card(s, Inches(0.5), Inches(1.65), Inches(5.9), Inches(2.6),
    "Process Inefficiencies", [
        "  60-70% of developer time spent on repetitive tasks",
        "  Average requirement-to-deployment: 4-12 weeks",
        "  Manual handoffs create 3-5 day delays per phase",
        "  Inconsistent documentation across projects",
        "  Knowledge silos — expertise trapped in individuals",
    ], ORANGE)

_card(s, Inches(6.8), Inches(1.65), Inches(5.9), Inches(2.6),
    "Quality & Security Gaps", [
        "  Security reviews often skipped under deadline pressure",
        "  Test coverage averages only 40-60% without automation",
        "  Requirements drift causes 30% rework in later phases",
        "  No traceability from requirement to deployed code",
        "  Code review bottlenecks slow the entire pipeline",
    ], RED_C)

_card(s, Inches(0.5), Inches(4.55), Inches(5.9), Inches(2.6),
    "Organisational Challenges", [
        "  Small teams cannot afford full-discipline SDLC",
        "  Fragmented tools: Jira + Confluence + GitHub + Slack",
        "  No single source of truth across the lifecycle",
        "  Context switching between 5+ tools per day",
        "  Onboarding new members takes 2-4 weeks",
    ], PURPLE)

_card(s, Inches(6.8), Inches(4.55), Inches(5.9), Inches(2.6),
    "Existing AI Limitations", [
        "  Current AI tools are single-phase (e.g., Copilot = code only)",
        "  No AI solution covers full SDLC end-to-end",
        "  No integration with project management (Jira/Linear)",
        "  Generated code lacks tests, docs, security checks",
        "  No human-in-the-loop for quality control",
    ], CYAN)


# ── SLIDE 5: Need of the Project ────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Need of the Project", "The business case for DevPilot", "03")

_bullets_rich(s, [
    (">>", "Eliminate Manual Bottlenecks",
     "Automate requirements >> stories >> design >> code >> tests >> security >> deployment in a single flow"),
    (">>", "End-to-End Traceability",
     "Every requirement links to stories, code files, test cases, and deployment records — auditable and compliant"),
    (">>", "Democratise Enterprise SDLC",
     "Enable solo developers and small teams to follow rigorous SDLC practices at zero marginal cost"),
    (">>", "10x Faster Delivery",
     "Parallel AI agents cut cycle time from weeks to hours — with configurable quality thresholds"),
    (">>", "Security & Quality by Default",
     "OWASP Top-10 scanning, automated test generation, and code review baked into every run"),
    (">>", "Jira as Single Source of Truth",
     "Real-time bidirectional sync with Jira — Epics, Stories, Tasks, Bugs, all managed automatically"),
])

# ── SLIDE 6: Expected Impact ─────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Expected Impact & Benefits", "Quantifiable improvements across the development lifecycle", "04")

# Stats row
_stat_box(s, Inches(0.5), Inches(1.6), "10x", "Faster Delivery", CYAN)
_stat_box(s, Inches(3.4), Inches(1.6), "95%", "Doc Coverage", GREEN)
_stat_box(s, Inches(6.3), Inches(1.6), "80%+", "Test Coverage", PURPLE)
_stat_box(s, Inches(9.2), Inches(1.6), "100%", "Traceability", ORANGE)

_card(s, Inches(0.5), Inches(3.4), Inches(5.9), Inches(3.7),
    "For Development Teams", [
        "  Fully automated artefact generation for every phase",
        "  Consistent coding standards across all projects",
        "  Immediate security vulnerability detection",
        "  Interactive review with Human-in-the-Loop gates",
        "  Multi-language support: Python, JS, Java, Go, etc.",
        "  Live code preview with sandboxed execution",
    ], GREEN)

_card(s, Inches(6.8), Inches(3.4), Inches(5.9), Inches(3.7),
    "For Project Management", [
        "  Auto-creation of Jira Epics, Stories, Tasks, Bugs",
        "  Real-time dashboard with agent status tracking",
        "  Sprint-ready backlog with story points",
        "  Phase-gate approvals via HITL controls",
        "  Audit trail of every AI-generated artefact",
        "  Export-ready documentation (Markdown/PDF)",
    ], ORANGE)


# ── SLIDE 7: Domain Description ──────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Domain Description", "AI-Driven Software Engineering Automation", "05")

_card(s, Inches(0.5), Inches(1.65), Inches(3.9), Inches(5.3),
    "Primary Domain", [
        "Artificial Intelligence applied to",
        "Software Engineering Automation.",
        "",
        "DevPilot sits at the intersection of:",
        "  Multi-Agent Systems (MAS)",
        "  Large Language Models (LLMs)",
        "  Project Management (Jira/Agile)",
        "  DevOps & CI/CD Automation",
        "  Software Quality Assurance",
    ], CYAN)

_card(s, Inches(4.7), Inches(1.65), Inches(3.9), Inches(2.5),
    "Research Foundations", [
        "  Iterative agentic workflows (SRS >> HLD >> Code)",
        "  A2A protocol for agent discovery",
        "  Knowledge graphs for code understanding",
        "  LLM-driven regression test generation",
    ], PURPLE)

_card(s, Inches(4.7), Inches(4.45), Inches(3.9), Inches(2.5),
    "Industry Alignment", [
        "  Agile / Scrum methodology",
        "  Shift-Left Testing paradigm",
        "  Infrastructure as Code (IaC)",
        "  DevSecOps best practices",
    ], GREEN)

_card(s, Inches(8.9), Inches(1.65), Inches(3.9), Inches(5.3),
    "Key Academic Concepts", [
        "  Autonomous agent collaboration",
        "  with structured communication",
        "",
        "  Iterative refinement loops:",
        "  Draft >> Review >> Critique >> Refine",
        "",
        "  State-driven workflow graphs",
        "  (LangGraph conditional routing)",
        "",
        "  Human-in-the-Loop (HITL)",
        "  approval gates at each phase",
        "",
        "  Tool-augmented LLM agents",
    ], ORANGE)


# ── SLIDE 8: Section Divider — Modules ──────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_section_divider(s, 4, "Modules Identified", "9 core modules powering the DevPilot platform")


# ── SLIDE 9: Module Overview ────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Module Overview — 9 Core Modules", "", "06")

modules = [
    ("M1", "Multi-Agent Orchestration Engine", "Supervisor, Message Bus, Workflow Engine, Task Queue", CYAN),
    ("M2", "Specialised AI Agents (x8)", "BA, Architect, Developer, Code Review, QA, Security, DevOps, Validator", PURPLE),
    ("M3", "Jira Integration Layer", "MCP-Atlassian, REST API v3, bidirectional sync, webhook handlers", ORANGE),
    ("M4", "Code Execution & Preview", "Docker sandbox, Piston API, live HTML/JS Preview, ES module transform", GREEN),
    ("M5", "LLM Gateway", "Gemini, Groq (Llama), OpenAI — multi-model routing with fallback", PINK),
    ("M6", "Artefact Generator", "Auto-generated Markdown for every SDLC phase — downloadable & versioned", TEAL),
    ("M7", "Database & State Layer", "SQLAlchemy ORM, Alembic migrations, Redis cache, FAISS vector store", YELLOW),
    ("M8", "React Dashboard UI", "Next.js 14 + Tailwind — workflow tracker, code editor, live preview", CYAN),
    ("M9", "Validator Agent", "Duplicate detection (hashing), format validation, workflow sequencing", RED_C),
]
for i, (code, title, desc, color) in enumerate(modules):
    y = Inches(1.5) + Inches(i * 0.63)
    # Module badge
    _rect(s, Inches(0.5), y, Inches(0.7), Inches(0.5), color)
    _txt(s, code, Inches(0.5), y + Inches(0.06), Inches(0.7), Inches(0.4), Pt(13), BG, True, PP_ALIGN.CENTER)
    # Title
    _txt(s, title, Inches(1.4), y + Inches(0.02), Inches(3.8), Inches(0.5), Pt(15), WHITE, True)
    # Desc
    _txt(s, desc, Inches(5.5), y + Inches(0.05), Inches(7.5), Inches(0.45), Pt(12), MUTED)


# ── SLIDE 10: Agent Details ─────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Module Deep-Dive — AI Agent Specifications", "Each agent has a persona, tools, inputs/outputs, and iterative refinement loops", "07")

_card(s, Inches(0.3), Inches(1.65), Inches(3.1), Inches(2.5),
    "Business Analyst", [
        ">> Elicit requirements from NL input",
        ">> Generate user stories (JSON)",
        ">> Acceptance criteria + MoSCoW",
        ">> Output: SRS, prioritised backlog",
    ], CYAN)

_card(s, Inches(3.55), Inches(1.65), Inches(3.1), Inches(2.5),
    "Architect Agent", [
        ">> High-Level Design (HLD) creation",
        ">> Tech stack selection & rationale",
        ">> Database schema (SQL/ERD)",
        ">> API contract specs (OpenAPI)",
    ], PURPLE)

_card(s, Inches(6.8), Inches(1.65), Inches(3.1), Inches(2.5),
    "Developer Agent", [
        ">> Production-ready code generation",
        ">> Multi-file project structure",
        ">> Design pattern implementation",
        ">> Supports 10+ languages/frameworks",
    ], GREEN)

_card(s, Inches(10.05), Inches(1.65), Inches(3.0), Inches(2.5),
    "Code Review Agent", [
        ">> Best practices analysis",
        ">> Bug & anti-pattern detection",
        ">> Improvement suggestions",
        ">> Standards compliance checks",
    ], ORANGE)

_card(s, Inches(0.3), Inches(4.45), Inches(3.1), Inches(2.5),
    "QA Agent", [
        ">> Test case generation (unit/E2E)",
        ">> Regression test automation",
        ">> Coverage analysis & edge cases",
        ">> Iterative review loop (3 cycles)",
    ], TEAL)

_card(s, Inches(3.55), Inches(4.45), Inches(3.1), Inches(2.5),
    "Security Agent", [
        ">> OWASP Top-10 vulnerability scan",
        ">> SAST/DAST analysis simulation",
        ">> Dependency CVE auditing",
        ">> Threat model generation",
    ], RED_C)

_card(s, Inches(6.8), Inches(4.45), Inches(3.1), Inches(2.5),
    "DevOps Agent", [
        ">> Dockerfile & docker-compose",
        ">> CI/CD pipeline generation",
        ">> Infrastructure as Code (IaC)",
        ">> Deployment strategy planning",
    ], PINK)

_card(s, Inches(10.05), Inches(4.45), Inches(3.0), Inches(2.5),
    "Validator Agent", [
        ">> Content hashing (anti-duplicate)",
        ">> Required field completeness",
        ">> Format validation per phase",
        ">> Workflow sequencing checks",
    ], YELLOW)


# ── SLIDE 11: System Architecture — High Level ──────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "System Architecture — High-Level Overview", "Five-layer architecture with agent collaboration fabric", "08")

layers = [
    ("INTERFACE LAYER", "React Dashboard  |  Streamlit UI  |  REST API  |  WebSocket  |  Slack Bot", CYAN),
    ("API GATEWAY", "FastAPI + Uvicorn  |  Auth / RBAC  |  Rate Limiting  |  Request Validation", PURPLE),
    ("ORCHESTRATION LAYER", "Supervisor Agent  |  Agent Registry  |  Message Router  |  Workflow Engine  |  Task Queue", GREEN),
    ("AGENT FABRIC", "BA  |  Architect  |  Developer  |  Code Review  |  QA  |  Security  |  DevOps  |  Validator", ORANGE),
    ("SHARED SERVICES", "Context Manager  |  Artefact Store  |  Sandbox Runner  |  Preview Generator  |  LLM Gateway", PINK),
    ("DATA & INFRASTRUCTURE", "PostgreSQL  |  Redis Cache  |  FAISS Vectors  |  File System  |  Docker Engine", RED_C),
]
for i, (layer, components, color) in enumerate(layers):
    y = Inches(1.5) + Inches(i * 0.92)
    bar = _rect(s, Inches(0.5), y, Inches(12.3), Inches(0.8), color)
    _txt(s, f"{layer}:   {components}", Inches(0.7), y + Inches(0.15), Inches(11.9), Inches(0.55), Pt(14), BG, True, PP_ALIGN.LEFT)

# Down arrows between layers
for i in range(5):
    y = Inches(1.5) + Inches(i * 0.92) + Inches(0.82)
    _txt(s, "V", Inches(6.2), y - Inches(0.05), Inches(1), Inches(0.25), Pt(14), MUTED, False, PP_ALIGN.CENTER)


# ── SLIDE 12: Detailed Architecture Diagram ─────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Detailed Component Architecture", "Inter-component communication and data flow", "09")

# ROW 1 — Interface
r1y = Inches(1.5)
_arch_node(s, "React UI\n(Next.js 14)", Inches(0.3), r1y, Inches(2.4), Inches(0.75), CYAN, BG, CYAN)
_arch_node(s, "Streamlit\nUI", Inches(2.9), r1y, Inches(1.8), Inches(0.75), CYAN, BG, CYAN)
_arch_node(s, "Jira Cloud\n(Atlassian)", Inches(5.0), r1y, Inches(2.0), Inches(0.75), ORANGE, BG, ORANGE)
_arch_node(s, "Slack Bot\nIntegration", Inches(7.2), r1y, Inches(2.0), Inches(0.75), ORANGE, BG, ORANGE)
_arch_node(s, "Postman /\nExternal API", Inches(9.4), r1y, Inches(2.0), Inches(0.75), ORANGE, BG, ORANGE)

# ROW 2 — API
r2y = Inches(2.65)
_arch_node(s, "FastAPI Gateway  |  REST + WebSocket  |  JWT Auth  |  CORS", Inches(0.3), r2y, Inches(12.3), Inches(0.65), PURPLE, BG, PURPLE)

# ROW 3 — Orchestration
r3y = Inches(3.7)
_arch_node(s, "Supervisor\nAgent", Inches(0.3), r3y, Inches(2.0), Inches(0.8), GREEN, BG, GREEN)
_arch_node(s, "Workflow\nEngine", Inches(2.5), r3y, Inches(2.0), Inches(0.8), GREEN, BG, GREEN)
_arch_node(s, "Agent\nRegistry", Inches(4.7), r3y, Inches(2.0), Inches(0.8), GREEN, BG, GREEN)
_arch_node(s, "Message Bus\n(Redis PubSub)", Inches(6.9), r3y, Inches(2.0), Inches(0.8), GREEN, BG, GREEN)
_arch_node(s, "Task\nQueue", Inches(9.1), r3y, Inches(2.0), Inches(0.8), GREEN, BG, GREEN)
_arch_node(s, "LLM\nGateway", Inches(11.3), r3y, Inches(1.3), Inches(0.8), GREEN, BG, GREEN)

# ROW 4 — Agents
r4y = Inches(4.9)
agents = ["BA", "Architect", "Developer", "CodeReview", "QA", "Security", "DevOps", "Validator"]
for ai, ag in enumerate(agents):
    x = Inches(0.3) + Inches(ai * 1.58)
    _arch_node(s, ag, x, r4y, Inches(1.45), Inches(0.65), BG_CARD2, WHITE, ORANGE)

# ROW 5 — Services
r5y = Inches(5.95)
_arch_node(s, "Sandbox\nRunner", Inches(0.3), r5y, Inches(2.0), Inches(0.75), BG_CARD2, WHITE, RED_C)
_arch_node(s, "Preview\nGenerator", Inches(2.5), r5y, Inches(2.0), Inches(0.75), BG_CARD2, WHITE, RED_C)
_arch_node(s, "Context\nManager", Inches(4.7), r5y, Inches(2.0), Inches(0.75), BG_CARD2, WHITE, RED_C)
_arch_node(s, "Artefact\nStore", Inches(6.9), r5y, Inches(2.0), Inches(0.75), BG_CARD2, WHITE, RED_C)
_arch_node(s, "PostgreSQL\n+ Redis", Inches(9.1), r5y, Inches(2.0), Inches(0.75), BG_CARD2, WHITE, RED_C)
_arch_node(s, "FAISS\nVectors", Inches(11.3), r5y, Inches(1.3), Inches(0.75), BG_CARD2, WHITE, RED_C)


# ── SLIDE 13: Agent Communication Protocol ─────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Agent Communication & Collaboration", "Structured message protocol with A2A-inspired discovery", "10")

_card(s, Inches(0.5), Inches(1.65), Inches(5.8), Inches(5.2),
    "Message Schema (JSON)", [
        '  "sender_id": "ba-agent-001"',
        '  "recipient_id": "architect-agent-001"',
        '  "type": "REQUEST | RESPONSE | HANDOFF"',
        '  "intent": "REVIEW_REQUEST | DELEGATION"',
        '  "payload": {',
        '      "task_id": "task_123"',
        '      "content": "...",',
        '      "artifacts": ["srs.md", "stories.json"]',
        '  }',
        '  "metadata": {',
        '      "priority": 1,  "retry_count": 0',
        '  }',
        "",
        "Communication Patterns:",
        "  1. Direct Request-Response",
        "  2. Broadcast (Pub-Sub Events)",
        "  3. Chain Handoff (BA >> Architect >> Dev)",
    ], CYAN)

_card(s, Inches(6.7), Inches(1.65), Inches(6.1), Inches(2.35),
    "Agent State Machine", [
        "IDLE >> WORKING >> REVIEWING >> COMPLETED",
        "",
        "Error Handling:",
        "WORKING <> BLOCKED / ERROR >> IDLE (retry)",
        "Human-in-the-Loop gates at REVIEWING state",
    ], PURPLE)

_card(s, Inches(6.7), Inches(4.3), Inches(6.1), Inches(2.55),
    "Agent Discovery (A2A-inspired)", [
        "Each agent publishes an 'Agent Card':",
        "  agent_id, agent_type, capabilities[]",
        "  input/output schemas",
        "  message_bus endpoint",
        "",
        "AgentDiscoveryService ranks best agents",
        "for each task type dynamically.",
    ], GREEN)


# ── SLIDE 14: Technology Stack ───────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Technology Stack", "Full-stack architecture with multi-model AI", "11")

_card(s, Inches(0.3), Inches(1.65), Inches(4.1), Inches(2.75),
    "Backend Core", [
        "Python 3.10+ — async-first design",
        "FastAPI — high-performance REST API",
        "Uvicorn — ASGI server",
        "SQLAlchemy 2.0 — async ORM",
        "Alembic — schema migrations",
        "Loguru — structured logging",
    ], CYAN)

_card(s, Inches(4.6), Inches(1.65), Inches(4.1), Inches(2.75),
    "AI & Orchestration", [
        "LangChain — LLM framework",
        "LangGraph — state-driven agent graphs",
        "Google Gemini — primary LLM",
        "Groq (Llama 3) — fast inference",
        "OpenAI GPT-4o — premium quality",
        "FAISS / ChromaDB — vector search",
    ], PURPLE)

_card(s, Inches(8.9), Inches(1.65), Inches(4.1), Inches(2.75),
    "Frontend", [
        "Next.js 14 — React framework",
        "TypeScript — type-safe frontend",
        "Tailwind CSS — utility-first styles",
        "Monaco Editor — code editing",
        "Streamlit — alternative Python UI",
        "WebSocket — real-time updates",
    ], GREEN)

_card(s, Inches(0.3), Inches(4.7), Inches(4.1), Inches(2.5),
    "Data Layer", [
        "PostgreSQL — relational DB (prod)",
        "SQLite — local development DB",
        "Redis — cache + pub/sub + state",
        "FAISS — embedding vector store",
        "File System — artefact storage",
    ], ORANGE)

_card(s, Inches(4.6), Inches(4.7), Inches(4.1), Inches(2.5),
    "Integrations", [
        "Jira REST API v3 — issue CRUD",
        "MCP-Atlassian — Jira/Confluence MCP",
        "Slack SDK — bot + notifications",
        "Piston API — multi-lang execution",
        "Docker SDK — sandboxed runtime",
    ], PINK)

_card(s, Inches(8.9), Inches(4.7), Inches(4.1), Inches(2.5),
    "Quality & DevOps", [
        "Pytest — async test framework",
        "Pytest-cov — coverage reporting",
        "Docker — containerisation",
        "OpenTelemetry — observability",
        "HTTPX — async HTTP client",
    ], TEAL)


# ── SLIDE 15: Jira SDLC Workflow ────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Jira-Centric SDLC Workflow", "7 automated phases — Jira as the single source of truth", "12")

_table_slide_data(s,
    ["Phase", "SDLC Stage", "Jira Type", "Agent", "Status Flow", "Key Output"],
    [
        ["1", "Requirements", "Epic", "BA Agent", "To Do >> Done", "SRS Document"],
        ["2", "User Stories", "Story", "BA Agent", "Backlog >> Done", "Stories + AC"],
        ["3", "Design", "Sub-task", "Architect", "To Do >> Done", "HLD + API Specs"],
        ["4", "Development", "Task", "Developer", "To Do >> Review", "Source Code"],
        ["5", "Testing", "Sub-task", "QA Agent", "To Do >> Pass/Fail", "Test Cases"],
        ["6", "Security", "Bug", "Security", "Open >> Resolved", "Vuln. Report"],
        ["7", "Deployment", "Task", "DevOps", "To Do >> Deployed", "IaC + CI/CD"],
    ],
    [Inches(0.9), Inches(1.8), Inches(1.5), Inches(1.6), Inches(2.6), Inches(2.2)],
    Inches(1.65)
)

# Bottom note
_txt(s, "Each phase triggers automatically on status transition  |  Validator Agent enforces sequencing  |  HITL approval gates at every phase",
     Inches(0.5), Inches(6.3), Inches(12), Inches(0.6), Pt(13), MUTED, False, PP_ALIGN.CENTER)


# ── SLIDE 16: Execution Engine Architecture ─────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Code Execution & Live Preview Engine", "Sandboxed execution with real-time browser preview", "13")

_card(s, Inches(0.3), Inches(1.65), Inches(6.2), Inches(5.2),
    "Execution Pipeline", [
        "1. Code files received from Developer Agent",
        "2. Language auto-detection (Python/JS/TS/Go/HTML)",
        "3. Execution strategy selection:",
        "   -- Docker container (primary — isolated & secure)",
        "   -- Piston API (fallback — 50+ languages)",
        "   -- Local subprocess (development only)",
        "",
        "4. For web projects (JS/TS/HTML):",
        "   -- Detect ES module syntax (import/export)",
        "   -- Transform to inline-compatible scripts",
        "   -- Bundle multiple files into single HTML",
        "   -- Inject error overlay for debugging",
        "",
        "5. Timeout enforcement (30s default)",
        "6. stdout/stderr capture + exit code",
        "7. Artefact collection (generated files)",
    ], CYAN)

_card(s, Inches(6.8), Inches(1.65), Inches(6.1), Inches(2.35),
    "Live Preview System", [
        "  iframe with srcdoc — no external server needed",
        "  Auto-inlines CSS <style> + JS <script>",
        "  ES module >> classic script transformation",
        "  Error overlay: catches + displays runtime errors",
        "  Common DOM elements pre-created (canvas, app)",
    ], GREEN)

_card(s, Inches(6.8), Inches(4.3), Inches(6.1), Inches(2.55),
    "Security & Isolation", [
        "  Docker containers with no network access",
        "  Resource limits: CPU, memory, timeout",
        "  Read-only file system mounting",
        "  Sandboxed iframe: allow-scripts only",
        "  No access to parent window or cookies",
        "  Automatic container cleanup after execution",
    ], RED_C)


# ── SLIDE 17: Data Flow Diagram ──────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "End-to-End Data Flow", "From natural language input to deployed, documented software", "14")

flow_steps = [
    ("User Input", "Natural language\nrequirements", CYAN),
    ("BA Agent", "SRS + User\nStories", PURPLE),
    ("Architect", "HLD + API\nSpecs + Schema", GREEN),
    ("Developer", "Source Code\n(multi-file)", ORANGE),
    ("QA + Security", "Tests + Vuln.\nReport", RED_C),
    ("DevOps", "IaC + CI/CD\nPipeline", PINK),
    ("Deployment", "Live App +\nDocumentation", TEAL),
]
for i, (title, desc, color) in enumerate(flow_steps):
    x = Inches(0.2) + Inches(i * 1.85)
    y = Inches(2.5)
    # Node
    _arch_node(s, f"{title}\n-----\n{desc}", x, y, Inches(1.7), Inches(1.6), BG_CARD2, WHITE, color)
    # Arrow
    if i < len(flow_steps) - 1:
        _txt(s, ">>>", x + Inches(1.72), y + Inches(0.5), Inches(0.3), Inches(0.4), Pt(20), color, True, PP_ALIGN.CENTER)

# Bottom labels
_txt(s, "Jira Sync --- Every artefact auto-pushed to Jira  |  Status transitions trigger next phase  |  HITL gates at each arrow",
     Inches(0.5), Inches(4.8), Inches(12.3), Inches(0.5), Pt(13), MUTED, False, PP_ALIGN.CENTER)

# Data stores
_arch_node(s, "Redis\nState", Inches(2.0), Inches(5.5), Inches(1.7), Inches(0.7), BG_CARD2, WHITE, CYAN)
_arch_node(s, "PostgreSQL\nPersistence", Inches(4.0), Inches(5.5), Inches(1.7), Inches(0.7), BG_CARD2, WHITE, PURPLE)
_arch_node(s, "FAISS\nVector Memory", Inches(6.0), Inches(5.5), Inches(1.7), Inches(0.7), BG_CARD2, WHITE, GREEN)
_arch_node(s, "File System\nArtefacts", Inches(8.0), Inches(5.5), Inches(1.7), Inches(0.7), BG_CARD2, WHITE, ORANGE)
_arch_node(s, "Jira Cloud\nIssue Store", Inches(10.0), Inches(5.5), Inches(1.7), Inches(0.7), BG_CARD2, WHITE, RED_C)


# ── SLIDE 18: Database Schema ───────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Database Design & State Management", "Multi-tier storage architecture", "15")

_table_slide_data(s,
    ["Storage", "Technology", "Purpose", "Data Stored"],
    [
        ["Relational", "PostgreSQL / SQLite", "Persistent structured data", "Projects, sessions, users, artefacts"],
        ["Cache", "Redis 7", "High-speed state + pub/sub", "Workflow state, message bus, sessions"],
        ["Vector Store", "FAISS / ChromaDB", "Semantic search & memory", "Embeddings, context history, RAG"],
        ["File System", "Local / Cloud", "Artefact storage", "Markdown docs, generated code"],
        ["External", "Jira Cloud", "Project management hub", "Epics, stories, tasks, bugs"],
    ],
    [Inches(1.5), Inches(2.5), Inches(3.0), Inches(5.3)],
    Inches(1.65)
)

_card(s, Inches(0.3), Inches(4.5), Inches(6.2), Inches(2.5),
    "Key Database Tables", [
        "projects (id, name, description, status, created_at)",
        "sdlc_sessions (task_id, project_id, phase, state_json)",
        "artefacts (id, phase, type, content, version, session_id)",
        "users (id, email, role, team_id, created_at)",
        "agent_logs (id, agent_type, task, result, duration_ms)",
    ], CYAN)

_card(s, Inches(6.8), Inches(4.5), Inches(6.1), Inches(2.5),
    "Migration & ORM", [
        "  SQLAlchemy 2.0 — async-first ORM",
        "  Alembic — version-controlled migrations",
        "  aiosqlite (dev) / asyncpg (prod)",
        "  Connection pooling for production",
        "  JSON columns for flexible state storage",
    ], PURPLE)


# ── SLIDE 19: API Endpoint Reference ────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "FastAPI Endpoint Reference", "RESTful API with WebSocket support", "16")

_table_slide_data(s,
    ["Method", "Endpoint", "Purpose", "Auth"],
    [
        ["POST", "/api/v1/sdlc/start", "Initialise new SDLC project", "API Key"],
        ["POST", "/api/v1/sdlc/user_stories", "Generate user stories from requirements", "API Key"],
        ["POST", "/api/v1/sdlc/progress_flow", "Advance workflow (HITL approve/feedback)", "API Key"],
        ["POST", "/api/v1/jira-workflow/start-workflow", "Start full Jira-centric SDLC", "JWT"],
        ["POST", "/api/v1/jira-workflow/push-stories", "Push generated stories to Jira", "JWT"],
        ["POST", "/api/v1/jira-workflow/run-code-preview", "Execute code + generate live preview", "JWT"],
        ["POST", "/api/v1/jira-workflow/validate", "Validate items before Jira push", "JWT"],
        ["GET",  "/api/v1/jira-workflow/status/{id}", "Get workflow execution status", "JWT"],
        ["WS",   "/ws/workflow/{session_id}", "Real-time workflow event stream", "Token"],
    ],
    [Inches(1.0), Inches(4.5), Inches(4.5), Inches(1.3)],
    Inches(1.55)
)

_txt(s, "All endpoints documented with OpenAPI/Swagger at /docs  |  Rate-limited  |  CORS configured for frontend origins",
     Inches(0.5), Inches(6.6), Inches(12), Inches(0.5), Pt(12), MUTED, False, PP_ALIGN.CENTER)


# ── SLIDE 20: Section Divider — Time Plan ───────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_section_divider(s, 8, "Time Plan for Project Execution", "16-week phased implementation roadmap")


# ── SLIDE 21: Time Plan Detail ──────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Implementation Roadmap — 16 Weeks", "Phased delivery with iterative milestones", "17")

plan = [
    ("Wk 1-2",  "Foundation & Infrastructure",       "LangGraph, FastAPI, Redis, DB models, Docker setup",             CYAN),
    ("Wk 3-4",  "Agent Orchestration Engine",         "BaseAgent, Supervisor, Message Bus, Workflow Engine, Registry",  PURPLE),
    ("Wk 5-6",  "Core Agent Development",             "BA, Architect, Developer, Code Review agents + tools",          GREEN),
    ("Wk 7-8",  "Quality & Security Agents",          "QA, Security, DevOps, Validator agents + refinement loops",     ORANGE),
    ("Wk 9-10", "Jira Integration Layer",             "MCP-Atlassian, REST API v3, bidirectional sync, fallbacks",     PINK),
    ("Wk 11-12","Execution Engine & Live Preview",    "Docker sandbox, Piston API, iframe preview, ES module handling", RED_C),
    ("Wk 13-14","React Dashboard UI",                 "Next.js 14, workflow tracker, code editor, Jira board view",    TEAL),
    ("Wk 15-16","Testing, Deployment & Documentation","Pytest suite, Docker deployment, CI/CD, user documentation",    YELLOW),
]
for i, (wk, phase, details, color) in enumerate(plan):
    y = Inches(1.5) + Inches(i * 0.7)
    _rect(s, Inches(0.4), y, Inches(1.5), Inches(0.55), color)
    _txt(s, wk, Inches(0.4), y + Inches(0.08), Inches(1.5), Inches(0.4), Pt(13), BG, True, PP_ALIGN.CENTER)
    _txt(s, phase, Inches(2.1), y + Inches(0.05), Inches(3.8), Inches(0.45), Pt(14), WHITE, True)
    _txt(s, details, Inches(6.1), y + Inches(0.08), Inches(6.8), Inches(0.45), Pt(12), MUTED)


# ── SLIDE 22: Gantt Chart ───────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Gantt Chart — Visual Timeline", "Parallel workstreams with milestones", "18")

# Week headers
for wk in range(1, 17):
    x = Inches(3.3) + Emu(int(Inches(9.5) * (wk - 1) / 16))
    _txt(s, str(wk), x, Inches(1.45), Inches(0.5), Inches(0.3), Pt(9), MUTED, False, PP_ALIGN.CENTER)
_line_h(s, Inches(3.3), Inches(1.75), Inches(9.5), MUTED, Pt(1))

gantt = [
    ("Foundation",         1, 2,  CYAN),
    ("Orchestration",      3, 2,  PURPLE),
    ("Core Agents",        5, 2,  GREEN),
    ("QA + Security",      7, 2,  ORANGE),
    ("Jira Integration",   9, 2,  PINK),
    ("Execution Engine",   11, 2, RED_C),
    ("React Dashboard",    13, 2, TEAL),
    ("Testing & Deploy",   15, 2, YELLOW),
]
for i, (label, start, dur, color) in enumerate(gantt):
    y = Inches(1.9) + Inches(i * 0.65)
    _txt(s, label, Inches(0.3), y + Inches(0.05), Inches(2.8), Inches(0.4), Pt(13), WHITE)
    bar_l = Inches(3.3) + Emu(int(Inches(9.5) * (start - 1) / 16))
    bar_w = Emu(int(Inches(9.5) * dur / 16))
    bar = _rect(s, bar_l, y + Inches(0.05), bar_w, Inches(0.42), color)
    _txt(s, f"Wk {start}-{start+dur-1}", bar_l, y + Inches(0.1), bar_w, Inches(0.35), Pt(10), BG, True, PP_ALIGN.CENTER)

# Milestones
_txt(s, "V MVP", Inches(3.3) + Emu(int(Inches(9.5) * 7 / 16)), Inches(7.0), Inches(1.5), Inches(0.3), Pt(11), CYAN, True)
_txt(s, "V Beta", Inches(3.3) + Emu(int(Inches(9.5) * 11 / 16)), Inches(7.0), Inches(1.5), Inches(0.3), Pt(11), GREEN, True)
_txt(s, "V Release", Inches(3.3) + Emu(int(Inches(9.5) * 15 / 16)), Inches(7.0), Inches(1.5), Inches(0.3), Pt(11), ORANGE, True)


# ── SLIDE 23: Project Highlights ────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Project Work Highlights", "Key innovations and engineering achievements", "19")

_card(s, Inches(0.3), Inches(1.65), Inches(4.1), Inches(2.5),
    "Multi-Agent Architecture", [
        "8 specialised AI agents collaborating",
        "via structured message protocol.",
        "Iterative refinement: Think >> Act >>",
        "Critique >> Refine with quality gates.",
        "A2A-inspired agent discovery.",
    ], CYAN, CYAN)

_card(s, Inches(4.6), Inches(1.65), Inches(4.1), Inches(2.5),
    "LangGraph State Machine", [
        "Dynamic conditional routing — not",
        "linear. Agents can escalate back to",
        "prior phases. SDLCState tracks all",
        "artefacts, messages, and decisions.",
        "Supports parallel agent execution.",
    ], PURPLE, PURPLE)

_card(s, Inches(8.9), Inches(1.65), Inches(4.1), Inches(2.5),
    "Jira Deep Integration", [
        "3-tier parent linking fallback:",
        "  1) parent >> 2) Epic Link >> 3) issueLink",
        "Real-time bidirectional sync.",
        "Auto-creates Epics, Stories, Tasks, Bugs.",
        "Sprint-ready backlog with story points.",
    ], ORANGE, ORANGE)

_card(s, Inches(0.3), Inches(4.45), Inches(4.1), Inches(2.5),
    "Universal Execution Engine", [
        "Docker-first sandbox for security.",
        "Piston API fallback: 50+ languages.",
        "ES module >> inline transformation.",
        "Live preview with error overlay.",
        "Timeout & resource enforcement.",
    ], GREEN, GREEN)

_card(s, Inches(4.6), Inches(4.45), Inches(4.1), Inches(2.5),
    "Security by Design", [
        "OWASP Top-10 automated scanning.",
        "Dependency CVE auditing.",
        "Sandboxed iframe preview (no XSS).",
        "Docker container isolation.",
        "JWT auth + RBAC for all endpoints.",
    ], RED_C, RED_C)

_card(s, Inches(8.9), Inches(4.45), Inches(4.1), Inches(2.5),
    "Modern React Dashboard", [
        "Next.js 14 with real-time updates.",
        "Inline code editor + live preview.",
        "Jira board view + workflow tracker.",
        "HITL controls: approve/feedback/edit.",
        "Responsive design + dark theme.",
    ], PINK, PINK)


# ── SLIDE 24: Future Scope ──────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6])
_title_slide(s, "Future Roadmap & Scalability", "Phase 2+ enhancements and enterprise features", "20")

_card(s, Inches(0.3), Inches(1.65), Inches(6.2), Inches(5.2),
    "Planned Enhancements", [
        "",
        ">> Multi-User Collaboration",
        "   OAuth2/SSO + RBAC + team-scoped projects",
        "",
        ">> Knowledge Graph (Neo4j)",
        "   'Chat with Codebase' — AST parsing, dependency",
        "   maps, legacy code understanding",
        "",
        ">> Slack Bot Integration",
        "   /devpilot commands, approval buttons, real-time",
        "   notifications, conversation threading",
        "",
        ">> CI/CD Pipeline Generation",
        "   GitHub Actions, Jenkins, GitLab CI auto-generation",
        "",
        ">> Cloud Deployment (Azure/AWS/GCP)",
        "   IaC with Terraform, container orchestration (K8s)",
    ], CYAN)

_card(s, Inches(6.8), Inches(1.65), Inches(6.1), Inches(2.35),
    "Scalability Architecture", [
        "  Horizontal scaling via container replicas",
        "  Redis cluster for distributed state",
        "  PostgreSQL read replicas for analytics",
        "  LLM load balancing across providers",
        "  Agent pool scaling based on demand",
    ], GREEN)

_card(s, Inches(6.8), Inches(4.3), Inches(6.1), Inches(2.55),
    "Research Directions", [
        "  Agent-to-Agent (A2A) Protocol standard",
        "  Self-improving agents via reinforcement",
        "  Cross-project knowledge transfer",
        "  Automated performance benchmarking",
        "  Real-time collaboration (multi-cursor)",
        "  Plugin marketplace for custom agents",
    ], PURPLE)


# ── SLIDE 25: Thank You ─────────────────────────────────────────
s = prs.slides.add_slide(prs.slide_layouts[6]); _bg(s)
# Decorative elements
_rect(s, 0, 0, SW, Inches(0.08), CYAN, False)
_rect(s, Inches(0.8), Inches(5.6), Inches(4), Inches(0.04), CYAN, False)
_rect(s, Inches(0.8), Inches(2.0), Inches(0.12), Inches(1.8), CYAN, False)

_txt(s, "Thank You", Inches(1.3), Inches(2.0), Inches(10), Inches(1.0), Pt(56), CYAN, True)
_txt(s, "DevPilot — Pilot Your Entire Software Lifecycle from Idea to Release", Inches(1.3), Inches(3.2), Inches(10), Inches(0.6), Pt(22), WHITE)
_txt(s, "Automating what was once impossible — making enterprise-grade SDLC\naccessible to every developer, team, and organisation.", Inches(1.3), Inches(4.0), Inches(10), Inches(0.8), Pt(16), SILVER)

_txt(s, "Questions & Discussion", Inches(1.3), Inches(5.7), Inches(4), Inches(0.5), Pt(20), CYAN, True)

# Right side summary stats
_rect(s, Inches(9.0), Inches(2.0), Inches(3.8), Inches(4.5), BG_CARD)
_txt(s, "Platform Summary", Inches(9.3), Inches(2.15), Inches(3.2), Inches(0.4), Pt(16), CYAN, True)
_line_h(s, Inches(9.3), Inches(2.55), Inches(3.2), CYAN, Pt(1))
summary_items = [
    ("8", "Specialised AI Agents"),
    ("7", "Automated SDLC Phases"),
    ("10+", "Programming Languages"),
    ("9", "Core System Modules"),
    ("25+", "API Endpoints"),
    ("3", "LLM Provider Support"),
    ("100%", "Artefact Traceability"),
]
for i, (val, label) in enumerate(summary_items):
    y = Inches(2.75) + Inches(i * 0.5)
    _txt(s, val, Inches(9.3), y, Inches(1.0), Inches(0.4), Pt(18), CYAN, True, PP_ALIGN.RIGHT)
    _txt(s, label, Inches(10.4), y + Inches(0.02), Inches(2.3), Inches(0.4), Pt(13), SILVER)


# ── SAVE ─────────────────────────────────────────────────────────
output = "DevPilot_Presentation_v2.pptx"
prs.save(output)
print(f"\n>>> Premium presentation saved: {output}  ({len(prs.slides)} slides)")
