# ![Job Hunt Engine](docs/header.svg)

<p align="center">
  <a href="README.md">English</a> · <strong>Português</strong> &nbsp; · &nbsp; Python 3.11+ &nbsp; · &nbsp; <a href="LICENSE">Apache 2.0</a>
</p>
<p align="center">
  <a href="#demonstração">Demonstração</a> &nbsp; · &nbsp; <a href="#coleta">Coleta</a> &nbsp; · &nbsp; <a href="#filtros">Filtros</a> &nbsp; · &nbsp; <a href="#histórico">Histórico</a> &nbsp; · &nbsp; <a href="#testes">Testes</a>
</p>

**Colete vagas de fontes públicas, filtre por cargo e mantenha um histórico privado das mudanças.**

Três comandos locais usam a biblioteca padrão do Python. Comece por uma empresa, explore portais públicos ou traga anúncios que você já verificou. Cada comando grava um arquivo JSON que você pode consultar.

| Tenho | Comando | Resultado |
|---|---|---|
| Páginas de carreiras | [`collect_ats.py`](scripts/collect_ats.py) | Vagas das empresas com indicação de correspondência |
| Um cargo ou termo | [`discover_public.py`](scripts/discover_public.py) | Pistas de portais públicos para verificar |
| Anúncios verificados | [`review_jobs.py`](scripts/review_jobs.py) | Um registro por vaga e um relatório de mudanças |

> Prefere pesquisar pelo chat? O [Career Agent Skills](https://github.com/marcusviniciusf/career-agent-skills) funciona de forma independente, sem Python.

## Demonstração

**Uma vaga, duas fontes em conflito.** A empresa lista uma vaga de analista financeiro em Lisboa. O formulário diz que as inscrições acabaram. Experimente os [dados fictícios](examples/review.json) com Git e Python 3.11 ou superior. Após o download, a demonstração funciona offline.

```sh
git clone https://github.com/marcusviniciusf/job-hunt-engine.git
cd job-hunt-engine
python3 scripts/review_jobs.py \
  --input examples/review.json \
  --history work/demo.json
```

**Primeira execução com histórico vazio**

```json
{
  "example.org/jobs/42": "baseline"
}
```

O terminal mostra **o que mudou**. Abra `work/demo.json` para ver **a situação da vaga**. Ela fica como `pending`, com as duas evidências em `conflicting_reports`. Repita o último comando com o mesmo arquivo para obter `repeated`.

## Coleta

Escolha uma das opções abaixo. Ambas geram vagas para revisão. Execute os comandos na raiz do repositório.

### A · Pesquisar em portais públicos

Esta busca usa a internet. Ela procura qualquer um dos dois termos nos títulos de vagas em Jobicy, Remote OK, We Work Remotely, Remotive e Remotar.

```sh
python3 scripts/discover_public.py \
  --keyword "product designer" \
  --keyword "UX designer" \
  --title-only \
  --output work/design.json
```

Confira as correspondências em `leads` e a cobertura em `sources`. Esses portais privilegiam vagas remotas. Uma resposta parcial ou uma fonte bloqueada deixa lacunas. LinkedIn e X exigem pesquisa separada. [Limites das fontes](docs/discovery.md).

### B · Acompanhar empresas específicas

Use Ashby, Greenhouse ou Lever para empresas que você já conhece. Primeiro, experimente o [catálogo de exemplo](examples/sources.json) offline. Ele tem uma entrada manual que retorna `not_consulted_manual`, indicando que nenhuma consulta foi feita.

```sh
python3 scripts/collect_ats.py \
  --sources examples/sources.json \
  --keyword "financial analyst" \
  --keyword "analista financeiro" \
  --output work/finance.json
```

<details>
<summary><strong>Como conectar uma página de vagas real</strong></summary>

Abra a página de carreiras no site da empresa. Siga o link para a plataforma de recrutamento (ATS). Salve uma lista como esta em `work/sources.json`. Substitua o nome e o endereço fictícios pelos dados reais da página de vagas.

```json
[
  {
    "company": "Example Labs",
    "board_url": "https://jobs.ashbyhq.com/replace-with-board-name"
  }
]
```

Repita o comando acima com `--sources work/sources.json`. Use o endereço da lista de vagas da empresa em vez do link de uma vaga individual. [Formatos aceitos](docs/ats.md).

</details>

## Filtros

| Opção | Comportamento |
|---|---|
| Sem filtro | Qualquer profissão nas fontes consultadas. |
| `--keyword "data analyst"` | Busca o termo no título ou na descrição. Repita para incluir alternativas em outros idiomas. |
| `--title-only` | Exige uma palavra-chave. Evita menções ocasionais na descrição. |
| `--profile react-native` | Ativa a triagem especializada de mobile e o campo legado `rn_candidate` nos resultados de ATS. Use no lugar dos filtros por palavra-chave. |

> [!IMPORTANT]
> Com palavras-chave, **páginas de empresas** preservam os anúncios válidos e indicam `title_match`, `description_match` ou `no_match` em `triage_level`. **Portais públicos** retornam somente as pistas correspondentes. A elegibilidade ainda exige verificação.

## Histórico

1. Abra o anúncio oficial e o formulário. Confira situação, localização e requisitos.
2. Crie `work/review.json` seguindo o [exemplo de revisão](examples/review.json). Registre uma observação por fonte, com a mesma URL para a mesma vaga. Os arquivos brutos da coleta precisam dessa revisão.
3. Reutilize um arquivo de histórico por perfil e mercado. Mantenha o arquivo de demonstração separado.

```sh
python3 scripts/review_jobs.py \
  --input work/review.json \
  --history work/history.json
```

| Mudança | Significado |
|---|---|
| `baseline` | Primeiro lote em um histórico vazio. |
| `new` | Primeira ocorrência em um histórico existente. A publicação pode ser antiga. |
| `changed` | Mudou a situação, a elegibilidade, a aderência, as condições ou o resultado da última checagem. |
| `repeated` | Esses campos permaneceram iguais. |

Use `eligible` para o mercado escolhido. Registros brasileiros antigos com `br` continuam aceitos. Uma falha de acesso não comprova encerramento. Confira `last_check` e a data da verificação antes de usar um status anterior. [Guia de revisão](docs/monitoring.md).

Mantenha arquivos privados em `work/`. Respeite os limites de cada fonte. O programa não agenda buscas, envia alertas ou faz candidaturas.

## Testes

As duas verificações funcionam offline com dados fictícios.

```sh
python3 -B -m unittest discover -s tests
python3 -B examples/check.py
```

---

[Código original](https://github.com/marcusviniciusf/career-agent-skills/tree/7136ed81b46c1f08a80a3215a3060e47d30db722/skills/br-rn-job-hunt) · [Créditos](NOTICE) · [Contribuição](AGENTS.md) · [CI](https://github.com/marcusviniciusf/job-hunt-engine/actions)
