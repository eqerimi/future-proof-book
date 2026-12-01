#set page(
  width: 6in, height: 9in,
  margin: (inside: 0.85in, outside: 0.65in, top: 0.8in, bottom: 0.8in),
  footer: context [ #set text(size: 9pt, fill: luma(100)) #align(center)[#counter(page).display()] ]
)
#set text(font: "Libertinus Serif", size: 10.5pt)
#set par(justify: true, leading: 0.65em, first-line-indent: 1.2em)

#align(center + horizon)[
  #text(size: 22pt, weight: "bold")[$title$] \
  #v(0.5em)
  #text(size: 12pt, style: "italic")[$subtitle$] \
  #v(2em)
  #text(size: 11pt)[$author$]
]
#pagebreak()
#outline(title: "Contents", depth: 2)
#pagebreak()

$body$
