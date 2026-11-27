# Publicação: GitHub e Google Fonts

Ao final, pergunte à pessoa: **"Quer enviar a fonte para o Google Fonts ou deixar só no GitHub?"**. Em ambos os casos o repositório público é criado; o Google Fonts acrescenta a verificação do nome, o CLA e a issue. **Toda ação externa exige confirmação explícita, uma de cada vez.**

## 1. Repositório no GitHub (sempre)

1. Confirme com a pessoa: nome e e-mail que ficarão PÚBLICOS (AUTHORS.txt, README, campo "designer" das fontes).
2. Verifique o login: `gh auth status`. Se faltar o escopo `workflow` (necessário para enviar o CI em `.github/workflows/`), a pessoa precisa autorizar: rode `gh auth refresh -h github.com -s workflow` em segundo plano, leia o código de 8 caracteres e peça que ela abra https://github.com/login/device e cole o código. Não continue sem isso.
3. Na pasta do projeto: `git init -b main`, `git add -A`, `git commit` e, após o "sim", `gh repo create <usuario>/<nome-em-minusculas-com-hifens> --public --source . --remote origin --push`.
4. Acompanhe o CI (`gh run watch`) até ficar verde. Falhas conhecidas:
   - módulo/arquivo ausente → confira o `.gitignore` (regra `/build/` só na raiz);
   - FAILs de "família inconsistente" → o fontbakery deve rodar uma família por vez.

## 2. Google Fonts (se a pessoa escolher)

### Requisitos (o projeto da skill já atende)
- Licença **OFL 1.1** sem Reserved Font Name; primeira linha do OFL = string de copyright: `Copyright {ano} The {Família} Project Authors ({url do repositório})`.
- Estrutura upstream: `sources/` (UFO + `config.yaml`), `fonts/` (por formato), `documentation/`, `OFL.txt`, `AUTHORS.txt`, `CONTRIBUTORS.txt`, `README.md` com imagem.
- **GF Latin Core 100%** (`prova-familia` lista o que falta).
- Fonte variável com eixo `wght` contendo 400; métricas verticais GF; fsType 0.
- **0 FAIL** no fontbakery/fontspector (perfil `googlefonts`). WARNs normalmente justificáveis: `avar` ausente, contornos sobrepostos (normal em fonte variável), imagens do ARTICLE e subconjuntos do METADATA (o Google produz), tabela `meta`, `achVendID` (registro opcional na Microsoft).

### Nome único
Antes da issue, confira o nome em https://namecheck.fontdata.com/?q=<Nome> e no repositório `google/fonts` (`gh api repos/google/fonts/contents/ofl/<nomeminusculo>` deve dar 404).

### CLA (Contributor License Agreement) — só a pessoa pode assinar
É um contrato jurídico pessoal, aceito com o login da conta Google dela. **Nunca assine nem preencha por ela.** Passo a passo para ela:
1. Acesse https://cla.developers.google.com/ e clique em **Sign in** com a conta Google pessoal.
2. Em **Agreements**, escolha **Google Individual CLA** (o "Corporate" é só para empresas).
3. Preencha o nome exatamente igual ao do AUTHORS.txt e, se pedir, o usuário do GitHub.
4. Leia, aceite e clique em **I Agree / Sign**; confira em **Agreements** que aparece como assinado.
5. Alerta: se houver contrato de trabalho que dê ao empregador direitos sobre o que a pessoa cria, o acordo certo pode ser o corporativo.

### Issue de submissão
- Repositório: https://github.com/google/fonts — modelo "Add Font" (título `Add <Família>`). Não use rótulos (só a equipe do Google aplica).
- Texto pronto: `assets/issue-google-fonts.md` (preencha os campos). O modelo do Google exige **declarar o uso de IA**: diga com clareza que ferramentas de IA (a skill e o agente) vetorizaram, harmonizaram e derivaram glifos a partir da escrita da pessoa, com aprovação dela em cada prova.
- Mostre o texto final à pessoa e só abra após o "sim": `gh issue create -R google/fonts --title "Add <Família>" --body-file <arquivo>`.
- Avise: a revisão pode levar semanas ou meses e a aceitação não é garantida; a pessoa se compromete a responder à equipe do Google na issue.
