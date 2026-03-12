"""
Generate a presentation-ready flowchart for the AI Metadata Generation workflow.
Output: workflow_flowchart.png
"""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# ── Colour palette ────────────────────────────────────────────────────────────
BG_COLOR       = "#F8F9FA"
INPUT_COLOR    = "#4A90D9"   # blue  – data input
NODE_COLOR     = "#2C3E50"   # dark  – processing nodes
OUTPUT_COLOR   = "#27AE60"   # green – final output
ARROW_COLOR    = "#7F8C8D"
TEXT_LIGHT     = "#FFFFFF"
TEXT_DARK      = "#2C3E50"
ACCENT_COLOR   = "#E67E22"   # orange – highlights
BORDER_COLOR   = "#BDC3C7"

fig, ax = plt.subplots(figsize=(14, 20))
fig.patch.set_facecolor(BG_COLOR)
ax.set_facecolor(BG_COLOR)
ax.set_xlim(0, 10)
ax.set_ylim(0, 22)
ax.axis('off')

# ── Helper: rounded rectangle box ────────────────────────────────────────────
def draw_box(ax, x, y, w, h, facecolor, label, sublabel=None,
             bullet_lines=None, radius=0.4, label_size=14, sub_size=11):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        linewidth=1.5, edgecolor=BORDER_COLOR,
        facecolor=facecolor, zorder=3
    )
    ax.add_patch(box)

    # Title
    ax.text(x, y + h / 2 - 0.38, label,
            ha='center', va='top', fontsize=label_size, fontweight='bold',
            color=TEXT_LIGHT, zorder=4)

    # Subtitle
    if sublabel:
        ax.text(x, y + h / 2 - 0.75, sublabel,
                ha='center', va='top', fontsize=9,
                color="#BDC3C7", style='italic', zorder=4)

    # Bullet points
    if bullet_lines:
        start_y = y + h / 2 - (1.05 if sublabel else 0.75)
        for i, line in enumerate(bullet_lines):
            ax.text(x - w / 2 + 0.3, start_y - i * 0.38, f"•  {line}",
                    ha='left', va='top', fontsize=9.5,
                    color=TEXT_LIGHT, zorder=4)

# ── Helper: arrow ─────────────────────────────────────────────────────────────
def draw_arrow(ax, x, y_start, y_end, label=""):
    ax.annotate("", xy=(x, y_end + 0.05),
                xytext=(x, y_start - 0.05),
                arrowprops=dict(arrowstyle="-|>", color=ARROW_COLOR,
                                lw=2, mutation_scale=20),
                zorder=2)
    if label:
        ax.text(x + 0.25, (y_start + y_end) / 2, label,
                ha='left', va='center', fontsize=9,
                color=ARROW_COLOR, style='italic')

# ── Helper: small badge ───────────────────────────────────────────────────────
def draw_badge(ax, x, y, text, color=ACCENT_COLOR):
    badge = FancyBboxPatch((x - 0.6, y - 0.2), 1.2, 0.4,
                           boxstyle="round,pad=0,rounding_size=0.15",
                           linewidth=0, facecolor=color, zorder=5)
    ax.add_patch(badge)
    ax.text(x, y, text, ha='center', va='center',
            fontsize=8, fontweight='bold', color=TEXT_LIGHT, zorder=6)

# ═══════════════════════════════════════════════════════════════════════════════
# Title
# ═══════════════════════════════════════════════════════════════════════════════
ax.text(5, 21.3, "AI Metadata Generation Workflow",
        ha='center', va='center', fontsize=20, fontweight='bold',
        color=TEXT_DARK)
ax.text(5, 20.85, "Databricks  ×  Azure OpenAI  ×  LangGraph",
        ha='center', va='center', fontsize=12,
        color="#7F8C8D", style='italic')

# Horizontal rule
ax.plot([0.5, 9.5], [20.55, 20.55], color=BORDER_COLOR, lw=1.2)

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK 1 – Input
# ═══════════════════════════════════════════════════════════════════════════════
draw_box(ax, x=5, y=19.2, w=7, h=1.4,
         facecolor=INPUT_COLOR,
         label="INPUT",
         sublabel="Unity Catalog Volume / DBFS",
         bullet_lines=["File path:  /Volumes/<catalog>/<schema>/<volume>/file.xlsx  |  .csv"])

draw_badge(ax, 1.5, 19.2, "Step 0")
draw_arrow(ax, 5, 18.5, 17.85, "table_file_path")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK 2 – read_table_node
# ═══════════════════════════════════════════════════════════════════════════════
draw_box(ax, x=5, y=16.8, w=7.5, h=2.0,
         facecolor=NODE_COLOR,
         label="read_table_node",
         sublabel="pandas file reader",
         bullet_lines=[
             "Read .csv  →  pd.read_csv()",
             "Read .xlsx  →  pd.read_excel(engine='openpyxl')",
             "Extract all column names",
             "Sample first 5 rows  (NaN → None)",
         ])

draw_badge(ax, 1.25, 16.8, "Step 1")
draw_arrow(ax, 5, 15.8, 15.15, "table_columns  +  sample_rows")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK 3 – generate_metadata_node
# ═══════════════════════════════════════════════════════════════════════════════
draw_box(ax, x=5, y=14.0, w=7.5, h=2.3,
         facecolor=NODE_COLOR,
         label="generate_metadata_node",
         sublabel="Azure OpenAI  ·  GPT-4 Turbo",
         bullet_lines=[
             "Render Jinja2 prompt with columns + sample rows",
             "Send SystemMessage (Lead Data Scientist persona)",
             "Send HumanMessage (table schema + actual data)",
             "Receive raw JSON string from LLM",
             "temperature=0  ·  max_tokens=4000",
         ])

draw_badge(ax, 1.25, 14.0, "Step 2")
draw_arrow(ax, 5, 12.85, 12.2, "raw_metadata  (JSON string)")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK 4 – format_result_node
# ═══════════════════════════════════════════════════════════════════════════════
draw_box(ax, x=5, y=11.1, w=7.5, h=2.2,
         facecolor=NODE_COLOR,
         label="format_result_node",
         sublabel="JSON cleaner & validator",
         bullet_lines=[
             "Strip markdown fences  (```json … ```)",
             "Parse with json.loads()",
             "Raise ValueError on invalid JSON",
             "Return structured Python dict",
         ])

draw_badge(ax, 1.25, 11.1, "Step 3")
draw_arrow(ax, 5, 10.0, 9.35, "final_metadata  (dict)")

# ═══════════════════════════════════════════════════════════════════════════════
# BLOCK 5 – Output
# ═══════════════════════════════════════════════════════════════════════════════
draw_box(ax, x=5, y=8.25, w=7.5, h=2.2,
         facecolor=OUTPUT_COLOR,
         label="OUTPUT  —  AI Metadata JSON",
         sublabel="LLM-friendly schema dictionary",
         bullet_lines=[
             "table_name          – inferred table identifier",
             "table_description   – one-sentence business summary",
             "columns[]           – per-column: data_type, description,",
             "                      synonyms (5-7), sample_values, faq (2-3 Qs)",
         ])

draw_badge(ax, 1.25, 8.25, "Output")

# ═══════════════════════════════════════════════════════════════════════════════
# Optional side-paths
# ═══════════════════════════════════════════════════════════════════════════════
# Save to Unity Catalog
uc_box = FancyBboxPatch((7.6, 6.9), 2.2, 0.9,
                        boxstyle="round,pad=0,rounding_size=0.2",
                        linewidth=1.2, edgecolor=ACCENT_COLOR,
                        facecolor="#FEF9F0", zorder=3)
ax.add_patch(uc_box)
ax.text(8.7, 7.35, "Save to\nUnity Catalog",
        ha='center', va='center', fontsize=9, color=ACCENT_COLOR,
        fontweight='bold', zorder=4)
ax.annotate("", xy=(7.65, 7.35), xytext=(6.75 + 0.5, 8.25 - 1.1 + 0.05),
            arrowprops=dict(arrowstyle="-|>", color=ACCENT_COLOR, lw=1.5,
                            connectionstyle="arc3,rad=-0.25"), zorder=2)
ax.text(7.1, 7.55, "optional", ha='center', fontsize=8,
        color=ACCENT_COLOR, style='italic')

# Validate
val_box = FancyBboxPatch((0.2, 6.9), 2.2, 0.9,
                         boxstyle="round,pad=0,rounding_size=0.2",
                         linewidth=1.2, edgecolor="#8E44AD",
                         facecolor="#F5EEF8", zorder=3)
ax.add_patch(val_box)
ax.text(1.3, 7.35, "validate_metadata()\nquality check",
        ha='center', va='center', fontsize=9, color="#8E44AD",
        fontweight='bold', zorder=4)
ax.annotate("", xy=(2.35, 7.35), xytext=(5 - 3.75 + 0.5, 8.25 - 1.1 + 0.05),
            arrowprops=dict(arrowstyle="-|>", color="#8E44AD", lw=1.5,
                            connectionstyle="arc3,rad=0.25"), zorder=2)
ax.text(2.85, 7.55, "optional", ha='center', fontsize=8,
        color="#8E44AD", style='italic')

# ═══════════════════════════════════════════════════════════════════════════════
# LangGraph banner
# ═══════════════════════════════════════════════════════════════════════════════
lg_box = FancyBboxPatch((0.4, 5.8), 9.2, 0.7,
                        boxstyle="round,pad=0,rounding_size=0.25",
                        linewidth=1.5, edgecolor="#2980B9",
                        facecolor="#EBF5FB", zorder=3)
ax.add_patch(lg_box)
ax.text(5, 6.15, "LangGraph StateGraph:  read_table  ->  generate_metadata  ->  format_result  ->  END",
        ha='center', va='center', fontsize=10, color="#1A5276",
        fontweight='bold', zorder=4)

# ═══════════════════════════════════════════════════════════════════════════════
# Legend
# ═══════════════════════════════════════════════════════════════════════════════
legend_items = [
    (INPUT_COLOR,  "Input / Data Source"),
    (NODE_COLOR,   "Processing Node"),
    (OUTPUT_COLOR, "Output"),
    (ACCENT_COLOR, "Optional Path"),
]
for i, (color, label) in enumerate(legend_items):
    bx = 1.0 + i * 2.3
    patch = FancyBboxPatch((bx, 4.9), 0.35, 0.35,
                           boxstyle="round,pad=0,rounding_size=0.08",
                           linewidth=0, facecolor=color, zorder=3)
    ax.add_patch(patch)
    ax.text(bx + 0.5, 5.075, label,
            ha='left', va='center', fontsize=9, color=TEXT_DARK, zorder=4)

ax.plot([0.5, 9.5], [4.7, 4.7], color=BORDER_COLOR, lw=0.8)
ax.text(5, 4.4, "Supports single-file & batch processing  ·  input: .csv / .xlsx",
        ha='center', va='center', fontsize=9, color="#95A5A6", style='italic')

# ═══════════════════════════════════════════════════════════════════════════════
# Save
# ═══════════════════════════════════════════════════════════════════════════════
plt.tight_layout()
plt.savefig("workflow_flowchart.png", dpi=180, bbox_inches='tight',
            facecolor=BG_COLOR)
print("✅  Saved: workflow_flowchart.png")
plt.show()
