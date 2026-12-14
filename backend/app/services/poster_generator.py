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
from app.models import Poster, PosterMode, PosterTemplate, Campaign, Question, QuestionStatus, QuestionType

logger = logging.getLogger(__name__)
settings = get_settings()


class PosterGenerator:
    """Generates posters from templates."""

    def __init__(self):
        self.settings = get_settings()
        self.template_dir = Path(self.settings.LATEX_TEMPLATE_DIR)
        self.output_dir = Path(self.settings.POSTER_OUTPUT_DIR)
        self.qr_dir = Path(self.settings.POSTER_QR_DIR)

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
        qr_code_path: Optional[str] = None,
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
                "puzzle_type": q.question_type.value if q.question_type else "question",
                "puzzle_preview": self._generate_puzzle_preview_latex(q),
            })

        # Get web-sourced background image
        background_image_url = None
        background_attribution = None
        if poster.background_image_id:
            from app.services.web_image_service import WebImageService
            # Note: In production, would fetch from DB
            pass

        # QR code placement config
        qr_corner = poster.qr_corner or "bottom-right"
        qr_size_percent = poster.qr_size_percent or 15.0
        qr_margin_percent = poster.qr_margin_percent or 2.0
        qr_design = poster.qr_design or {}

        # Puzzle preview data
        puzzle_preview_data = None
        if poster.show_puzzle_preview and poster.puzzle_preview_data:
            puzzle_preview_data = poster.puzzle_preview_data

        # Escape all user-controlled content for LaTeX
        _settings = self.settings
        safe_description = self._escape_latex(campaign.description or "")
        safe_instructions = self._escape_latex(campaign.instructions or "")
        safe_footer = self._escape_latex(poster.footer_text or f"Organized by {_settings.INSTITUTION_NAME}")

        context = {
            "poster": poster,
            "campaign": campaign,
            "questions": formatted_questions,
            "qr_code_path": qr_code_path,
            "institution_name": _settings.INSTITUTION_NAME,
            "institution_logo": _settings.INSTITUTION_LOGO_URL,
            "color_palette": poster.color_palette or self._get_default_palette(),
            "typography": poster.typography or self._get_default_typography(),
            "footer_text": safe_footer,
            "print_size": poster.print_size.value,
            "custom_width": poster.custom_width_mm,
            "custom_height": poster.custom_height_mm,
            # New fields
            "qr_corner": qr_corner,
            "qr_size_percent": qr_size_percent,
            "qr_margin_percent": qr_margin_percent,
            "qr_design": qr_design,
            "background_image_url": background_image_url,
            "background_attribution": poster.background_attribution,
            "puzzle_preview_data": puzzle_preview_data,
            "show_puzzle_preview": poster.show_puzzle_preview,
            # Escaped content for LaTeX templates
            "safe_description": safe_description,
            "safe_instructions": safe_instructions,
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
                        self.settings.LATEX_COMPILER,
                        "-interaction=nonstopmode",
                        "-output-directory", str(self.output_dir),
                        str(latex_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=self.settings.LATEX_COMPILE_TIMEOUT,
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
        # Process character by character to avoid double-escaping
        # (e.g., replacing \ after & would turn \& into \textbackslash{}&)
        result = []
        for char in text:
            result.append(replacements.get(char, char))
        return "".join(result)

    def _generate_puzzle_preview_latex(self, question: Question) -> str:
        """Generate LaTeX preview for puzzle on poster."""
        if not question.question_type:
            return ""

        ptype = question.question_type

        if ptype == QuestionType.SUDOKU:
            return self._sudoku_preview_latex(question)
        elif ptype == QuestionType.MAGIC_SQUARE:
            return self._magic_square_preview_latex(question)
        elif ptype == QuestionType.KENKEN:
            return self._kenken_preview_latex(question)
        elif ptype == QuestionType.LOGIC_GRID:
            return self._logic_grid_preview_latex(question)
        elif ptype == QuestionType.NONOGRAM:
            return self._nonogram_preview_latex(question)
        elif ptype == QuestionType.MATH_RIDDLE:
            return self._math_riddle_preview_latex(question)
        else:
            # Generic fallback
            return f"\\textit{{{self._escape_latex(question.question_text[:100])}}}"

    def _sudoku_preview_latex(self, question: Question) -> str:
        """Generate mini Sudoku preview for poster."""
        grid = question.question_data.get("grid", [])
        if not grid:
            return ""

        size = len(grid)
        cell_size = "8pt"
        latex = r"\begin{tabular}{|" + "|c" * size + "|}" + "\\n"
        latex += r"\hline" + "\\n"

        for i, row in enumerate(grid):
            cells = []
            for j, val in enumerate(row):
                if val == 0:
                    cells.append(r"\cellcolor{gray!20}")
                else:
                    cells.append(str(val))
            latex += " & ".join(cells) + r" \\" + "\\n"
            latex += r"\hline" + "\\n"

        latex += r"\end{tabular}"
        theme = getattr(question, 'theme_adaptation', {}).get('theme', 'Theme')
        return f"""
\\begin{{center}}
\\small {theme} Sudoku Preview ({size}x{size})
\\vspace{{0.2cm}}
{latex}
\\end{{center}}
"""

    def _magic_square_preview_latex(self, question: Question) -> str:
        """Generate magic square preview."""
        grid = question.question_data.get("grid", [])
        if not grid:
            return ""

        size = len(grid)
        cell_size = "10pt"
        latex = r"\begin{tabular}{|" + "|c" * size + "|}" + "\\n"
        latex += r"\hline" + "\\n"

        for row in grid:
            cells = [str(val) if val != 0 else r"\cellcolor{gray!20}" for val in row]
            latex += " & ".join(cells) + r" \\" + "\\n"
            latex += r"\hline" + "\\n"

        latex += r"\end{tabular}"
        magic_constant = question.question_data.get("magic_constant", "?")
        return f"""
\\begin{{center}}
\\small Magic Square Preview (Sum = {magic_constant})
\\vspace{{0.2cm}}
{latex}
\\end{{center}}
"""

    def _kenken_preview_latex(self, question: Question) -> str:
        """Generate KenKen preview."""
        return r"\textit{KenKen puzzle preview - cages with arithmetic targets}"

    def _logic_grid_preview_latex(self, question: Question) -> str:
        """Generate Logic Grid preview."""
        categories = question.question_data.get("categories", [])
        return f"\\textit{{Logic Grid: {len(categories)} categories}}"

    def _nonogram_preview_latex(self, question: Question) -> str:
        """Generate Nonogram preview."""
        width = question.question_data.get("width", 0)
        height = question.question_data.get("height", 0)
        return f"\\textit{{Nonogram Preview ({width}x{height})}}"

    def _math_riddle_preview_latex(self, question: Question) -> str:
        """Generate Math Riddle preview."""
        text = question.question_text[:120]
        return f"\\textit{{{self._escape_latex(text)}}}"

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

\definecolor{primary}{HTML}{{ color_palette.primary }}
\definecolor{secondary}{HTML}{{ color_palette.secondary }}
\definecolor{accent}{HTML}{{ color_palette.accent }}

\geometry{margin=2cm}
\pagestyle{empty}

\begin{document}
\begin{center}
    {\fontsize{32}{38}\selectfont \textbf{\color{primary} {{ campaign.title }}}}

    \vspace{1cm}

    {\fontsize{16}{20}\selectfont \color{secondary} \textit{Theme: {{ campaign.theme }}}}

    \vspace{1.5cm}

    \begin{tcolorbox}[colback=light, colframe=primary, width=0.9\textwidth]
        {{ safe_description }}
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
        \includegraphics[width=8cm]{{ '{' + qr_code_path + '}' }}
        {% else %}
        \qrcode[height=8cm]{{ '{' + campaign.qr_url + '}' }}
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

\definecolor{primary}{HTML}{{ color_palette.primary }}
\definecolor{secondary}{HTML}{{ color_palette.secondary }}
\definecolor{accent}{HTML}{{ color_palette.accent }}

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
    {{ safe_instructions }}
\end{tcolorbox}

\vspace{1cm}

{% for q in questions %}
\begin{tcolorbox}[colback=white, colframe=secondary, width=\textwidth, boxrule=1pt]
    \textbf{Question {{ q.number }} ({{ q.marks }} marks) \hfill Difficulty: {{ q.difficulty }}/10 \\hfill Category: {{ q.category }}}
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
    \includegraphics[width=6cm]{{ '{' + qr_code_path + '}' }}
    {% else %}
    \qrcode[height=6cm]{{ '{' + campaign.qr_url + '}' }}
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
