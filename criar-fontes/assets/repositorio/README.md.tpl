# {{FAMILIA}}

![{{FAMILIA}}](documentation/{{ARQUIVO}}-specimen.png)

**{{FAMILIA}}** é uma fonte livre feita a partir da caligrafia de {{AUTOR}}. É uma **fonte variável** com 9 pesos (Thin 100 → Black 900), cobre o conjunto **GF Latin Core** (português, espanhol, francês, alemão, polonês, tcheco e outras línguas latinas) e traz os recursos OpenType `kern`, `mark`, `ccmp` e `tnum` (e `calt`, quando a letra é cursiva conectada).

> **English summary.** {{FAMILIA}} is an open-source handwriting variable font (wght 100–900) based on the handwriting of {{AUTOR}}, covering GF Latin Core, licensed under the SIL Open Font License 1.1.

## Baixar e usar

Os arquivos prontos ficam em [`fonts/`](fonts/): `variable/` (fonte variável), `ttf/` e `otf/` (estáticas) e `webfonts/` (`.woff2`). No computador, dê duplo clique no arquivo e escolha **Instalar**.

## Como foi feita

A letra foi escrita à mão no template do [YourFonts](https://www.yourfonts.com/wp-content/uploads/2025/03/template.pdf) ([`sources/scans/`](sources/scans/)) e transformada em fonte pela skill `criar-fontes`: vetorização da linha central do traço, harmonização leve das proporções, acentos colhidos da própria escrita, expansão monolinear do traço em 9 pesos e build oficial com o `gftools`.

## Compilar

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
gftools builder sources/config.yaml           # gera fonts/
```

Verificação do Google Fonts (ambiente separado, porque o verificador conflita com o gftools):

```bash
python -m venv .venv-qa && .venv-qa/bin/pip install -r requirements-qa.txt
.venv-qa/bin/fontbakery check-googlefonts "fonts/variable/{{ARQUIVO}}[wght].ttf"
```

## Licença

Este Font Software é licenciado sob a [SIL Open Font License, Versão 1.1](OFL.txt). Veja também [AUTHORS.txt](AUTHORS.txt) e [CONTRIBUTORS.txt](CONTRIBUTORS.txt).
