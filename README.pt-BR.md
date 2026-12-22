# Job Hunt Engine

[English](README.md) · Python 3.11+ · [CI](https://github.com/marcusviniciusf/job-hunt-engine/actions) · [Apache-2.0](LICENSE)

Colete vagas públicas, identifique oportunidades em React Native e áreas próximas de mobile e mantenha um histórico privado dos anúncios revisados. Roda localmente com a biblioteca padrão do Python.

> Quer pesquisar conversando com um agente? Use o [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills) de forma independente. Aqui ficam a coleta em lote e a consolidação de resultados.

## Teste com uma vaga em conflito

A vaga aparece aberta no portal, mas o formulário encerrou as inscrições. Teste as duas observações do [exemplo fictício](examples/review.json). Depois de baixar o projeto, esta demonstração funciona offline.

```sh
git clone https://github.com/marcusviniciusf/job-hunt-engine.git
cd job-hunt-engine
python3 scripts/review_jobs.py --input examples/review.json --history work/demo.json
```

```json
{"example.org/jobs/42": "baseline"}
```

Abra `work/demo.json`. A URL aparece uma vez, com `status: pending` e as duas fontes em `conflicting_reports`. Repita o último comando para ver `repeated`. Esses rótulos indicam mudanças no histórico, sem presumir a data de publicação.

## Das fontes ao histórico revisado

**1. Escolha as páginas de vagas**

O [catálogo de exemplo](examples/sources.json) contém uma fonte manual fictícia. O primeiro comando abaixo roda offline e indica `not_consulted_manual`. Para buscar dados reais, crie `work/sources.json` seguindo o [guia de ATS](docs/ats.md) e troque o caminho de entrada. Há suporte para Ashby, Greenhouse e Lever.

```sh
python3 scripts/collect_ats.py --sources examples/sources.json --output work/snapshot.json
```

**2. Descubra oportunidades em portais públicos**

Este comando opcional usa a internet. Consulta Jobicy, Remote OK, We Work Remotely, Remotive e Remotar. Confira [cobertura e limites](docs/discovery.md). LinkedIn e X exigem pesquisa separada.

```sh
python3 scripts/discover_public.py --output work/discovery.json
```

**3. Verifique e consolide**

Confira anúncio, localização e requisitos na página da empresa. Crie `work/review.json` com uma observação por fonte conforme o [formato de revisão](docs/monitoring.md). Esta etapa exige revisão prévia dos dados brutos.

```sh
python3 scripts/review_jobs.py --input work/review.json --history work/history.json
```

Preserve o histórico entre execuções. Uma falha de acesso não comprova encerramento. Confira a evidência atual antes de agir. Mantenha dados privados em `work/`. O programa não agenda buscas, envia alertas ou faz candidaturas.

## Testes offline

```sh
python3 -B -m unittest discover -s tests
python3 -B examples/check.py
```

Extraído de [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills/tree/7136ed81b46c1f08a80a3215a3060e47d30db722/skills/br-rn-job-hunt) · [Contribuição](AGENTS.md)
