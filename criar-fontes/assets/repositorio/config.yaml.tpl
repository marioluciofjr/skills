# Receita do gftools builder (build oficial do Google Fonts).
# Rode na raiz do repositório:  gftools builder sources/config.yaml
sources:
  - masters/{{ARQUIVO}}.designspace
outputDir: ../fonts
axisOrder:
  - wght
buildVariable: true
buildStatic: true
buildWebfont: true
autohintTTF: true
