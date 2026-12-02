"""
ThemeMath Backend - LaTeX Renderer Service
Handles LaTeX compilation and PDF generation.
"""
import os
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LaTeXRenderer:
    """Renders LaTeX documents to PDF."""

    def __init__(self):
        self.compiler = settings.LATEX_COMPILER
        self.timeout = settings.LATEX_COMPILE_TIMEOUT
        self.output_dir = Path(settings.POSTER_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def compile_to_pdf(
        self,
        latex_source: str,
        output_filename: str,
        work_dir: Optional[Path] = None,
    ) -> Optional[Path]:
        """Compile LaTeX source to PDF."""
        work_dir = work_dir or self.output_dir
        work_dir.mkdir(parents=True, exist_ok=True)

        tex_path = work_dir / f"{output_filename}.tex"
        pdf_path = work_dir / f"{output_filename}.pdf"

        try:
            # Write LaTeX source
            tex_path.write_text(latex_source, encoding="utf-8")

            # Run pdflatex twice for proper references
            for pass_num in range(2):
                result = subprocess.run(
                    [
                        self.compiler,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        "-output-directory", str(work_dir),
                        str(tex_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )

                if result.returncode != 0:
                    logger.error(f"LaTeX compilation failed (pass {pass_num + 1}): {result.stderr}")
                    # Save log for debugging
                    log_path = work_dir / f"{output_filename}.log"
                    if log_path.exists():
                        logger.debug(f"LaTeX log: {log_path.read_text()}")
                    return None

            if pdf_path.exists():
                logger.info(f"PDF generated successfully: {pdf_path}")
                return pdf_path

        except subprocess.TimeoutExpired:
            logger.error(f"LaTeX compilation timed out after {self.timeout}s")
        except Exception as e:
            logger.error(f"LaTeX compilation error: {e}")

        return None

    def compile_from_template(
        self,
        template_name: str,
        context: Dict[str, Any],
        output_filename: str,
    ) -> Optional[Path]:
        """Compile a LaTeX template with context."""
        from jinja2 import Environment, FileSystemLoader, select_autoescape

        template_dir = Path(settings.LATEX_TEMPLATE_DIR)
        env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['tex', 'latex']),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        try:
            template = env.get_template(template_name)
            latex_source = template.render(**context)
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            return None

        return self.compile_to_pdf(latex_source, output_filename)

    def latex_to_png(
        self,
        pdf_path: Path,
        output_filename: str,
        dpi: int = 300,
    ) -> Optional[Path]:
        """Convert PDF to PNG."""
        png_path = self.output_dir / f"{output_filename}.png"

        try:
            # Try pdftoppm (poppler-utils)
            result = subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-singlefile",
                    "-r", str(dpi),
                    str(pdf_path),
                    str(self.output_dir / output_filename),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0 and png_path.exists():
                return png_path

            # Fallback: ImageMagick convert
            result = subprocess.run(
                [
                    "convert",
                    "-density", str(dpi),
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

    def validate_latex(self, latex_source: str) -> bool:
        """Validate LaTeX syntax by attempting compilation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            tex_path = tmp_path / "validate.tex"
            tex_path.write_text(latex_source, encoding="utf-8")

            try:
                result = subprocess.run(
                    [
                        self.compiler,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        "-draftmode",  # Faster, no PDF output
                        "-output-directory", str(tmpdir),
                        str(tex_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                return result.returncode == 0
            except Exception:
                return False

    def escape_latex(self, text: str) -> str:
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

    def format_math(self, expression: str, inline: bool = True) -> str:
        """Format mathematical expression for LaTeX."""
        if inline:
            return f"${expression}$"
        else:
            return f"\\[{expression}\\]"

    def create_question_latex(
        self,
        question_number: int,
        question_text: str,
        marks: int,
        difficulty: int,
        category: str,
        show_answer_space: bool = False,
    ) -> str:
        """Create LaTeX for a single question."""
        escaped_text = self.escape_latex(question_text)

        # Build the LaTeX string without f-string brace issues
        question_header = f"Question {question_number} ({{{marks}}} marks)"
        difficulty_str = f"Difficulty: {difficulty}/10"
        category_str = f"Category: {category}"

        latex = (
            r"\begin{tcolorbox}[colback=white, colframe=secondary, boxrule=1pt, width=\textwidth]"
            + "\n"
            + f"    \\textbf{{{question_header}}} \\hfill {difficulty_str} \\hfill {category_str}"
            + "\n"
            + r"    \vspace{0.3cm}"
            + "\n"
            + f"    {escaped_text}"
            + "\n"
        )

        if show_answer_space:
            latex += (
                r"    \vspace{1.5cm}"
                + "\n"
                + r"    \hrule"
                + "\n"
                + r"    \vspace{0.5cm}"
                + "\n"
                + r"    \textit{Answer: \hspace{5cm}}"
                + "\n"
            )

        latex += r"\end{tcolorbox}" + "\n"
        return latex


# Built-in LaTeX templates
DEFAULT_TEMPLATES = {
    "poster_challenge.tex": r"""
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
\definecolor{light}{HTML}{{{ color_palette.light[1:] }}}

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
""",

    "poster_full_puzzle_sheet.tex": r"""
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
\definecolor{light}{HTML}{{{ color_palette.light[1:] }}}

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
    \vspace{1.5cm}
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
""",
}


def create_default_templates(template_dir: Path):
    """Create default LaTeX templates."""
    template_dir.mkdir(parents=True, exist_ok=True)

    for name, content in DEFAULT_TEMPLATES.items():
        template_path = template_dir / name
        if not template_path.exists():
            template_path.write_text(content, encoding="utf-8")