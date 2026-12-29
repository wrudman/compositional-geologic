"""Shared spacing for the two surveys' right-hand panel headings."""

SIDE_PANEL_CSS = """
<style>
/* Keep the initial workspace compact, while allowing results to grow normally. */
.block-container {
    padding-top: 4rem !important;
    padding-bottom: 1rem !important;
}
div[data-testid="stVerticalBlock"] { gap: 0.5rem; }
/* Style-only elements and invisible script frames must not create blank rows. */
div[data-testid="stElementContainer"]:has(> div[data-testid="stMarkdown"] style):not(:has(p, section)),
div.element-container:has(> div[data-testid="stMarkdown"] style):not(:has(p, section)),
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
div.element-container:has(iframe[height="0"]) {
    display: none;
}
div[data-testid="stForm"]:has(#survey-answer-style-anchor) [data-testid="stWidgetLabel"] p,
div[data-testid="stForm"]:has(#survey-answer-style-anchor) .stTextArea label p,
div[data-testid="stForm"]:has(#survey-answer-style-anchor) .stRadio > label p {
    font-size: 1rem !important;
}
div[data-testid="stAlert"][data-baseweb="notification"]:has(svg[aria-label="info"]),
div[data-testid="stAlert"]:has([data-testid="stNotificationContentInfo"]) {
    background: #eff6ff;
    color: #1e3a5f;
}
.survey-side-heading {
    margin: 0 !important;
    padding: 12px 0 6px;
    line-height: 1.35 !important;
}
.survey-side-heading[data-section="Help"] { padding-top: 0; }
div[data-testid="stElementContainer"]:has(> div[data-testid="stMarkdown"] #survey-answer-style-anchor) {
    display: none;
}
@media (max-width: 700px) {
    .block-container { padding-top: 4rem !important; }
}
</style>
"""


def question_paragraphs(text):
    """Group long edge definitions while preserving every locator and label."""
    import re
    sentences = text.strip().split(". ")
    definitions = [s for s in sentences if re.match(r"Let [ev][₀-₉0-9]+ be ", s)]
    if len(definitions) >= 4 and sentences[:len(definitions)] == definitions:
        rest = ". ".join(sentences[len(definitions):])
        if rest.startswith("Extend ") and "Which is longest" in rest:
            vertices = [s for s in definitions if s.startswith("Let v")]
            edges = [s for s in definitions if s.startswith("Let e")]
            groups = []
            if vertices:
                # Only rename auxiliary vertices for edge-extension comparisons.
                # Edge and answer labels keep their existing identities.
                if rest.startswith("Extend ") and "Which is longest" in rest:
                    labels = [sentence.split()[1] for sentence in vertices]
                    subscripts = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
                    mapping = {label: "v" + (str(i).translate(subscripts) if label[1] in "₀₁₂₃₄₅₆₇₈₉" else str(i))
                               for i, label in enumerate(labels, 1)}
                    def rename(sentence):
                        return re.sub(r"\bv[₀-₉0-9]+", lambda m: mapping.get(m[0], m[0]), sentence)
                    vertices = [rename(sentence) for sentence in vertices]
                    edges = [rename(sentence) for sentence in edges]
                    rest = rename(rest)
                groups.append(". ".join(vertices) + ".")
            edges = [re.sub(r"the edge of region ([A-Z]) that meets region ([A-Z])$",
                            r"the edge shared by regions \1 and \2", sentence)
                     for sentence in edges]
            if edges:
                groups.append(". ".join(edges) + ".")
            return groups + [rest]
    return [s.replace("\n", " ").strip() for s in re.split(r"\n\s*\n", text) if s.strip()]


def render_survey_header(caption, text, practice=False):
    """Identical header geometry above both surveys' work/Help row."""
    import html
    import re
    import streamlit as st
    left, _ = st.columns([8, 3], gap="small", vertical_alignment="top")
    with left:
        st.caption(caption)
        paragraphs = []
        for part in question_paragraphs(text):
            escaped = html.escape(part)
            if len(paragraphs) and re.search(r"(?:^Order |Which is (?:the )?longest)", part):
                escaped = re.sub(r"(Order .*|Which is (?:the )?longest.*)$", r"<strong>\1</strong>", escaped)
            paragraphs.append(escaped)
        content = "".join(
            f'<div style="margin:{"0" if i == 0 else "0.45rem"} 0 0 0;">{part}</div>'
            for i, part in enumerate(paragraphs)
        )
        if practice:
            st.markdown(
                f'<div style="font-size:18px; font-weight:600; line-height:1.35; '
                f'min-height:2.7em; margin:0.1rem 0 0.9rem 0;">{content}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<section aria-label="Question" style="background:#eff6ff; color:#1e3a5f; '
                'border:1px solid #bfdbfe; border-radius:8px; '
                'padding:0.6rem 0.85rem; margin:0.1rem 0 0.35rem 0;">'
                '<div style="font-size:1.125rem; font-weight:700; margin-bottom:0.25rem;">Question</div>'
                f'<div style="font-size:18px; font-weight:600; line-height:1.35;">{content}</div>'
                '</section>',
                unsafe_allow_html=True,
            )
