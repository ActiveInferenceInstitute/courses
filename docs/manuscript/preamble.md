# LaTeX preamble

```latex
\usepackage{microtype}
% Keep affiliation and ORCID out of the PDF's author field.
\AtBeginDocument{\hypersetup{pdfauthor={Daniel Ari Friedman}}}
% Keep the graphical abstract ahead of the numbered sections.
\AddToHook{env/titlepage/after}{%
  \thispagestyle{empty}%
  \vspace*{\fill}%
  \noindent\makebox[\textwidth]{%
    \includegraphics[width=0.99\textwidth,height=0.94\textheight,keepaspectratio,alt={Follow a module from its source identity to an offline edition.}]{../../docs/manuscript/art/graphical-abstract.png}}%
  \par\vspace*{\fill}\clearpage
}
```
