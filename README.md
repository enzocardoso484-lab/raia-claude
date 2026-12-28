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
- Aba Musculação: `musculacao` no `data.json` tem `treinos` (as 4 opções, com `meta` e `teto` de séries por semana de cada músculo), `padrao` (melhores dias, com `dia` de 0, domingo, a 6, sábado) e `regras`. Para mudar os dias de uma semana, ou registrar o que foi feito, preencher `musculacao` nela: `[{"data": "2026-12-28", "treino": "costas", "status": "feito", "series": {"costas": 10, "biceps": 4}}]`. Músculo com `extra: true` também é lançado naquele treino, mas só aparece no volume do treino principal dele. `metas` na semana (`{"ombro_lateral": 9}`) troca a meta só naquela semana. O que ele marca no app fica no celular (`localStorage`, chave `raia-musc`) e vale mais que o `data.json` naquele dia. Com o envio ligado, o app grava tudo no texto do issue 8 deste repositório: `gh api repos/enzocardoso484-lab/raia-claude/issues/8 -q .body`. A permissão do GitHub fica só no celular dele, nunca no código. Se a ordem das corridas mudar, rever os dias.
- Botão "Tirar dúvida": abre a página RAIA Dúvidas no claude.ai, que usa uma cópia do `data.json`. Atualizar essa cópia junto com os dados.
- Versão nova do app: mudar `index.html`, subir `VERSAO` no script e o mesmo número em `versao.json`. Se mudar ícones ou o manifest, subir também `V` em `sw.js`.

Publicado com GitHub Pages a partir da branch `main`, pasta raiz.

## Treinos sem o PC

O workflow "Buscar treinos" (`.github/workflows/treinos.yml`) roda a cada 2 horas, lê o intervals.icu e grava `treinos.json`, com o pace e a FC de cada volta e de cada tiro. Ele não mexe no `data.json`: o Claude lê o `treinos.json` e escreve a análise lá.

- A chave da API fica só no segredo `INTERVALS_API_KEY` do repositório. Se trocar a chave no intervals.icu, atualizar o segredo.
- `tiros` junta as voltas seguidas mais rápidas que 5'15/km. As voltas originais ficam em `voltas`, para conferir.
- Sem mapa nem localização, porque o repositório é público.

## Cores e ajustes

O botão no topo abre o painel com cor de destaque, cor de fundo, modo (automático, dia, noite) e som. As escolhas ficam guardadas só no aparelho (`localStorage`).

- Cor nova: um bloco `:root[data-cor=nome]` no CSS e um item em `AJ.cor.ops` no script. Fundo novo: o mesmo com `data-fundo` e `AJ.fundo.ops`.
- As cores de intensidade (leve, moderado, forte, força) não mudam com o tema.
- Os quilômetros por semana somam o total do dia (`distanciaTotalKm`, quando existe), com aquecimento e volta à calma.
