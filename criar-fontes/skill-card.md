## Description: <br>
Transforma a caligrafia de uma pessoa, escrita no template YourFonts (PDF ou imagens digitalizadas), numa fonte variável profissional com 9 pesos (Thin a Black), harmonizada, com acentos na mão da própria pessoa, cursivas conectadas quando a letra é cursiva, cobertura GF Latin Core e repositório no padrão do Google Fonts; no fim, publica no GitHub e, se a pessoa quiser, envia ao Google Fonts. <br>

This skill is ready for commercial/non-commercial use. <br>

## Autoria
Skill desenvolvida por Mário Lúcio; veja o repositório [Mário Lúcio Agent Card](https://github.com/marioluciofjr/skills). <br>

### License/Terms of Use: <br>
Apache 2.0 <br>
## Use Case: <br>
Pessoas usuárias de IAs generativas e/ou interfaces agênticas que permitam o uso de skills para ampliar as capacidades dos modelos generativos: transformar a própria caligrafia, escrita no template YourFonts, numa fonte variável publicada no GitHub e, opcionalmente, submetida ao Google Fonts. <br>

### Deployment Geography for Use: <br>
Global <br>

## Known Risks and Mitigations: <br>
Risk: Review before execution as proposals could introduce incorrect or misleading guidance into skills. <br>
Mitigation: Review and scan skill before deployment. <br>

## Reference(s): <br>
- [Template YourFonts (cópia local)](references/template-yourfonts.pdf) <br>
- [Template YourFonts (original)](https://www.yourfonts.com/wp-content/uploads/2025/03/template.pdf) <br>
- [Método: da folha manuscrita à fonte variável](references/metodo.md) <br>
- [Cursivas conectadas: como escrever as receitas](references/cursivas.md) <br>
- [Publicação: GitHub e Google Fonts](references/google-fonts.md) <br>
- [Google Fonts Guide](https://googlefonts.github.io/gf-guide/) <br>


## Skill Output: <br>
**Output Type(s):** [Files, Shell commands, Analysis] <br>
**Output Format:** [Fontes TTF/OTF/WOFF2 (variável e estáticas), repositório Git no padrão Google Fonts, provas em PNG e relatório em Markdown em português do Brasil] <br>
**Output Parameters:** [1D] <br>
**Other Properties Related to Output:** [Três pontos de aprovação humana; confirmação explícita antes de qualquer ação externa (repositório, push, issue)] <br>

## Evaluation Agents Used: <br>
- Claude Code (`claude-opus-5-5`) <br>



## Evaluation Tasks: <br>
Execução de ponta a ponta com folhas YourFonts simuladas (2 páginas, 216 células) em dois cenários — minúsculas soltas e minúsculas cursivas conectadas — e validação do método de origem na fonte Petricor (caligrafia real). <br>

## Evaluation Metrics Used: <br>
Underlying evaluation signals used in this run: <br>
- `celulas_vetorizadas`: Células do template reconhecidas e vetorizadas pelo comando vetorizar. <br>
- `cobertura_gf_latin_core`: Caracteres do GF Latin Core ausentes na família final (prova-familia). <br>
- `fontbakery_fail`: Número de FAIL/FATAL/ERROR no perfil googlefonts do fontbakery. <br>



## Evaluation Results: <br>
| Cenário | Células vetorizadas | Faltam no GF Latin Core | FAIL (fontbakery) |
|---|---:|---:|---:|
| Minúsculas soltas | 216/216 | 0 | 0 |
| Cursivas conectadas | 216/216 | 0 | 0 |

## Skill Version(s): <br>
1.0.0 (source: frontmatter) <br>


