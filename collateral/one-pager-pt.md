# LifeWithin Lens

**Cada equipa, cada pessoa, cada euro.**

O LifeWithin Lens acompanha uma empresa desde o mapa da Europa até uma pessoa numa secretária, e mostra o trabalho, o desempenho e o dinheiro em cada nível do percurso. É um exemplo prático do que os dados de uma operação conseguem mostrar quando operações, pessoas e finanças são lidas num único modelo.

![O grupo no mapa da Europa: serviços a partir da Maia, mercadoria a partir de Matosinhos](../docs/img/europe.png)

## A pergunta a que responde

O que faz realmente cada equipa, com que qualidade, quanto custa e que efeito tem nos resultados da empresa?

A maioria das organizações responde a cada parte em separado: as operações têm os seus indicadores, os recursos humanos têm o número de pessoas, as finanças têm a demonstração de resultados. As respostas raramente se cruzam. Aqui partilham o mesmo modelo, por isso um segmento de clientes que paga mais tarde, um atraso nos dados mestre de fornecedores ou um novo sistema de picking podem ser seguidos desde a equipa que os sente até à linha da demonstração de resultados que os reflete.

## O que se pode ver

- **Dois anos, mês a mês.** Os exercícios de 2025 e 2026 de um distribuidor fictício de produtos de laboratório e diagnóstico: um centro de serviços partilhados com 400 pessoas na Maia, que serve nove entidades europeias, e uma plataforma logística com 200 pessoas em Matosinhos. Um seletor de mês percorre os 24 meses em todas as páginas.
- **Do mapa à secretária.** Europa, Portugal, dois locais desenhados como plantas, 24 salas, 69 equipas e uma página por pessoa.
- **Cada equipa nos seus próprios termos.** Linhas preparadas por hora no armazém, horas de desalfandegamento, prazo médio de recebimento na cobrança, dias de fecho na contabilidade, com objetivos, limites e 24 meses de histórico. 188 indicadores ao todo.
- **O dinheiro por trás do trabalho.** Demonstração de resultados e balanço reconciliados com todos os subrazões, um orçamento, onze previsões mensais e um orçamento provisório para o ano seguinte. Cada equipa tem a sua demonstração por centro de custo, e cada débito do centro de serviços às nove entidades está visível, com os níveis de serviço associados.
- **Dezasseis histórias, boas e más.** Um segmento de clientes que paga mais tarde, um atraso nos dados de fornecedores, o fim de suspensões pautais, a avaria de um compressor nas câmaras de frio, o arranque de um sistema pick-to-light. Cada uma é seguida nos dados onde um gestor a veria.

![Piso do centro de serviços na Maia: cada quadrado é uma secretária, com a cor do indicador principal da equipa](../docs/img/maia-floor-plan.png)

## Algumas coisas que os dados mostram

- EBITDA de 22,6 milhões de euros em 2026, face a um orçamento de 20,5 milhões. A primeira previsão do ano ficou 9,9% abaixo do resultado; a previsão com onze meses de reais ficou 2,7% abaixo.
- Os hospitais públicos alargaram os prazos de pagamento a partir de fevereiro de 2026: o prazo médio de recebimento subiu de 72 dias em janeiro de 2025 para 94 em agosto de 2026. A equipa de cobrança cumpriu quase todos os níveis de serviço ao longo do período, porque a causa estava no cliente e não no processo.
- O arranque do pick-to-light em outubro de 2026 custou alguns pontos no mês do arranque e depois fez subir as linhas preparadas por hora de cerca de 86 para 112 em dezembro.
- O centro de serviços cumpriu 98% dos níveis de serviço em 2025 e 95% em 2026, com quebras em abril e junho de 2026 que têm, cada uma, a sua causa.

![Dossiê de equipa: o quadro de indicadores da equipa de picking em dezembro de 2026](../docs/img/team-dossier.png)

## Como está construído

Um gerador com semente fixa escreve dois anos completos de transações: 136 000 encomendas de clientes, 39 000 faturas de fornecedores, 19 000 expedições, trabalho e assiduidade mensais de 745 pessoas. Um modelo em DuckDB transforma-os num razão geral, em planos e em 17 000 valores mensais de indicadores, e 60 verificações de integridade travam a compilação se algum número deixar de reconciliar. Seis cadernos analíticos estudam os resultados, e uma aplicação web estática construída com Observable Framework apresenta-os. Um modo público mostra notas, remunerações e ausências apenas ao nível da equipa; um modo de demonstração separado, nunca publicado, mostra o detalhe por pessoa.

## O que significa para a sua organização

A mesma abordagem funciona com dados reais: uma extração do ERP, um sistema de recursos humanos e um sistema de pedidos ou de armazém chegam para começar. O valor não está num gráfico isolado. Está num modelo em que operações, pessoas e finanças batem certo, de modo que uma pergunta feita num nível tem resposta em todos os outros.

---

Todas as empresas, pessoas e valores do LifeWithin Lens são fictícios. Construído por Francisco Costa no seu tempo e com o seu equipamento. Todos os direitos reservados: nenhuma utilização sem autorização escrita.

**Francisco Costa** · [linkedin.com/in/francscosta](https://www.linkedin.com/in/francscosta/) · [github.com/CS42-C](https://github.com/CS42-C)
