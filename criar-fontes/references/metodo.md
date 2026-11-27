# Método: da folha manuscrita à fonte variável

Este documento explica, etapa por etapa, o que cada comando faz, o que mostrar à pessoa e como agir em cada aprovação. O método nasceu da criação da fonte **Petricor** (Mário Lúcio, 2026) e foi generalizado para qualquer caligrafia escrita no template YourFonts.

## Ideia central

A fonte é construída a partir do **esqueleto** do traço (a linha central, sem espessura), e não do contorno escaneado. Por isso:
- os 9 pesos saem de uma única fonte de verdade: a caneta "engrossa" por igual (traço **monolinear**);
- dá para harmonizar, corrigir e redesenhar letras editando poucos pontos;
- os três masters (Thin, Regular e Black) têm a mesma estrutura e podem ser interpolados.

## Entrada

- Folhas do template YourFonts preenchidas: `references/template-yourfonts.pdf` (original em https://www.yourfonts.com/wp-content/uploads/2025/03/template.pdf).
- Página 1 obrigatória (maiúsculas, minúsculas, algarismos, pontuação e símbolos). Página 2 recomendada (acentuadas, Æ Œ ß etc.): é dela que saem **os acentos na mão da própria pessoa**.
- Formatos: PDF (cada página vira imagem a 600 dpi) ou PNG/JPG. Recomende digitalizar a **600 dpi**, folha inteira, reta, com boa luz, em caneta escura (qualquer cor) e traço contínuo.
- As páginas podem vir em qualquer ordem: a página 1 é reconhecida pela célula de assinatura.

## Etapas e comandos

Todos os comandos: `python -m criar_fontes <comando> --projeto <PASTA>` (com `scripts/` no `PYTHONPATH`). A saída de cada um é um JSON; leia-o antes de seguir.

| # | Comando | O que faz | Saída principal |
|---|---|---|---|
| 1 | `iniciar` | Valida o nome (regras do Google Fonts), cria o repositório no padrão GF, copia as folhas | pasta do projeto |
| 2 | `vetorizar` | Acha a grade, separa a tinta, afina até o esqueleto, ajusta curvas Bézier | **Prova 1** `provas/prova1-vetorizacao.png` |
| 3 | `harmonizar` | Mede a escrita (altura-x, ascendentes, descendentes, algarismos) e alinha tudo com harmonização leve | **Prova 2** `provas/prova2-harmonizacao.png` |
| 4 | `folha-cursiva` + `cursivas.json` + `prova-cursiva` | Só se as minúsculas forem cursivas: receitas de conexão (ver `cursivas.md`) | `provas/prova-cursiva.png` |
| 5 | `derivar` | Acentos (colhidos da página 2), acentuadas por componentes, extras do GF Latin Core, cursivas e ajustes | lista do que foi gerado |
| 6 | `prova-familia` | Alfabeto, texto e acentos com os glifos finais; lista o que ainda falta do GF Latin Core | **Prova 3** `provas/prova3-familia.png` |
| 7 | `masters` | 3 masters UFO + designspace (eixo `wght` 100–900, 9 instâncias) + kerning + regras OpenType | `sources/masters/` |
| 8 | `compilar` | Build oficial (`gftools builder`) | `fonts/variable`, `ttf`, `otf`, `webfonts` |
| 9 | `prova-pesos` | Os 9 pesos renderizados da fonte compilada (HarfBuzz, como num navegador) | **Prova 3b** `provas/prova3-pesos.png` |
| 10 | `especimes` | Imagem do README | `documentation/<Arquivo>-specimen.png` |
| 11 | `verificar` | Fontbakery (perfil `googlefonts`) no venv de QA | relatório + nº de FAILs |

## Os 3 pontos de aprovação

Em cada um: mostre a imagem (caminho completo), explique em 3–5 linhas o que mudou e pergunte com opções (aprovar / ajustar letras específicas / outro).

1. **Prova 1 (vetorização):** confira se cada letra foi capturada inteira (pingos, tremas, cortes da barra do t). Problemas comuns e saídas:
   - letra faltando ou cortada → célula escrita fora da caixa ou caneta muito clara; peça nova digitalização da folha;
   - sujeira virando traço → ajuste no `ajustes.json` (redesenho) ou nova digitalização.
   Também é aqui que você **pergunta se as minúsculas são cursivas** (se parecer o caso) e se a pessoa quer conectá-las.
2. **Prova 2 (harmonização):** alturas uniformes, algarismos na linha de base. Pedidos típicos: "esta letra está tremida", "a barra do E está curta", "o 5 está maior". Resolva com `redesenhar` no `ajustes.json` (pontos em coordenadas visuais, como as receitas) e rode `derivar` de novo.
3. **Prova 3 (família + pesos):** texto, acentos e a cascata dos 9 pesos. Confira acentos colados nas maiúsculas, `o` × `a` na cursiva, laços que fecham nos pesos pesados (use `lacos` no `ajustes.json`).

## Arquivos que o agente escreve

- `sources/cursivas.json`: receitas das minúsculas conectadas (formato em `cursivas.md`; exemplo real em `assets/exemplo-cursivas.json`).
- `sources/ajustes.json`:
  ```json
  {"redesenhar": {"E": {"unicode": 69, "tracos": [{"pontos": [[9,700],[360,700]]}, {"pontos": [[9,700],[5,0],[360,0]]}, {"pontos": [[9,370],[270,376]]}]}},
   "lacos": {"o": {"centro": [225, 340], "r0": 95, "r1": 115, "taxa": 0.0018}}}
  ```
  Pontos em coordenadas visuais (UPM 1000, base 0, maiúsculas 700, altura-x em `projeto.json → metricas.alvo`). `[x, y, "K"]` marca um canto. Use `"fechado": true` para traços fechados (ex.: o `0`).

## Decisões técnicas importantes (não reverter)

- Pesos: Thin 16, ExtraLight 28, Light 42, Regular 60, Medium 76, SemiBold 94, Bold 112, ExtraBold 131, Black 150 (espessura da caneta em unidades). Masters: Thin, Regular, Black.
- Compensação por zonas: a borda do traço fica nas mesmas linhas em todos os pesos.
- A divisão do traço em "cápsulas" é decidida no esqueleto original (mesma estrutura em todos os masters).
- Âncoras de acento em alturas fixas (minúsculas: altura-x + 65; maiúsculas: 700 + 70).
- Métricas verticais GF: typo = hhea = 1000/−300, lineGap 0, USE_TYPO_METRICS; win = caixa da família (mín. 1000/300).
- Regras OpenType: `languagesystem DFLT` **e** `latn` (sem `latn`, acentos combinantes não se encaixam em navegadores).

## Problemas conhecidos e soluções

| Sintoma | Causa | Solução |
|---|---|---|
| "Grade não encontrada" | foto torta, cortada ou com sombra | nova digitalização (scanner, 600 dpi, folha inteira) |
| Pingos/tremas sumindo | caneta fraca ou pontos minúsculos | escrever pontos mais marcados; ou redesenhar o glifo |
| Acento colado na maiúscula | maiúscula escrita alta demais | ajustar em `ajustes.json` ou reescrever a célula |
| Masters incompatíveis no `compilar` | glifo editado à mão com estrutura diferente | refazer `derivar` + `masters` (a estrutura vem do esqueleto) |
| JSON com erro de BOM | editado no PowerShell 5 | a skill já lê `utf-8-sig`; se escrever, prefira UTF-8 sem BOM |
| `gftools`/`fontbakery` em conflito | dependências incompatíveis | dois venvs: `.venv` (build) e `.venv-qa` (verificação) |
