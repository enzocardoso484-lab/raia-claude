# RAIA

App de treinos de corrida rumo aos 3.000 m no Cooper de 12 minutos. Instala no Android pelo Chrome e funciona sem internet com os últimos dados salvos.

## Arquivos

- `index.html`: o app inteiro (telas, sons, animações).
- `data.json`: os treinos. É o arquivo que muda a cada atualização de dados.
- `versao.json`: o número da versão publicada. O app compara com o próprio número e oferece recarregar quando há versão nova.
- `sw.js`: guarda o app no aparelho, abre na hora e busca a versão nova em segundo plano.
- `manifest.webmanifest` e `icons/`: nome, ícone, cores e atalhos do app instalado.

## Como publicar

- Dados novos: editar só `data.json`, commit e push. O app busca os dados toda vez que abre e no botão "Buscar dados novos".
- Pace de cada tiro: em treinos de tiros e de limiar, preencher `tiros` na atividade, na ordem em que foram feitos: `"tiros": [{"min": 3, "ritmo": "4'11", "fc": 186}]` (`fc` é opcional). O app monta a lista e a média.
- Botão "Tirar dúvida": abre a página RAIA Dúvidas no claude.ai, que usa uma cópia do `data.json`. Atualizar essa cópia junto com os dados.
- Versão nova do app: mudar `index.html`, subir `VERSAO` no script e o mesmo número em `versao.json`. Se mudar ícones ou o manifest, subir também `V` em `sw.js`.

Publicado com GitHub Pages a partir da branch `main`, pasta raiz.
