# Descoberta em portais e redes

Para pesquisa local, rode a partir do projeto:

```sh
python3 -B scripts/discover_public.py --output work/discovery.json
```

O coletor consulta feeds públicos e guarda apenas títulos e metadados das pistas, com link e nome da origem. Usa [Jobicy](https://jobicy.com/jobs-rss-feed), [Remote OK](https://remoteok.com/faq), [We Work Remotely](https://weworkremotely.com/remote-job-rss-feed) e a [API Remotive](https://remotive.com/api-documentation). Respeite os limites dos fornecedores. A Remotive recomenda no máximo quatro consultas por dia. Esta saída ajuda na busca local. Antes de qualquer republicação em site público, verifique os termos de cada fonte. Preserve o crédito e o link original.

A Remotar entra no mesmo comando como fonte de descoberta. O coletor lê até três páginas de 100 itens ativos e filtra o texto localmente. O snapshot contém páginas lidas e disponíveis, pistas e falhas. A janela é parcial. Use o link externo para validar cada vaga e a página do portal como fallback. Mantenha o canal Remotar na revisão e conte como contribuição apenas vagas elegíveis e verificadas que o histórico ainda não cobre.

As buscas abaixo são manuais e complementam o coletor.

| Canal | Como consultar |
|---|---|
| GreenRobot JobSearch | Consulte a [lista de mobile](https://jobsearch.greenrobot.com/mobile-development-jobs) e a busca pública. Tente React Native e Mobile Engineer e confira a localidade. |
| Portais brasileiros | Use Remotar, Vaguinhas e o portal Gupy para descoberta. Alterne `React Native sênior`, `desenvolvedor mobile` e `especialista mobile`. |
| LinkedIn Jobs | Pesquise títulos em PT/EN para Brasil e LATAM. Se a busca direta falhar, use `site:linkedin.com/jobs/view` e listas públicas indexadas. Registre o método real. |
| Posts públicos no LinkedIn | Busque `site:linkedin.com/posts "React Native" "remoto"` e variações com `#reactnative`, `hiring` e `Senior Mobile Engineer`. Procure o link de candidatura ou o nome da empresa. |
| X | Tente busca pública recente e a equivalente com `site:x.com`. Em login obrigatório, CAPTCHA ou bloqueio, registre a limitação e siga com as demais fontes. |

Deduplique pistas pelo anúncio oficial quando o encontrar. Preserve o canal que trouxe a pista e a data da consulta. Um resultado de busca, espelho ou post sem confirmação de origem fica pendente. Valide status, Brasil, senioridade e remuneração na fonte oficial. Um feed vazio descreve apenas a janela consultada. Um erro de acesso descreve cobertura incompleta.
