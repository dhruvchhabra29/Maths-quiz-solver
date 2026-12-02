"""
ThemeMath Backend - Poster Generator Service
Generates posters in PDF, PNG, and LaTeX formats.
"""
import os
import logging
import subprocess
import tempfile
from typing import Optional, Dict, Any, List
from uuid import UUID
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from app.core.config import get_settings
from app.models import Poster, PosterMode, PosterTemplate, Campaign, Question, QuestionStatus

logger = logging.getLogger(__name__)
settings = get_settings()


class PosterGenerator:
    """Generates posters from templates."""

    def __init__(self):
        self.template_dir = Path(settings.LATEX_TEMPLATE_DIR)
        self.output_dir = Path(settings.POSTER_OUTPUT_DIR)
        self.qr_dir = Path(settings.POSTER_QR_DIR)

        # Create directories
        self.template_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.qr_dir.mkdir(parents=True, exist_ok=True)

        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(['tex', 'latex']),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def generate_poster(
        self,
        poster: Poster,
        campaign: Campaign,
        questions: List[Question],
        qr_code_path: Optional[str] = None,
    ) -> Dict[str, str]:
        """Generate poster in all formats."""
        results = {}

        # Prepare template context
        context = self._build_context(poster, campaign, questions, qr_code_path)

        # Generate LaTeX source
        latex_source = self._render_latex(poster, context)
        results["latex"] = latex_source

        # Save LaTeX source
        latex_path = self.output_dir / f"poster_{poster.id}.tex"
        latex_path.write_text(latex_source, encoding="utf-8")
        results["latex_path"] = str(latex_path)

        # Compile to PDF
        pdf_path = self._compile_latex_to_pdf(latex_path)
        if pdf_path:
            results["pdf_path"] = str(pdf_path)

        # Generate PNG from PDF
        png_path = self._pdf_to_png(pdf_path) if pdf_path else None
        if png_path:
            results["png_path"] = str(png_path)

        return results

    def _build_context(
        self,
        poster: Poster,
        campaign: Campaign,
        questions: List[Question],
        qr_code_path: Optional[str],
    ) -> Dict[str, Any]:
        """Build template context."""
        # Filter questions based on poster mode
        if poster.mode == PosterMode.CHALLENGE:
            # Show subset of questions for challenge poster
            display_questions = questions[:min(3, len(questions))]
        else:
            # Show all approved questions for full puzzle sheet
            display_questions = questions

        # Format questions for LaTeX
        formatted_questions = []
        for i, q in enumerate(display_questions, 1):
            formatted_questions.append({
                "number": i,
                "text": self._escape_latex(q.question_text),
                "marks": q.marks,
                "difficulty": q.difficulty,
                "category": q.category,
            })

        context = {
            "poster": poster,
            "campaign": campaign,
            "questions": formatted_questions,
            "qr_code_path": qr_code_path,
            "institution_name": settings.INSTITUTION_NAME,
            "institution_logo": settings.INSTITUTION_LOGO_URL,
            "color_palette": poster.color_palette or self._get_default_palette(),
            "typography": poster.typography or self._get_default_typography(),
            "footer_text": poster.footer_text or f"Organized by {settings.INSTITUTION_NAME}",
            "print_size": poster.print_size.value,
            "custom_width": poster.custom_width_mm,
            "custom_height": poster.custom_height_mm,
        }

        return context

    def _render_latex(self, poster: Poster, context: Dict[str, Any]) -> str:
        """Render LaTeX template."""
        # Use custom template if provided, otherwise use default
        if poster.template_id and poster.template:
            template_str = poster.template.latex_template
            template = self.jinja_env.from_string(template_str)
        else:
            # Use default template based on mode
            template_name = f"poster_{poster.mode.value}.tex"
            try:
                template = self.jinja_env.get_template(template_name)
            except Exception:
                # Fallback to built-in template
                template = self.jinja_env.from_string(self._get_builtin_template(poster.mode))

        return template.render(**context)

    def _compile_latex_to_pdf(self, latex_path: Path) -> Optional[Path]:
        """Compile LaTeX to PDF using pdflatex."""
        pdf_path = latex_path.with_suffix(".pdf")

        try:
            # Run pdflatex twice for proper references
            for _ in range(2):
                result = subprocess.run(
                    [
                        settings.LATEX_COMPILER,
                        "-interaction=nonstopmode",
                        "-output-directory", str(self.output_dir),
                        str(latex_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=settings.LATEX_COMPILE_TIMEOUT,
                )

                if result.returncode != 0:
                    logger.error(f"LaTeX compilation failed: {result.stderr}")
                    return None

            if pdf_path.exists():
                return pdf_path

        except subprocess.TimeoutExpired:
            logger.error("LaTeX compilation timed out")
        except Exception as e:
            logger.error(f"LaTeX compilation error: {e}")

        return None

    def _pdf_to_png(self, pdf_path: Path) -> Optional[Path]:
        """Convert PDF to PNG using pdftoppm or similar."""
        png_path = pdf_path.with_suffix(".png")

        try:
            # Try pdftoppm (from poppler-utils)
            result = subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-singlefile",
                    "-r", "300",
                    str(pdf_path),
                    str(pdf_path.with_suffix("")),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0 and png_path.exists():
                return png_path

            # Fallback: try convert (ImageMagick)
            result = subprocess.run(
                [
                    "convert",
                    "-density", "300",
                    "-quality", "90",
                    str(pdf_path),
                    str(png_path),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0 and png_path.exists():
                return png_path

        except Exception as e:
            logger.error(f"PDF to PNG conversion error: {e}")

        return None

    def _escape_latex(self, text: str) -> str:
        """Escape special LaTeX characters."""
        replacements = {
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}",
            "\\": r"\textbackslash{}",
        }
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        return text

    def _get_default_palette(self) -> Dict[str, str]:
        """Get default color palette."""
        return {
            "primary": "#1e3a8a",
            "secondary": "#3b82f6",
            "accent": "#f59e0b",
            "background": "#ffffff",
            "text": "#1f2937",
            "light": "#f3f4f6",
        }

    def _get_default_typography(self) -> Dict[str, Any]:
        """Get default typography settings."""
        return {
            "title_font": "\\fontsize{28}{34}\\selectfont",
            "heading_font": "\\fontsize{18}{22}\\selectfont",
            "body_font": "\\fontsize{12}{16}\\selectfont",
            "question_font": "\\fontsize{11}{15}\\selectfont",
        }

    def _get_builtin_template(self, mode: PosterMode) -> str:
        """Get built-in LaTeX template."""
        if mode == PosterMode.CHALLENGE:
            return r"""
\documentclass[a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{geometry}
\usepackage{xcolor}
\usepackage{graphicx}
\usepackage{amsmath,amssymb}
\usepackage{tcolorbox}
\usepackage{multicol}
\usepackage{qrcode}

\definecolor{primary}{HTML}{{{ color_palette.primary[1:] }}}
\definecolor{secondary}{HTML}{{{ color_palette.secondary[1:] }}}
\definecolor{accent}{HTML}{{{ color_palette.accent[1:] }}}

\geometry{margin=2cm}
\pagestyle{empty}

\begin{document}
\begin{center}
    {\fontsize{32}{38}\selectfont \textbf{\color{primary} {{ campaign.title }}}}

    \vspace{1cm}

    {\fontsize{16}{20}\selectfont \color{secondary} \textit{Theme: {{ campaign.theme }}}}

    \vspace{1.5cm}

    \begin{tcolorbox}[colback=light, colframe=primary, width=0.9\textwidth]
        {{ campaign.description | safe }}
    \end{tcolorbox}

    \vspace{1cm}

    {% for q in questions %}
    \begin{tcolorbox}[colback=white, colframe=secondary, width=0.9\textwidth, boxrule=1pt]
        \textbf{Question {{ q.number }} ({{ q.marks }} marks) \hfill Difficulty: {{ q.difficulty }}/10}\\
        \vspace{0.3cm}
        {{ q.text }}
    \end{tcolorbox}
    \vspace{0.5cm}
    {% endfor %}

    \vspace{1.5cm}

    \begin{minipage}{0.45\textwidth}
        \textbf{How to Participate:}
        \begin{enumerate}
            \item Scan the QR code
            \item Verify your institutional email
            \item Solve the questions
            \item Submit your answers
        \end{enumerate}
    \end{minipage}
    \hfill
    \begin{minipage}{0.45\textwidth}
        \centering
        {% if qr_code_path %}
        \includegraphics[width=8cm]{{{{ qr_code_path }}}}
        {% else %}
        \qrcode[height=8cm]{{{{ campaign.qr_url }}}}
        {% endif %}
        \vspace{0.5cm}
        \small Scan to Participate
    \end{minipage}

    \vspace{2cm}

    \rule{0.8\textwidth}{0.5pt}
    \vspace{0.5cm}
    {\small \color{gray} {{ footer_text }}}
\end{center}
\end{document}
"""
        else:
            return r"""
\documentclass[a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{geometry}
\usepackage{xcolor}
\usepackage{graphicx}
\usepackage{amsmath,amssymb}
\usepackage{tcolorbox}
\usepackage{multicol}
\usepackage{qrcode}

\definecolor{primary}{HTML}{{{ color_palette.primary[1:] }}}
\definecolor{secondary}{HTML}{{{ color_palette.secondary[1:] }}}
\definecolor{accent}{HTML}{{{ color_palette.accent[1:] }}}

\geometry{margin=2cm}
\pagestyle{empty}

\begin{document}
\begin{center}
    {\fontsize{28}{34}\selectfont \textbf{\color{primary} {{ campaign.title }}}}

    \vspace{0.5cm}

    {\fontsize{14}{18}\selectfont \color{secondary} \textit{Theme: {{ campaign.theme }}}}

    \vspace{1cm}
\end{center}

\begin{tcolorbox}[colback=light, colframe=primary, width=\textwidth]
    {{ campaign.instructions | safe }}
\end{tcolorbox}

\vspace{1cm}

{% for q in questions %}
\begin{tcolorbox}[colback=white, colframe=secondary, width=\textwidth, boxrule=1pt]
    \textbf{Question {{ q.number }} ({{ q.marks }} marks) \hfill Difficulty: {{ q.difficulty }}/10 \hfill Category: {{ q.category }}}
    \vspace{0.3cm}
    {{ q.text }}
    \vspace{1cm}
    \hrule
    \vspace{0.5cm}
    \textit{Answer: \hspace{5cm}}
\end{tcolorbox}
\vspace{0.5cm}
{% endfor %}

\vspace{1cm}

\begin{center}
    \textbf{Submission QR Code:}
    \vspace{0.5cm}
    {% if qr_code_path %}
    \includegraphics[width=6cm]{{{{ qr_code_path }}}}
    {% else %}
    \qrcode[height=6cm]{{{{ campaign.qr_url }}}}
    {% endif %}
</center>

\vspace{1cm}

\rule{\textwidth}{0.5pt}
\vspace{0.5cm}
\begin{center}
    {\small \color{gray} {{ footer_text }}}
\end{center}
\end{document}
"""


def create_default_templates(template_dir: Path):
    """Create default LaTeX templates."""
    template_dir.mkdir(parents=True, exist_ok=True)

    generator = PosterGenerator()

    # Challenge poster template
    challenge_template = template_dir / "poster_challenge.tex"
    challenge_template.write_text(generator._get_builtin_template(PosterMode.CHALLENGE), encoding="utf-8")

    # Full puzzle sheet template
    puzzle_template = template_dir / "poster_full_puzzle_sheet.tex"
    puzzle_template.write_text(generator._get_builtin_template(PosterMode.FULL_PUZZLE_SHEET), encoding="utf-8")