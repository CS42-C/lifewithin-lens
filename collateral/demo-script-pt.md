# LifeWithin Lens: guião de demonstração (12 minutos)

Para uma apresentação ao vivo em **modo de demonstração**, no meu portátil. Arrancar com `$env:LIFEWITHIN_MODE = "demo"; npm run clear-data; npm run dev` na pasta `app/` e abrir http://127.0.0.1:3000. Ter o navegador em largura total e o mês em dezembro de 2026, salvo indicação em contrário.

## Antes de começar (30 segundos)

> "Este é um projeto pessoal, construído no meu tempo e com o meu equipamento, guardado na minha conta pessoal do GitHub e com todos os direitos reservados. Todas as empresas, pessoas e valores são fictícios. Construí-o para mostrar o que os dados de uma operação conseguem dizer quando operações, pessoas e finanças estão no mesmo modelo, e gostava de saber se o considera útil para o tipo de trabalho que fazemos com clientes."

Manter este enquadramento. Qualquer utilização do projeto para além desta conversa exige primeiro um acordo escrito.

## 1. Europa (1,5 minutos)

- **Mostrar:** o mapa e a linha de indicadores. Recuar o mês para janeiro de 2025 e carregar em **Play**.
- **Dizer:** "O grupo LifeWithin tem nove entidades. A Maia presta-lhes os serviços de finanças, recursos humanos, informática e jurídico; Matosinhos expede a mercadoria. A espessura de cada linha é o que cada entidade pagou ao centro nesse mês."
- **Apontar:** a entrada da Suécia em abril de 2025 e, por baixo do mapa, o mapa de níveis de serviço: a quebra de abril de 2026 é a atualização do ERP; a de junho junta o atraso no fecho e o atraso nos dados de fornecedores.
- **Depois:** os cartões de histórias por baixo do mapa mudam com o mês. "Há dezasseis histórias plantadas nos dados, boas e más. Tudo o que vamos ver a seguir é coerente com elas."

## 2. Portugal (1 minuto)

- **Clicar:** no marcador escuro da Maia, que abre Portugal.
- **Mostrar:** as regiões de clientes com tamanho proporcional à faturação, as paletes a sair de Matosinhos, a tabela de entradas (Leixões, Aeroporto do Porto, estrada a partir de Espanha) e a tabela de exportações (Angola, Moçambique, Cabo Verde).
- **Dizer:** "O prazo médio de recebimento dos hospitais públicos passa de cerca de 72 dias para 94 em agosto de 2026. Guardem este número; vamos encontrá-lo outra vez dentro de uma equipa."

## 3. Planta da Maia (1,5 minutos)

- **Clicar:** Maia Campus, depois **First floor** e **Team KPI status**.
- **Dizer:** "Cada quadrado é uma secretária. A cor é o indicador principal da equipa que lá está sentada, neste mês."
- **Apontar:** o bloco vermelho em Order to Cash. É a equipa de cobrança Sul (Collections South).
- **Depois:** mudar para **Productivity against team** e passar o rato por duas secretárias. "Agora a cor é cada pessoa face à mediana da sua equipa."

## 4. Cobrança Sul (1,5 minutos)

- **Clicar:** na sala Order to Cash e depois em Collections South.
- **Dizer:** "O indicador principal da equipa, o prazo médio de recebimento, está a vermelho com 109 dias. Mas, descendo até aos serviços que a equipa presta às entidades, o nível de serviço mede a eficácia de cobrança, e foi cumprido em quase todos os meses. O dossiê separa o que a equipa controla do que não controla. A causa está no cliente: é a história S01."
- **Apontar:** o gráfico da antiguidade dos saldos dos hospitais públicos e a demonstração por centro de custo, no fim da página.

## 5. Picking e uma pessoa (2 minutos)

- **Ir para:** Matosinhos, a sala Picking and Packing e depois Picking.
- **Dizer:** "O pick-to-light arrancou em outubro de 2026. As linhas preparadas por hora caíram no mês do arranque e depois subiram de cerca de 86 para 112."
- **Pergunta provável**, sobre a produtividade de 128%: "A produtividade compara os minutos ganhos com os minutos trabalhados, e os tempos padrão ainda não foram revistos depois do arranque. Numa operação real os padrões seriam revistos, a produtividade voltaria a cerca de 100% e o ganho apareceria como um custo por linha mais baixo."
- **Clicar:** em qualquer nome da tabela de pessoas. Mostrar o trabalho por complexidade face à mediana da equipa, o certo à primeira e as competências. Em modo de demonstração, descer até às avaliações semestrais e à remuneração. "Na versão pública estas secções estão bloqueadas: os ficheiros de dados publicados nem sequer as contêm."

## 6. Finanças (2,5 minutos)

- **Clicar:** em Finance na barra de topo.
- **Resultados:** mover o seletor de mês. "Demonstração de resultados acumulada, face ao orçamento e ao ano anterior, reconciliada com todos os subrazões." Depois a **ponte**: "O EBITDA superou o orçamento em 2,1 milhões de euros. O orçamento foi prudente nos preços de compra e no dólar (+4,5 milhões); o volume, os direitos aduaneiros depois do fim das suspensões pautais e os custos com pessoal retiraram uma parte."
- **Previsões:** "A primeira previsão ficou 9,9% abaixo do resultado; a previsão com onze meses de reais ficou 2,7% abaixo. O salto acontece com a previsão de maio."
- **Custo de servir:** "O centro debitou 15,6 milhões de euros em 2026. A correção de fim de ano acrescenta 0,66 milhões, dos quais a Alemanha, a França e os Países Baixos contestam 0,32 milhões. É a história S08, e é uma discussão de modelo de preços, não de qualidade."

## 7. Balanço do ano (1 minuto)

- **Clicar:** em FY2026 in review.
- **Mostrar:** a cronologia das dezasseis histórias e os pequenos gráficos que seguem cada uma no indicador da sua equipa. "Cada história foi plantada no gerador, e cada uma é visível onde um gestor a procuraria."

## 8. Fecho (1 minuto)

> "O mesmo modelo funciona com dados reais: uma extração do ERP, um sistema de recursos humanos e um sistema de pedidos ou de armazém chegam para começar. Gostava de saber se vê utilidade nesta abordagem com os nossos clientes e, se sim, como gostaria de avançar, começando por um acordo sobre a forma como o trabalho pode ser utilizado."

## Perguntas prováveis

| Pergunta | Resposta |
|---|---|
| Algum destes dados é real? | Não. Empresas, pessoas e valores são gerados por um programa com semente fixa. A estrutura segue o funcionamento real de um centro de serviços e de um armazém de distribuição, e 60 verificações de integridade mantêm os números reconciliados. |
| Quanto tempo demorou? | Construído no meu tempo, ao longo de várias semanas. A maior parte do tempo foi para pôr os números a bater certo entre operações, pessoas e finanças, não para os ecrãs. |
| Funcionaria com dados de um cliente? | Sim. O ativo é o modelo: o gerador seria substituído por extrações dos sistemas do cliente. Uma primeira versão sobre um processo (por exemplo, order to cash) é o começo sensato. |
| Porque não Power BI? | Podia ser reconstruído em Power BI sobre o mesmo modelo. Escolhi uma aplicação web estática para o projeto poder ser partilhado como uma ligação, sem licenças nem servidor. |
| Porque é que a cobrança Norte está pior do que a Sul? | A eficácia de cobrança anda no limite contratual nos dois anos, por isso cumpre o nível de serviço só em cerca de 60% dos meses. Ficou de propósito, como um ponto a investigar. |
| Quem vê os dados por pessoa? | Só a versão de demonstração no meu computador. A versão pública publica notas, remunerações e ausências apenas como distribuições por equipa, e uma verificação na compilação falha se aparecer um campo restrito. |
