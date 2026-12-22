# Consulta de ATS públicos

Use somente GET para pesquisa. Se a resposta divergir do contrato abaixo, consulte a documentação oficial.

## Coleta em lote própria

Guarde em um diretório privado um `sources.json` como lista. Entradas legadas `{ "company": "Nome", "board_url": "https://jobs.ashbyhq.com/board-confirmado" }` continuam válidas; também são aceitas as URLs Greenhouse e Lever abaixo. Para uma carreira oficial fora desses ATS, registre `{ "company": "Nome", "mode": "manual", "careers_url": "https://...", "announcement_url": "https://..." }`; o link do anúncio é opcional e serve como evidência, não como URL consultada pelo coletor. O modo manual sempre aparece como `not_consulted_manual`, nunca como zero vagas. Preserve fontes antigas ao atualizar o catálogo.

Execute `python3 scripts/collect_ats.py --sources work/sources.json --output work/snapshot.json` com Python 3. Na versão 2 do formato, `triage_level` começa como `unfiltered`. Com `--keyword`, consulte `title_match`, `description_match` e `no_match`. Apenas `--profile react-native` ativa os sinais especializados e o campo `rn_candidate`. Presença de palavra-chave ou pontuação de triagem não confirma aderência nem elegibilidade.

O snapshot guarda `isRemote` e `country_code` quando fornecidos. Para Ashby, `location_details` também guarda o país de cada localidade quando informado. A fonte fica `partial` quando contém registros válidos e inválidos, e `error` quando o payload não é utilizável. Uma lista vazia válida fica `ok` com contagem zero. A falha de uma fonte não interrompe as demais. A gravação é atômica. Guarde catálogo e snapshots no projeto de busca.

Os endpoints desses ATS são por empresa/board; não há busca global nesses feeds. Para crescer o catálogo, descubra novas empresas sem tratar consultorias como lista obrigatória. Confirme board e associação na carreira oficial antes de acrescentar; preserve entradas, registre origem e data de inclusão e revalide quando ATS mudar. Para carreiras próprias, procure sitemap e dados estruturados `JobPosting` quando disponíveis, mas mantenha-as no modo manual até existir adaptador. O coletor não consulta fontes manuais nem faz descoberta.

## Ashby

[Documentação oficial](https://developers.ashbyhq.com/docs/public-job-posting-api)

- GET `https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true`.
- Resposta em `jobs[]`: `title`, `descriptionPlain`, `location`, `secondaryLocations`, `isRemote`, `workplaceType`, `jobUrl`, `applyUrl` e `compensation`, quando presentes.
- `publishedAt` é a última publicação, não necessariamente a abertura original. `isListed=false` indica anúncio acessível por link direto; não o promova automaticamente como listagem pública.
- Extraia o board da URL oficial. Use o registro no feed e o `jobUrl`; não invente endpoint individual.

## Lever

[Documentação oficial](https://github.com/lever/postings-api)

- GET `https://api.lever.co/v0/postings/{site}?mode=json`; para boards EU, use `api.eu.lever.co` conforme a URL oficial.
- A resposta JSON da listagem é um array na raiz, não `postings[]` dentro de um objeto.
- Leia `text`, `categories`, `descriptionPlain`, `lists`, `additionalPlain`, `workplaceType`, `hostedUrl`, `applyUrl` e `salaryRange`, quando presentes.
- Paginação com `skip` e `limit`: avance até esgotar resultados. Não conclua ausência após uma página parcial. Use URLs retornadas, preservando o domínio regional.

## Greenhouse

[Documentação oficial](https://docs.greenhouse.io/job-board.html)

- GET `https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true`.
- Leia `jobs[]`: `id`, `title`, `location.name`, `absolute_url`, `content`, `offices` e `departments`. `content=true` inclui descrição; localização isolada não basta para elegibilidade.
- Para detalhe, GET `/v1/boards/{board_token}/jobs/{id}`. `updated_at` não comprova publicação recente. Verifique se é uma oportunidade concreta ou banco de talentos.

## Recruitee e outros ATS

Parta da carreira oficial e da documentação pública disponível. Se o board expuser `/api/offers/`, confirme estrutura, localidades, descrição e link no payload antes de usar; não trate um contrato antigo como garantido. A página oficial pode substituir a API.

## Cuidados de coleta

Use timeout e tratamento de status HTTP, por exemplo `curl --fail-with-body --location --max-time 30 'URL_CONFIRMADA'`. Verifique o tipo e a estrutura da resposta antes de interpretar. Colete todas as páginas necessárias e filtre título mais descrição. Campos ausentes permanecem desconhecidos. Não imprima feeds inteiros quando bastam os registros candidatos.
