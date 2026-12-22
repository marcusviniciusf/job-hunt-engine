# Descoberta em portais e redes

Por padrão, a janela consultada inclui todas as áreas. Use `--keyword` para filtrar localmente ou `--profile react-native` para a triagem de mobile. Rode a partir do projeto:

```sh
python3 -B scripts/discover_public.py --output work/discovery.json
```

O coletor consulta feeds públicos e guarda apenas títulos e metadados das pistas, com link e nome da origem. Usa [Jobicy](https://jobicy.com/jobs-rss-feed), [Remote OK](https://remoteok.com/faq), [We Work Remotely](https://weworkremotely.com/remote-job-rss-feed) e a [API Remotive](https://remotive.com/api-documentation). Respeite os limites dos fornecedores. A Remotive recomenda no máximo quatro consultas por dia. Esta saída ajuda na busca local. Antes de qualquer republicação em site público, verifique os termos de cada fonte. Preserve o crédito e o link original.

A Remotar entra no mesmo comando como fonte de descoberta. O coletor lê até três páginas de 100 itens ativos e filtra o texto localmente. O snapshot contém páginas lidas e disponíveis, pistas e falhas. A janela é parcial. Use o link externo para validar cada vaga e a página do portal como fallback. Mantenha o canal Remotar na revisão e conte como contribuição apenas vagas elegíveis e verificadas que o histórico ainda não cobre.

As buscas abaixo são manuais e complementam o coletor.

| Canal | Como consultar |
|---|---|
| Carreiras e portais locais | Escolha fontes conforme profissão e país. Para funções presenciais, priorize a página do empregador. |
| LinkedIn Jobs | Pesquise o cargo no idioma do mercado e alterne nomes equivalentes. |
| Posts públicos | Combine cargo e localidade em `site:linkedin.com/posts` e `site:x.com`. |

Deduplique pelo anúncio oficial. Valide status, localidade, modalidade e requisitos. Uma falha de acesso indica cobertura parcial.
