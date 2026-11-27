# Cursivas conectadas: como escrever as receitas

Quando a pessoa escreve as minúsculas em letra cursiva, a fonte só "liga" as letras se cada minúscula **entrar e sair na mesma altura e com a mesma inclinação**. Na escrita real, entradas e saídas variam muito (na Petricor iam de 20 a 120 unidades). A solução que funcionou foi **redesenhar cada minúscula como um único traço contínuo**, seguindo a forma da letra da pessoa, com conexões padronizadas. Quem faz isso é você (o agente), letra por letra, olhando a escrita.

## Regras da conexão

- Toda minúscula **entra em (0, junção baixa)** subindo a 35° e **sai em (largura, junção baixa)** com a mesma inclinação. A saída de uma letra cai exatamente sobre a entrada da próxima.
- Letras que terminam no alto (normalmente `o`, `v`, `w`, `b`) **saem pela junção alta**, horizontal (`"exit": "high"`). A letra seguinte usa automaticamente a variante `.hi` (regra `calt`), que entra pelo alto.
- Junções padrão proporcionais à altura-x: baixa = 0,256 × altura-x; alta = 0,767 × altura-x (na Petricor: 110 e 330 para altura-x 430). Podem ser fixadas em `juncao_baixa`/`juncao_alta`.
- Maiúsculas não se conectam.

## Como trabalhar

1. Rode `folha-cursiva`: ela mostra cada minúscula harmonizada com régua (centenas de unidades), linhas da base, altura-x, ascendente, descendente e das junções (azul). Pontos cheios = início do traço; círculos = fim.
2. Para cada letra, escreva em `sources/cursivas.json` os pontos por onde o traço passa (coordenadas visuais), começando em `"E"` e terminando em `["X", largura]`. Siga o desenho da pessoa: barrigas, laços, ganchos e proporções dela.
3. `lead` = quantos pontos depois de `"E"` formam o conector de entrada (na variante `.hi` eles são descartados se ficarem baixos demais). Use `lead_hi` para dar um conector alto próprio (ex.: no `o`).
4. Rode `derivar` + `prova-cursiva` e confira com palavras de teste. Itere até ficar bom; depois mostre à pessoa.

Exemplo real (as 26 cursivas da Petricor Caligrafia): `assets/exemplo-cursivas.json`. Use como referência de densidade de pontos e de soluções, **nunca como desenho final** — cada pessoa tem a própria letra.

## Formato (resumo)

```json
{"letras": {
  "n": {"main": ["E", [50,250], [85,430,"K"], [85,0,"K"], [90,250], [135,390], [190,432], [240,400],
                 [255,300], [255,90], [275,15], [325,0], [385,45], ["X",425]], "lead": 1},
  "i": {"main": ["E", [70,240], [125,430,"K"], [118,250], [120,80], [150,10], [210,0], [270,45], ["X",305]],
        "lead": 1, "dots": [[125,600]]},
  "t": {"main": [...], "extra": [[[40,430],[260,440]]]}
}}
```
- `[x, y, "K"]` = canto (quina); sem `"K"` a curva passa suave.
- `extra` = traços adicionais (barra do t, barriga separada); `dots` = pingos.

## Lições da Petricor (evite repetir)

- **`o` parecido com `a`**: se o conector de entrada sobe por DENTRO da barriga, o `o` vira `a`. Faça o conector subir por fora (pela esquerda) e a barriga fechar limpa; a saída nasce de dentro, com laçadinha se a pessoa quiser.
- **Laços que fecham nos pesos pesados**: laço pequeno some no Bold/Black. Aumente o laço e/ou registre em `ajustes.json → lacos` (o laço cresce com o peso, sem quebrar a compatibilidade dos masters).
- **Conectores longos demais** deixam as letras espaçadas: limite o conector a ~60–120 unidades além do corpo.
- **Trechos que dão uma volta inteira** (≥ 270°) são cortados automaticamente em cápsulas; não precisa se preocupar.
- Letras sem entrada natural (`b`, `k`, `p`, `x`, `z`) também ganham entrada padronizada: crie um conector curto até o corpo.
- Mostre sempre palavras reais em português na prova: `bolo, coco, vovó, nova, chuva no chão`.
