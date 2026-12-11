---
tipo: arquitetura
area: meta
status: implementado
versao: 4.71
atualizado: 2026-12-11
relacionados:
  - "[[requisitos]]"
  - "[[sdd]]"
  - "[[glossario]]"
  - "[[qualidade-codigo]]"
  - "[[specs/bank-logos]]"
  - "[[specs/alertas-cockpit]]"
  - "[[adr/0001-stack-local-sem-framework]]"
  - "[[adr/0002-modularizacao-frontend]]"
tags: [arquitetura, meta]
---

# Arquitetura

> [!info] Status
> **implementado** · versão: `4.71` · área: `meta` · atualizado em 2026-12-11 · relacionados: [[requisitos]], [[qualidade-codigo]], [[specs/investimentos-portfolio]], [[specs/consultor]], [[specs/tendencias-saude-financeira]], [[adr/0019-inferencia-local-webllm]], [[adr/0020-pesquisa-macro-consultor]], [[adr/0023-configuracoes-ia-por-provedor]], [[specs/desacoplamento-importacao-parsers]], [[distribuição]], [[seguranca-autenticacao]]

- `4.71` — 2026-12-11 — O servidor HTTP serve somente arquivos presentes no índice confiável do diretório `web/`, rejeita segmentos de travessia e caracteres de controle e usa tipos MIME fixos para impedir injeção em cabeçalhos.
- `4.70` — 2026-12-10 — Hosts e origens não locais deixam de ter defaults específicos da instalação; launchers LAN devem fornecer a URL e as allowlists em tempo de execução, com detecção dinâmica no Windows.
- `4.69` — 2026-12-03 — A Reserva de Emergência propaga a marcação pela identidade lógica do investimento e agrega aportes de Renda Fixa com vencimentos iguais ou diferentes, mantendo a exclusividade com Objetivos.

## Visão geral

O Sistema Financeiro é um app local composto por servidor HTTP em Python, banco SQLite e interface web estática. Roda em macOS sem dependências externas para operação financeira básica.

Na inicialização, bancos já marcados com a versão corrente recebem novamente o baseline aditivo idempotente antes de o servidor aceitar requisições. Isso incorpora tabelas e índices compatíveis adicionados durante a evolução da v2 sem exigir uma nova migração destrutiva ou alterar dados existentes.

```text
app.py              Adaptador HTTP, autenticação e arquivos estáticos
financeiro/         Regras de domínio, persistência e integrações locais
web/                Interface do usuário em HTML, CSS e JavaScript
data/               Arquivos de runtime criados localmente (não versionados)
secure/             Chave mestra local de segredos criptografados (não versionada)
docs/               Requisitos, arquitetura, specs e referências
```

O servidor HTTP resolve arquivos estáticos por um índice confiável do diretório `web/`, sem transformar o caminho recebido da requisição em caminho de filesystem. Segmentos de travessia e caracteres de controle são rejeitados; o tipo MIME sai de uma tabela fixa. Os arquivos são revalidados com `ETag` e `Last-Modified`; arquivos não versionados usam `Cache-Control: no-cache` para permitir `304 Not Modified` sem cache agressivo. Respostas JSON da API usam `Cache-Control: no-store` e `Pragma: no-cache`; acima de 1 KB podem ser comprimidas com gzip quando o cliente envia `Accept-Encoding: gzip`.

As fronteiras de responsabilidade e os sinais de alerta para crescimento de módulos estão consolidados em [[qualidade-codigo]]. Além da revisão manual, `tests/test_code_quality.py` aplica um gate automatizado aos limites e às fronteiras arquiteturais verificáveis.

O fluxo do **Consultor** fica dividido entre **Usuário > Preferências** e **Cockpit > Consultor**. Em Preferências, o usuário ativa o Consultor, escolhe a prioridade local/remota, seleciona o modelo WebLLM de um catálogo fechado persistido em `ai_execution_settings.local_model_id`, configura opcionalmente o provedor remoto, pode baixar/atualizar/remover o modelo selecionado e pode preencher/remover o Perfil Complementar criptografado. No Cockpit, a aba Consultor exibe os indicadores de atrasos/vencimentos, a subaba **Análises** com catálogo fechado de 9 análises em seletor (incluindo o card `evolucao_score_tempo` com seletor de 6/12 meses), botão único **Gerar** e a subaba **Histórico** com filtro textual. A prioridade padrão executa WebLLM no navegador e baixa o modelo uma vez; o fallback para provedor externo exige configuração e consentimento prévios. O cache do modelo pertence ao perfil e origem do navegador, separado por modelo, portanto não ocupa espaço no host que serve o app. O módulo não possui prompt livre: o backend monta apenas o contexto minimizado da análise escolhida, e recebe de volta a saída local para aplicar os mesmos guardrails e persistir somente respostas bem-sucedidas. Na `analise_carteira`, se a política central permitir uso remoto, o backend pode executar antes uma pesquisa web nativa do provedor remoto com tópico macroeconômico fixo e sem contexto do usuário; o resumo datado e as fontes entram no prompt da carteira antes da inferência local ou remota, e a interface exibe as fontes retornadas como links HTTPS. Provedores customizados/locais sem busca web compatível e falhas na pesquisa seguem sem enriquecimento, sem impedir a análise.

---

## Camadas

### Interface web (`web/`)

| Arquivo | Responsabilidade |
|---|---|
| `index.html` | Estrutura das telas. |
| `styles.css` | Aparência e responsividade conforme [[design/design-system]]. |
| `app.js` | Composition root: seleciona DOM, registra views, injeta dependências e controla boot, sessão visual e navegação. |
| `web/modules/` | Módulos ES nativos sem etapa de build. |

**Módulos utilitários já extraídos:**

| Módulo | Responsabilidade |
|---|---|
| `api.js` | Chamadas HTTP JSON e upload. |
| `date-utils.js` | Datas locais, meses e exibição de datas. |
| `money-utils.js` | Formatação e parsing numérico/monetário. |
| `dom-utils.js` | Helpers de formulário, mensagens, empty state e escaping. |
| `chart-adapter.js` | Fronteira única para ApexCharts: animações desativadas, suspensão sob `hidden`, retomada com última configuração local, descarte de desconectados e limpeza completa na sessão. |
| `input-mask.js` | Adaptador local sobre IMask 7.6.1 para campos monetários e de data; preserva parsers e formato brasileiro enviado ao backend, gerencia ciclo de vida em formulários dinâmicos e logout. |
| `command-palette.js` | Command Palette nativa em ES Modules; comandos de navegação, preferências e busca delegam a ações existentes, sem regras de domínio e sem consulta à rede. |
| `notification-flyout.js` | Diálogo global acessível para alertas críticos e informativos do Cockpit; anexado ao `body`, restaura foco, persiste leitura pela callback injetada e delega ações contextuais ao composition root, sem regras financeiras. Ver [[specs/alertas-cockpit]]. |
| `transaction-kind.js` | Predicados de tipo de lançamento. |
| `labels.js` | Labels de domínio usados pela interface. |
| `month-picker.js` | Popover reutilizável de seleção de mês. |
| `asset-autocomplete.js` | Catálogo local derivado das posições do usuário para sugerir e reutilizar ativos sem impedir digitação livre. |
| `decision-modal.js` | Modal reutilizável para decisões, confirmações explícitas e pequenos formulários. |
| `theme-utils.js` | Persistência local e aplicação do tema visual. |
| `privacy-utils.js` | Persistência local e aplicação do modo de ocultação de valores. |
| `instructions-content.js` | Conteúdo estático, offline e versionado da central de ajuda. Ver [[instrucoes-app]]. |
| `app-state.js` | Fábrica do estado inicial e reset puro dos dados de sessão, sem singleton, DOM ou API. |
| `loans-view.js` | Cadastro recolhido sob demanda, acompanhamento de pagamentos e barra compacta de quitação; estudos no Efeito Borboleta; sem regra financeira no navegador. Ver [[specs/emprestimos-quitacao]]. |
| `app-data-loader.js` | Coordenação dos carregamentos compartilhados por dependências explícitas e acesso tardio às views; o boot e o Cockpit mantêm somente recortes mensais, sem históricos integrais ou pagamentos globais. |
| `bank-logos.js` | Catálogo e resolvedor compartilhado de logos de instituições e bandeiras, com normalização, aliases e fallback visual. Ver [[specs/bank-logos]]. |

Os assets normalizados do catálogo ficam em `web/assets/banks/` e `web/assets/bandeiras/`, com nomes ASCII minúsculos. Contas e Cartões reutilizam o mesmo resolvedor; Cartões também exibem a bandeira quando catalogada.

**Fundação v2 implementada, com adoção progressiva do virtualizador:** os gráficos existentes usam ApexCharts 4.7.0 vendorizado por meio de `chart-adapter.js`; máscaras monetárias usam IMask 7.6.1 vendorizado por meio de `input-mask.js`; e a Command Palette nativa (`command-palette.js`) oferece experiência equivalente ao padrão cmdk sem React. [[specs/frontend-fundacao-v2]] acompanha a integração ainda planejada de Faturas e Histórico de Operações ao virtualizador compartilhado de listas de altura fixa. O frontend continua sem framework, bundler ou download de CDN. Ver [[adr/0013-dependencias-frontend-v2]].

**Views funcionais já extraídas:**

| Módulo | Responsabilidade |
|---|---|
| `auth-view.js` | Login, cadastro, logout e recuperação de senha. |
| `user-admin-view.js` | Preferências de usuário, tema, SMTP, IA, Mais Retorno, ativação/perfil do Consultor, limpeza e exclusão. |
| `classifications-view.js` | Categorias, subcategorias e tags. |
| `limits-view.js` | Limites de gastos; mês inicial de vigência editável e atualização recorrente sem apagar o histórico; aba Objetivos com Reserva de Emergência, atualização manual, cobertura e comparação ApexCharts com linha do valor planejado e cenários conservador/com rendimento usando os mesmos aportes. |
| `reports-view.js` | Fachada compatível e coordenação de Relatórios: compõe subviews uma vez, delega demonstrativo/evolução e monta rankings extensos diretamente pela janela virtual, com detalhe sob demanda. |
| `report-statement.js` | Controles, consulta assíncrona, estados e apresentação imprimível do demonstrativo; consome agregações Python sem regra financeira local. |
| `report-evolution.js` | Drawer, consulta, formatação e ciclo de vida do ApexCharts da evolução; descarta respostas obsoletas, destrói instância ao fechar e não calcula SMA/fallback. |
| `imports-view.js` | Upload, download de modelo e resultado da importação. |
| `cockpit-view.js` | Resumo, saldos, planejamento, dívidas, portfólio e alertas; registra sub-views de Calendário, Tendências e Saúde Financeira. |
| `financial-health-view.js` | Aba **Saúde Financeira** do Cockpit: score/gauge, pilares, Paz Financeira e consolidado do diagnóstico. |
| `trends-view.js` | Aba **Tendências** do Cockpit: gráfico mês a mês, Budget x Realizado e achados local. |
| `consultor-view.js` | Aba **Consultor** do Cockpit: seletor fechado de análises, execução sob demanda, período condicional para ralos, histórico, vencimentos e atrasos, com renderização de tabelas markdown nas respostas. |
| `accounts-view.js` | Contas: cadastro, edição, arquivamento, restauração. |
| `cards-view.js` | Cartões: cadastro, faturas, pagamento, conciliação e identificação visual do cartão no formulário de lançamento. |
| `portfolio-view.js` | Ativos: posições, histórico, resgate e encerramento; libera gráficos, overlays e DOM dinâmico ao sair, reutiliza fábricas de linha agrupadas e formata somente a janela virtual visível. |
| `portfolio-lifecycle.js` | Política de reaproveitamento do snapshot e limpeza seletiva do DOM dinâmico do Portfólio. |
| `transactions-view.js` | Lançamentos: formulário, recorrência, parcelas, câmbio e identificação visual/sincronizada da conta no destino do lançamento. |
| `transaction-balance-chart.js` | Renderização ApexCharts da evolução mensal de saldos do Extrato. |
| `transaction-list.js` | Coordenação de busca, filtros e renderização da lista mensal. |
| `transaction-form.js` | Comportamento base do formulário e prévia cambial fornecida pelo backend. |
| `transaction-investment-form.js` | Campos, estado condicional e assistência próprios dos aportes. |
| `classification-suggestion.js` | Sugestão local compartilhada pelos formulários de Contas e Cartões. |
| `operation-history-view.js` | Histórico de Operações: filtros, busca, agrupamentos e paginação. |
| `simulations-view.js` | Efeito Borboleta: abas Receitas/Despesas e Empréstimos; formulários e renderização dos estudos calculados pelo backend. |
| `load-policy.js` | Política compartilhada de cache curto, invalidação, chave contextual e deduplicação de requisições em andamento. |
| `webllm-client.js` / `webllm-worker.js` | Cliente e worker WebLLM: verificam, preparam e removem o cache do modelo do perfil do navegador, e executam inferência local sem transferir pesos ao servidor. |
| `transaction-slice-loader.js` | Coordena lançamentos/projeção por conta+mês com até quatro snapshots recentes e requisições independentes por chave; revisão invalida respostas anteriores a mutações/logout. |
| `transaction-reconciliation.js` | Aplica a resposta confirmada à lista imediatamente, protege clique duplicado e recarrega saldos sem aguardar Cockpit ou histórico global. |
| `transaction-refresh.js` | Confirmação imediata de salvar/excluir, recarga prioritária da fatia e atualização auxiliar de contas/histórico protegida por revisão e sessão. Cockpit é invalidado para a próxima entrada. |
| `instructions-view.js` | Central de ajuda: busca, grupos, tópicos expansíveis, links internos e botões contextuais `?` no header. Ver [[instrucoes-app]]. |

> [!tip] Regra de fronteira
> A interface orquestra formulários, listas e navegação. **Regras financeiras, validações de propriedade e cálculo de saldo ficam no núcleo Python.** Ver [[adr/0002-modularizacao-frontend]].

### API local (`app.py`)

Responsabilidades:
- Servir o frontend estático.
- Expor endpoints JSON.
- Ler corpo JSON e uploads multipart.
- Controlar sessão por cookie.
- Exigir usuário autenticado nas rotas financeiras.
- Converter erros de domínio em respostas HTTP.
- Exigir e validar `Host` e `Origin` em mutações contra `APP_URL`, hosts locais e listas CSV opcionais em `APP_ALLOWED_HOSTS`/`APP_ALLOWED_ORIGINS`.

#### Configuração de origem e rede

| Variável | Uso |
|---|---|
| `APP_HOST` | Interface de escuta do servidor. Padrão: `127.0.0.1`; modo LAN usa `0.0.0.0`. |
| `APP_PORT` | Porta HTTP local. Padrão: `8010`. |
| `APP_URL` | URL pública esperada do app; entra na lista de origens/hosts permitidos e define cookie `Secure` quando usa HTTPS. |
| `APP_ALLOWED_HOSTS` | CSV de hosts adicionais aceitos. Entradas sem porta também aceitam a porta padrão configurada. |
| `APP_ALLOWED_ORIGINS` | CSV de origens adicionais aceitas. Entradas sem esquema assumem `http://`; entradas sem porta assumem `APP_PORT`. |
| `AI_ALLOW_PRIVATE_ENDPOINTS` | Quando `true`, permite que a URL base de IA resolva para IPs privados/loopback/link-local. Padrão: rejeitado. Exige também uma allowlist explícita. |
| `AI_ALLOWED_LOCAL_HOSTS` | CSV opcional de hostnames locais permitidos além da validação de IP (exige `AI_ALLOW_PRIVATE_ENDPOINTS=true`). |
| `AI_ALLOWED_LOCAL_ENDPOINTS` | CSV opcional de endpoints locais no formato `host:port` ou `ip:port` (exige `AI_ALLOW_PRIVATE_ENDPOINTS=true`). Preferencialmente com porta, para não abrir toda a rede local. |

O modo local mantém `APP_HOST=127.0.0.1` e permite HTTP. Hosts e origens não locais não possuem defaults específicos de uma instalação: devem ser fornecidos pelo operador em `APP_URL`, `APP_ALLOWED_HOSTS` e `APP_ALLOWED_ORIGINS`. O modo rede/LAN dos pacotes usa `APP_HOST=0.0.0.0`, detecta o IP local e preenche essas variáveis em tempo de execução; esse modo é adequado apenas para redes confiáveis. Quando essa exposição usa HTTP, a inicialização emite um alerta não bloqueante. Acesso remoto deve ficar atrás de reverse-proxy com HTTPS.

#### Rotas — Autenticação e Perfil

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/app-info` | Metadados públicos do app, incluindo nome e versão atual. |
| `GET` | `/api/latest-version` | Versão local e versão mais recente publicada no site oficial, com indicação de atualização disponível. |
| `GET` | `/api/me` | Dados do usuário autenticado. |
| `POST` | `/api/register` | Cadastro de novo usuário, limitado persistentemente por origem antes da criação. |
| `POST` | `/api/login` | Login com e-mail e senha. |
| `POST` | `/api/logout` | Encerra a sessão. |
| `POST` | `/api/password-reset/request` | Solicita código de recuperação. |
| `POST` | `/api/password-reset/confirm` | Confirma código e redefine senha. |
| `POST` | `/api/me/email` | Altera e-mail do usuário. |
| `POST` | `/api/me/password` | Altera senha do usuário. |
| `POST` | `/api/me/clear-launches` | Apaga todos os lançamentos do usuário. |
| `DELETE` | `/api/me` | Exclui conta do usuário autenticado. |
| `GET` | `/api/email-config` | Retorna status e remetente da configuração SMTP do usuário autenticado. |
| `POST` | `/api/email-config` | Salva configuração SMTP criptografada do usuário autenticado. |

#### Rotas — Contas-correntes → [[contas-correntes]]

| Método | Rota |
|---|---|
| `GET` | `/api/checking-accounts` |
| `GET` | `/api/checking-accounts?status=archived` |
| `POST` | `/api/checking-accounts` |
| `PUT` | `/api/checking-accounts/{id}` |
| `DELETE` | `/api/checking-accounts/{id}` |
| `POST` | `/api/checking-accounts/{id}/restore` |

#### Rotas — Lançamentos → [[lancamentos]]

| Método | Rota |
|---|---|
| `GET` | `/api/transactions` |
| `POST` | `/api/transactions` |
| `PUT` | `/api/transactions/{id}` |
| `DELETE` | `/api/transactions/{id}` |
| `PUT` | `/api/transactions/{id}/reconciliation` |
| `GET` | `/api/exchange-rate?currency={origem}&target_currency={destino}&date={data}&amount={valor}&transfer_rate={cotacao_opcional}` |
| `GET` | `/api/classification-suggestion?description={texto}&group_type={grupo}&source={origem}&source_id={id}` |

#### Rotas — Cartões de Crédito → [[cartoes]]

| Método | Rota |
|---|---|
| `GET` | `/api/credit-cards` |
| `GET` | `/api/credit-cards?status=archived` |
| `POST` | `/api/credit-cards` |
| `PUT` | `/api/credit-cards/{id}` |
| `DELETE` | `/api/credit-cards/{id}` |
| `POST` | `/api/credit-cards/{id}/restore` |
| `GET` | `/api/credit-card-invoice` |
| `GET` | `/api/credit-card-transactions` |
| `POST` | `/api/credit-card-transactions` |
| `PUT` | `/api/credit-card-transactions/{id}` |
| `DELETE` | `/api/credit-card-transactions/{id}` |
| `PUT` | `/api/credit-card-transactions/{id}/invoice` |
| `PUT` | `/api/credit-card-transactions/{id}/reconciliation` |
| `GET` | `/api/credit-card-payments` |
| `POST` | `/api/credit-card-invoice/pay` |

#### Rotas — Categorias e Tags → [[categorias-tags-gestao]]

| Método | Rota |
|---|---|
| `GET/POST` | `/api/categories` |
| `PUT/DELETE` | `/api/categories/{id}` |
| `POST` | `/api/subcategories` |
| `PUT/DELETE` | `/api/subcategories/{id}` |
| `GET/POST` | `/api/tags` |
| `PUT/DELETE` | `/api/tags/{id}` |

#### Rotas — Limites de Gastos → [[limites-gastos]]

| Método | Rota |
|---|---|
| `GET` | `/api/spending-limits` |
| `POST` | `/api/spending-limits` |
| `PUT` | `/api/spending-limits/{id}` |
| `DELETE` | `/api/spending-limits/{id}` |

`GET /api/spending-limits?month=AAAA-MM` inclui o consumo da competência agregado por categoria/subcategoria no SQLite, sem depender das listas detalhadas do frontend.

#### Rotas — Objetivos Financeiros → [[specs/objetivos-financeiros]]

| Método | Rota |
|---|---|
| `GET/POST` | `/api/financial-goals` |
| `PUT/DELETE` | `/api/financial-goals/{id}` |
| `GET/POST` | `/api/financial-goals/{id}/movements` |
| `POST` | `/api/financial-goals/{id}/reset-annual-provision` | Zera o saldo manual com histórico preservado, avança o ciclo e remove vínculos de investimentos sem saldo. |
| `GET/POST` | `/api/financial-goals/{id}/funding-sources` |
| `DELETE` | `/api/financial-goals/{id}/funding-sources/{link_id}` |
| `GET` | `/api/financial-goals/emergency-reserve` |
| `GET` | `/api/financial-goals/overview` | Fornece objetivos e Reserva de Emergência sobre um snapshot compartilhado do Portfólio. |
| `GET` | `/api/financial-goals/funding-options` | Lista investimentos consolidados disponíveis para vínculo, um item por ativo, montados em `financial_goals.py`. |

### Empréstimos e quitação

| Método | Rota | Responsabilidade |
|---|---|---|
| `GET/POST` | `/api/loans` | Listar e cadastrar empréstimos manuais. |
| `GET` | `/api/loans?include_archived=true` | Incluir contratos arquivados na leitura do histórico; a consulta padrão permanece limitada aos não arquivados. |
| `PUT/DELETE` | `/api/loans/{id}` | Atualizar ou excluir definitivamente o contrato, validando senha e preservando lançamentos da conta. |
| `POST` | `/api/loans/{id}/archive` | Arquivar contrato e preservar seu histórico e vínculos. |
| `POST` | `/api/loans/{id}/payments` | Rota compatível para associar lançamento de conta existente, sem duplicá-lo; o fluxo principal também aceita `loan_id` ao criar/editar uma despesa avulsa em Lançamentos. |
| `POST` | `/api/loans/simulate` | Calcular estudo de quitação integral usando o principal estimado e comparação CDI pelo mesmo valor, ou projeção de amortização Price/SAC com comparação opcional; nenhum cenário é persistido. |
| `POST` | `/api/loans/simulate-strategy` | Comparar avalanche/bola de neve dentro de uma moeda; planos indexados consultam fatores oficiais fora de transações SQLite e usam a taxa acumulada dos últimos doze meses publicados como premissa futura estimada. |
| `GET/POST` | `/api/revolving-loans` | Consultar/cadastrar acompanhamento manual de cheque especial; cartões rotativos são criados pelo fluxo de pagamento parcial da fatura. |
| `PUT` | `/api/revolving-loans/{id}` | Revisar saldo/data-base, taxa e capitalização, preservando histórico de condições. |
| `POST` | `/api/revolving-loans/{id}/close` | Encerrar como quitação, troca ou arquivamento sem criar movimentos financeiros. |
| `POST` | `/api/revolving-loans/simulate` | Simular pagamentos rotativos por data e comparar opcionalmente uma proposta Price, sem persistir o cenário. |

O domínio fica em `loans.py`; `loans` guarda contratos e `loan_payment_links` referencia lançamentos da conta e indica se o pagamento já foi reconhecido. Lançamentos não conciliados permanecem pendentes sem reduzir o contrato; conciliá-los reconhece o pagamento uma única vez. Edição, reclassificação, desconciliação, estorno e exclusão invalidam o vínculo e marcam revisão manual. `cockpit_notifications.py` emite lembrete crítico no dia do vencimento, com navegação para Gestão → Empréstimos e Financiamentos.

`GET /api/loans` também retorna, sem persistência adicional, principal e custo futuro estimados pelo cálculo Price ou SAC selecionado quando a taxa mensal está disponível; a interface os apresenta separados do compromisso nominal. `GET /api/loans?include_archived=true` alimenta a aba Histórico com contratos arquivados; contratos quitados são identificados pela ausência de parcelas restantes. O histórico preserva a exibição de pagamentos conciliados e pendentes, sem alterar lançamentos ou vínculos. Contratos arquivados com compromisso em aberto são explicitamente identificados como não quitados. Para contratos indexados, `loans.py` consulta via `portfolio.py` as observações oficiais dos últimos doze meses publicados para construir a taxa equivalente mensal dos períodos futuros, identificando-a como estimativa. Um pagamento conciliado posterior à data-base do principal marcado no contrato oculta o valor salvo como saldo atual e bloqueia novas projeções indexadas até revisão manual de principal e data-base com o demonstrativo do credor; nenhum schema ou lançamento é alterado por essa revisão.

O endpoint de estudo individual aceita a comparação CDI. O domínio consulta a última taxa diária publicada da série CDI, anualiza pela convenção de 252 dias úteis e converte para taxa mensal equivalente constante até o prazo-base original. Exibe a data da observação e identifica a projeção como cenário hipotético, não previsão. Compara a economia nominal estimada de juros com o rendimento bruto acumulado dos mesmos aportes hipotéticos; impostos, IOF, tarifas e liquidez do produto não são modelados. Falha de consulta ao CDI não invalida o cálculo da quitação.

O formulário do estudo individual primeiro separa **Quitar agora** de **Amortizar**. A primeira opção calcula o principal Price/SAC estimado ou usa o principal atualizado do contrato indexado, simula o custo financeiro futuro evitado (juros e correção quando aplicável) e investe hipoteticamente o mesmo valor a 100% CDI pelo prazo restante. A segunda revela os campos de pagamentos adicionais e mantém o comparativo CDI opcional.

`revolving_loans.py` mantém saldos rotativos, histórico de premissas, cálculos e vínculos a pagamentos de conta já existentes. O schema `20010` adiciona `revolving_loans`, `revolving_loan_terms_history` e `revolving_loan_payment_links`. Pagamentos de conta só são reconhecidos após conciliação. O pagamento parcial em Cartões reutiliza o residual existente para iniciar/atualizar um único contrato por cartão. A via é de mão única: Empréstimos consulta e monitora; não cria, altera ou exclui lançamentos de conta/cartão. Os rotativos entram nas estratégias avalanche/bola de neve e têm estudo individual determinístico no Efeito Borboleta. A ação do alerta de troca prepara um rascunho Price editável com moeda e saldo estimado do rotativo; ao salvar, marca o lembrete como lido e remove a ação repetida. A validação completa da V1 segue pendente, conforme [[specs/emprestimos-quitacao]].

As projeções são calculadas em centavos por `financial_goals.py`. O saldo reservado combina movimentações manuais e valores atuais em BRL dos ativos de investimento consolidados vinculados; o frontend recebe cenários já discriminados e limita-se a renderizar o gráfico ApexCharts. Movimentações de objetivo não alteram automaticamente contas ou investimentos.

#### Rota — Busca Global → [[specs/frontend-modularizacao]]

| Método | Rota |
|---|---|
| `GET` | `/api/global-search?q={termo}&limit={1-50}&offset={n}` |

#### Rotas — Simulações → [[efeito-borboleta]]

| Método | Rota |
|---|---|
| `POST` | `/api/simulations/butterfly-effect` |

#### Rotas — Investimentos e Portfólio → [[investimentos-portfolio]]

| Método | Rota |
|---|---|
| `GET` | `/api/portfolio` |
| `GET` | `/api/portfolio/events` |
| `GET` | `/api/portfolio/returns` |
| `GET` | `/api/portfolio/fund-quote?cnpj={cnpj}` |
| `POST` | `/api/portfolio/positions` |
| `PUT` | `/api/portfolio/positions/{id}` |
| `DELETE` | `/api/portfolio/positions/{id}` |
| `POST` | `/api/portfolio/redeem` |
| `POST` | `/api/portfolio/preview` (prévia analítica autenticada, sem gravação) |
| `POST` | `/api/portfolio/close` |
| `PUT` | `/api/portfolio/value` |
| `DELETE` | `/api/portfolio/value` |
| `PUT` | `/api/portfolio/allocation-goals` |

#### Rotas — Cockpit e Relatórios → [[relatorios]]

| Método | Rota |
|---|---|
| `GET` | `/api/cockpit?month=AAAA-MM` |
| `GET` | `/api/cockpit/calendar` |
| `GET` | `/api/cockpit/notifications` |
| `POST` | `/api/cockpit/notifications/mark-seen` |
| `GET` | `/api/reports/tags?month=AAAA-MM` |
| `GET` | `/api/reports/overview?month=AAAA-MM` |
| `GET` | `/api/reports/open-debts?month=AAAA-MM&account_ids=1,2&card_ids=3&currency=BRL` |
| `GET` | `/api/reports/statement?month=AAAA-MM&account_ids=1,2&card_ids=3&currency=BRL` |
| `GET` | `/api/reports/category-evolution?category_id={id}&subcategory_id={id}&period={periodo}` |

#### Rotas — Tendências e IA → [[tendencias-saude-financeira]]

| Método | Rota |
|---|---|
| `GET` | `/api/financial-health-trends?month=AAAA-MM` |
| `GET` | `/api/ai-settings[?provider=slug]` — retorna a configuração ativa ou o perfil salvo do provedor selecionado, sem segredo. |
| `PUT` | `/api/ai-settings` |
| `GET` | `/api/ai-execution-settings` |
| `PUT` | `/api/ai-execution-settings` |
| `POST` | `/api/financial-health-trends/ai-summary` |
| `POST` | `/api/financial-health-trends/prepare-local-summary` |

#### Rotas — Consultor → [[specs/consultor]]

| Método | Rota |
|---|---|
| `GET` | `/api/consultor/config` |
| `POST` | `/api/consultor/config` |
| `GET` | `/api/consultor/perfil-complementar` |
| `POST` | `/api/consultor/perfil-complementar` |
| `DELETE` | `/api/consultor/perfil-complementar` |
| `POST` | `/api/consultor/analyze` |
| `POST` | `/api/consultor/prepare-local` |
| `POST` | `/api/consultor/complete-local` |
| `GET` | `/api/consultor/history` |
| `DELETE` | `/api/consultor/history` |

#### Rotas — Preferências e integrações opt-in → [[preferencias-abas]]

| Método | Rota |
|---|---|
| `GET` | `/api/mais-retorno-config` |
| `PUT` | `/api/mais-retorno-config` |

#### Rotas — Backup e restauração → [[specs/backup-restauracao]]

| Método | Rota | Responsabilidade |
|---|---|---|
| `GET` | `/api/backup/settings` | Política e último estado, sem senha. |
| `PUT` | `/api/backup/settings` | Valida e salva política global e senha lembrada opcional. |
| `POST` | `/api/backup/run` | Executa cópia online e gera pacote autenticado. |
| `POST` | `/api/backup/validate` | Valida e prepara o pacote em área temporária, sem alterar o ambiente. |
| `POST` | `/api/backup/restore` | Confirma o token efêmero, cria salvaguarda e promove o ambiente restaurado. |

#### Rotas — Score de Saúde Financeira → [[score-saude-financeira]]

| Método | Rota |
|---|---|
| `GET` | `/api/financial-health-score?month=AAAA-MM` |
| `GET` | `/api/financial-health-score/history?months={1-36}` |

#### Rotas — Histórico de Operações → [[historico-operacoes]]

| Método | Rota |
|---|---|
| `GET` | `/api/operation-logs` |
| `GET` | `/api/operation-logs/{id}` |

#### Rotas — Importação → [[importacao-dados]]

| Método | Rota |
|---|---|
| `POST` | `/api/import/legacy-transactions` — parsing e prévia (`preview=true`) de `.xls`, `.csv`, `.ofx` e `.qfx`; confirmação seletiva (`preview_rows`). A prévia inclui descrição original e editável e opções existentes de classificação para a revisão. |
| `POST` | `/api/import/system-template` — parsing e prévia de modelo; confirmação seletiva, aprendizado por conta/cartão em linhas importadas ou duplicidades revalidadas e ignoradas, e opções existentes de classificação. |
| `GET` | `/api/import/template` |

---

### Núcleo da aplicação (`financeiro/`)

Utilitários puros compartilhados preservam as fronteiras funcionais: `money.py` trata centavos e arredondamento; `calendar_rules.py`, datas e meses; `identifiers.py`, IDs positivos; e `recurrence.py`, frequências e avanço de ocorrências. Eles não acessam SQLite nem conhecem erros dos módulos consumidores. Ver [[specs/utilitarios-dominio]].

| Módulo | Responsabilidade |
|---|---|
| `database.py` | Fachada pública: fábrica de conexões (`get_connection`), inicialização (`initialize_database`) e helpers transversais (`row_to_dict`). Não contém mais SQL de schema, migração física nem manutenção de cache. |
| `database_config.py` | Constantes transversais de configuração SQLite, como `SQLITE_BUSY_TIMEOUT_MS`. |
| `database_maintenance.py` | Rotinas operacionais do `quote_cache`: poda de entradas expiradas e compactação condicional. Ver [[specs/manutencao-cache-cotacoes]]. |
| `database_compatibility.py` | Normalizações históricas do schema legado 1.x aplicadas apenas à cópia de trabalho da migração. |
| `database_schema.py` | Descrição canônica do baseline v2 e da versão atual: tabelas, constraints e índices. Oferece `create_baseline_schema`, `create_baseline_tables` e `create_baseline_indexes`. |
| `database_migrations.py` | Orquestração física e recuperável da migração legada e registro/aplicação transacional das migrações incrementais pós-baseline. |
| `money.py` | Conversões monetárias puras, escala de centavos, arredondamento e divisão exata de parcelas. Ver [[specs/utilitarios-dominio]]. |
| `calendar_rules.py` | Normalização ISO e aritmética pura de datas, meses e fins de mês. Ver [[specs/utilitarios-dominio]]. |
| `identifiers.py` | Parsing puro de identificadores inteiros positivos obrigatórios e opcionais. Ver [[specs/utilitarios-dominio]]. |
| `recurrence.py` | Vocabulário compartilhado de séries/frequências e cálculo das ocorrências. Ver [[specs/utilitarios-dominio]]. |
| `auth.py` | Usuários, hashes, sessões, recuperação de senha. Ver [[seguranca-autenticacao]], [[recuperacao-senha]]. |
| `accounts.py` | Contas-correntes, saldos e arquivamento. Ver [[contas-correntes]]. |
| `transactions.py` | Lançamentos, transferências, tags, câmbio, recorrência/parcelamento e conciliação. Ver [[lancamentos]]. |
| `exchange_rates.py` | Cálculo decimal da prévia cambial entre moedas e do valor de destino. Ver [[lancamentos]]. |
| `categories.py` | Categorias, subcategorias, tags e bloqueios de exclusão. Ver [[categorias-tags-gestao]]. |
| `classification_suggestions.py` | Normalização de descrições e sugestão local por histórico exato indexado. Ver [[classificacao-assistida]]. |
| `credit_cards.py` | Cartões, faturas mensais, transações e pagamentos. Ver [[cartoes]]. |
| `credit_card_invoice.py` | Consulta agregada e serialização do recorte de fatura/histórico visual limitado. Ver [[cartoes]]. |
| `spending_limits.py` | Metas recorrentes e consumo mensal agregado por categoria/subcategoria, incluindo competência de faturas e exclusão do pagamento agregado. Ver [[limites-gastos]]. |
| `financial_goals.py` | Objetivos, provisões, livro de movimentações manuais, projeções, cobertura, Reserva de Emergência e exclusividade de origens. Ver [[specs/objetivos-financeiros]]. |
| `loans.py` | Contratos, vínculo de pagamentos existentes, alertas de revisão e simulações Price/SAC/avalanche/bola de neve. Ver [[specs/emprestimos-quitacao]]. |
| `revolving_loans.py` | Acompanhamento de cheque especial e rotativo de cartão, capitalização de juros, histórico de saldo/condições e vínculos a pagamentos existentes conciliados. Ver [[specs/emprestimos-quitacao]]. |
| `global_search.py` | Busca histórica autenticada e paginada em lançamentos de contas/cartões, isolada por usuário e executada sob demanda pela Command Palette. |
| `http_routes.py` | Tabela declarativa e resolução de rotas, independente do transporte HTTP. Ver [[specs/desconcentracao-arquitetura-v2]]. |
| `cockpit.py` | Agregações de domínio do resumo mensal do Cockpit com `SUM`, `COUNT` e `GROUP BY` no SQLite, fora do adaptador HTTP e sem materializar lançamentos detalhados. |
| `cockpit_notifications.py` | Motor desacoplado de notificações financeiras: compila limites, saldo projetado, contas/faturas vencidas, maturidades e eventos semanais; cruza informativos com `notification_reads` sem depender do snapshot mensal ou de rede para maturidades. Ver [[specs/alertas-cockpit]]. |
| `open_debts.py` | Leitura consistente e agregação de parcelas em aberto, por usuário e moeda, compartilhada entre `/api/cockpit` (`open_debts`) e Relatórios. Conciliação liquida parcela de conta; registro de pagamento encerra fatura. Inclui vencidas e comparação de competência atual/anterior para o indicador do Cockpit, sem reconstrução histórica, rede ou escrita. |
| `balance_projections.py` | Saldos conciliados/projetados e reservas de faturas; a projeção detalhada atende o Extrato, enquanto o Cockpit usa uma consolidação por moeda agregada diretamente no SQLite, sem materializar históricos. |
| `portfolio.py` | API pública e composição do Portfólio; mantém CRUD, adaptação dos provedores e aplicação de cotações de mercado/fundos. Delega transporte/cache, valorização por data e série histórica. Resgates e encerramentos preparam posições fora da escrita e revalidam entradas locais na transação, sem recotação. Ver [[investimentos-portfolio]]. |
| `portfolio_positions.py` | Identidade, auxiliares de lotes/FIFO e leituras locais compartilhadas: entradas da carteira e vencimentos abertos de renda fixa filtrados no SQLite; histórico de resgates por conexão recebida. Não contém CRUD completo nem consultas externas. |
| `portfolio_quotes.py` | Transporte HTTPS/JSON com contexto TLS verificado compartilhado, cache SQLite, caches em memória de cotações/câmbio, locks, TTL, expurgo/LRU e fallback vencido. Erros de certificado falham de forma segura, sem retry que desative validação. Dependências injetadas sem importar a fachada; normalização de provedores permanece em `portfolio.py`. |
| `portfolio_events.py` | Deduplicação dos ativos elegíveis, consulta, parsing e estimativa bruta de eventos futuros; usa B3 para proventos e eventos societários de ativos brasileiros, Nasdaq para internacionais e Yahoo Finance como fallback, com transporte/cache injetados e quantidade aberta atual. |
| `market_calendar.py` | Download limitado e TLS-verificado da planilha nacional ANBIMA, parsing pelo leitor XLS interno, atualização anual transacional e consulta do calendário local de dias sem liquidação; não usa BrasilAPI. |
| `portfolio_valuation.py` | `PositionValuation`: valor por data de renda fixa/poupança, impostos, custódia, aniversários, variação diária e fatores mensais compartilhados. Sem SQL/HTTP; recebe provedores e relógio na composição. |
| `portfolio_returns.py` | `PortfolioReturns`: série mensal por moeda, baseline e benchmarks CDI/IPCA; recebe valorização por data e carregador opcional da carteira, sem duplicar juros/impostos. Caches de fatores locais à chamada. |
| `portfolio_snapshots.py` | Repositório idempotente de snapshots mensais por ativo; somente SQLite, sem cálculo financeiro ou chamadas externas. |
| `portfolio_calculations.py` | Agregações, normalizações e cálculos puros do Portfólio. |
| `portfolio_presentation.py` | Modelos financeiros de leitura para posições/fontes, agregados, cabeçalhos, composição e metas; prévias de resgate e soma de metas. Centavos/Decimal, sem SQL ou rede. |
| `financial_health.py` | Núcleo analítico do Score de Saúde Financeira: cálculo atômico dos pilares, lista `pilares`, Paz Financeira e função de histórico com validação de `months` (1-36). Ver [[score-saude-financeira]]. |
| `trends.py` | Núcleo local de Tendências e Achados: série mensal, Budget x Realizado, achados estruturados, eventos pontuais, assinaturas/serviços recorrentes, confiança e resumo determinístico. Ver [[tendencias-saude-financeira]]. |
| `ai_endpoint_security.py` | Fronteira anti-SSRF para endpoints de IA configuráveis: validação de esquema, hostname, IP resolvido, bloqueio de redirecionamentos e opt-in por env para endpoints privados. Ver [[specs/seguranca-ai-ssrf]], [[adr/0015-ssrf-ai-endpoints]]. |
| `ai_summary.py` | Reescrita opcional do resumo por IA com payload minimizado, timeout curto e fallback para resumo local. Valida o endpoint via `ai_endpoint_security` antes de cada chamada. Ver [[tendencias-saude-financeira]]. |
| `consultor.py` | Fachada pública, composição dos contextos, execução e pós-processamento das respostas; reexports compatíveis de catálogo, configurações, contexto e histórico. Ver [[specs/consultor]]. |
| `consultor_settings.py` | Configuração, consentimento, sincronização com IA geral e perfil complementar criptografado por usuário; delega expurgo ao histórico. |
| `consultor_catalog.py` | Catálogo fechado, perfis educacionais, períodos, validações de seleção, prompts e estrutura de resposta; sem persistência ou transporte. |
| `consultor_errors.py` | Definição única de `ConsultorError`, reexportada pela fachada e compartilhada por catálogo/configurações sem importações circulares. |
| `consultor_provider.py` | Mensagens minimizadas, payloads dos provedores e transporte HTTP; dependências injetáveis e erros traduzidos pela fachada. Valida o endpoint via `ai_endpoint_security` e bloqueia redirecionamentos. Sem acesso ao SQLite. |
| `consultor_context.py` | Builders dos nove contextos, agregação e compactação dos dados e formatação monetária de borda; reutiliza serviços de domínio e posições recebidas. Inclui compromissos de objetivos/empréstimos e linha do tempo de 90 dias por moeda para faturas abertas e lançamentos futuros em contas de liquidez/carteira digital, mantendo contas de investimento separadas. Não acessa configuração, histórico ou transporte de IA. |
| `consultor_history.py` | Persistência/listagem/expurgo das análises, quota diária e cooldown de falhas, isolados do executor e da configuração. Ver [[specs/consultor]]. |
| `imports.py` | Orquestração do fluxo de importação: prévia, validação, deduplicação, aprendizado de ajustes e persistência de arquivos externos legados e planilhas modelo. Ver [[importacao-dados]], [[desacoplamento-importacao-parsers]]. |
| `import_utils.py` | Utilitários puros compartilhados pela importação: normalização de chave, data, valor monetário e exceção `ImportError`. |
| `import_parsers.py` | Leitura de formatos tabulares (`.xls`, `.xlsx`, `.csv`) e helpers de cabeçalho/célula. Sem acesso ao banco. Ver [[importacao-dados]], [[desacoplamento-importacao-parsers]]. |
| `import_ofx.py` | Leitura de extratos `.ofx`/`.qfx`. Sem acesso ao banco. Ver [[importacao-dados]], [[desacoplamento-importacao-parsers]]. |
| `import_templates.py` | Geração de modelos `.xlsx` do sistema. Sem acesso ao banco. Ver [[importacao-dados]], [[desacoplamento-importacao-parsers]]. |
| `import_adjustments.py` | Aprendizado local de correções importadas ou explicitamente ignoradas como duplicidade, isolado por usuário, conta/cartão, descrição original normalizada e tipo. |
| `xlsx_security.py` | Fronteira defensiva dos pacotes XLSX: valida o contêiner ZIP, limita expansão e compressão, normaliza caminhos internos e faz leituras limitadas antes do parsing XML, sem persistência. Ver [[importacao-dados]]. |
| `operation_logs.py` | Auditoria funcional das operações do usuário. Ver [[historico-operacoes]]. |
| `emailer.py` | Envio SMTP do código de recuperação de senha. Ver [[recuperacao-senha]]. |
| `secure_config.py` | Armazenamento criptografado da configuração SMTP local, segredos de IA e chaves de integrações por usuário em `secure_configs`, com compatibilidade para arquivos `.enc` legados. Ver [[recuperacao-senha]], [[tendencias-saude-financeira]], [[specs/preferencias-abas]]. |
| `backup_settings.py` | Política única da instalação, autorização do usuário ativo mais antigo, validação de diretório/retenção, vencimento e senha lembrada em `secure_configs`. Ver [[specs/backup-restauracao]]. |
| `backup_service.py` | Cópia SQLite online, manifesto/hashes, envelope AES-256-GCM incremental, retenção autenticada, validação temporária e promoção restaurável. |
| `backup_coordination.py` | Gate leitor/escritor do processo HTTP: preserva requisições concorrentes no uso normal e concede acesso exclusivo à promoção de uma restauração. |
| `version_check.py` | Consulta a landing page oficial por nova versão, compara com a versão local e mantém cache de 1h. Ver [[alerta-nova-versao]]. |
| `outbound_json.py` | Fronteira compartilhada para leitura limitada de JSON externo; valida tamanho declarado e efetivo antes de decodificar, com limites por integração. Ver [[specs/seguranca-transporte-externo]]. |
| `calendar.py` | Cálculo offline da aba **Calendário** do Cockpit: contas a receber/pagar atrasadas e vencimentos de renda fixa em 30 e 60 dias, sem montar ou valorar a carteira. Ver [[specs/cockpit-calendario]]. |
| `simulations.py` | Validação e projeção comparativa, sem persistência, de cenários hipotéticos do Efeito Borboleta. Ver [[efeito-borboleta]]. |
| `reports.py` | Relatório por tag agregado no SQLite e demonstrativo mensal com KPIs, média diária, ranking, distribuição, composição, percentuais, série diária e detalhes separados por moeda nativa. Reutiliza `open_debts.py`; autenticação/adaptação HTTP ficam em `app.py`. Evolução de categoria permanece em `categories.py`. Ver [[relatorios]]. |

---

## Persistência

Banco local em `data/finance.db`, criado automaticamente na inicialização. Arquivos de `data/` são runtime local e **não devem ser versionados**.

O cache regenerável `quote_cache` recebe manutenção na inicialização por `financeiro/database_maintenance.py`: respostas expiradas há mais de 30 dias são removidas, com limites de 1.000 entradas por provedor e 1.500 no total. Se a limpeza liberar ao menos 1 MiB e 20% das páginas, o banco executa `VACUUM`; abaixo disso, o SQLite apenas reutiliza as páginas livres. Falhas nessa manutenção não bloqueiam a abertura e nenhuma tabela financeira é afetada. `financeiro/database.py` orquestra a chamada, mas não conhece os detalhes de retenção, poda e compactação. Ver [[specs/manutencao-cache-cotacoes]].

O arquivo SQLite recebe `journal_mode=WAL` uma vez no ciclo de inicialização; conexões de domínio não renegociam esse modo persistente. Cada conexão usa `busy_timeout` curto, `foreign_keys=ON` e `synchronous=FULL`. Escritas que dependem de leituras prévias de saldo/fatura usam transações imediatas para serializar a janela crítica; operações potencialmente demoradas, como envio SMTP, cotação externa, consolidação de portfólio e importações em lote, não devem manter uma conexão aberta além do trecho estritamente necessário de leitura ou gravação. Depois de criação ou migração, `PRAGMA optimize=0x10002` permite ao SQLite criar ou atualizar estatísticas do planner de forma controlada.

### Baseline e migração para a linha v2

O baseline inicial da v2 usa `PRAGMA user_version = 20000`; o endurecimento operacional do SQLite inaugura `20001`, a política global de backup usa `20002`, a precisão de oito casas das quantidades do Portfólio usa `20003`, Objetivos Financeiros usa `20004`, Empréstimos usa `20005` e a identidade estável de categorias usa `20006` e o reconhecimento de pagamentos após conciliação usa `20007`; `20008` adiciona `loans.amortization_system` (Price ou SAC), preservando contratos existentes como Price; `20009` acrescenta indexador, saldo principal/data-base e taxa remuneratória, com valores neutros ou nulos nos contratos existentes; `20010` cria tabelas para monitoramento de crédito rotativo, histórico de condições e vínculos a pagamentos existentes sem alterar os lançamentos legados; `20011` persiste `asset_key` e seu índice de exclusividade em `financial_goal_funding_sources`, mantendo os vínculos antigos pela referência canônica; `20012` cria a configuração isolada por provedor de IA e atualiza a restrição de provedores, preservando a configuração remota ativa. A tabela `schema_migrations` registra baseline e passos posteriores, enquanto `user_version` seleciona e ordena as migrações. Banco ausente é criado diretamente na versão atual; bancos entre `20000` e `20011` avançam transacionalmente em ordem até `20012`; versões futuras ou intermediárias desconhecidas são recusadas. Um `finance.db` com `user_version = 0` continua tratado como legado: na abertura, `financeiro/database_migrations.py` orquestra a cópia de trabalho, as compatibilizações históricas via `financeiro/database_compatibility.py::normalize_legacy_schema`, o candidato compacto por `VACUUM INTO`, as validações de integridade/chaves estrangeiras/versão/contagens e a promoção recuperável. O original passa a `data/finance-v1.bkp`, que nunca é sobrescrito, enquanto o candidato mantém o nome ativo `data/finance.db`. Falhas anteriores à promoção preservam o nome original; falha na segunda renomeação tenta restaurá-lo. Ver [[specs/migracao-banco-v2]] e [[adr/0012-fundacao-v2-contrato-e-migracao-de-dados]].

### Tabelas

| Tabela | Módulo responsável |
|---|---|
| `schema_migrations` | `database_migrations.py` — histórico idempotente do baseline e das migrações incrementais aplicadas. |
| `users` | `auth.py` |
| `sessions` | `auth.py` |
| `password_resets` | `auth.py` |
| `auth_attempts` | `auth.py` — Ver [[seguranca-autenticacao]]. |
| `checking_accounts` | `accounts.py` — Ver [[contas-correntes]]. |
| `credit_cards` | `credit_cards.py` — Ver [[cartoes]]. |
| `credit_card_transactions` | `credit_cards.py` — Ver [[cartoes]]. |
| `credit_card_payments` | `credit_cards.py` — Ver [[cartoes]]. |
| `categories` | `categories.py` — taxonomia de cada usuário; `system_key` identifica categorias sem depender do nome exibido. Ver [[categorias-tags-gestao]]. |
| `subcategories` | `categories.py` — Ver [[categorias-tags-gestao]]. |
| `tags` | `categories.py` — Ver [[categorias-tags-gestao]]. |
| `transactions` | `transactions.py` — Ver [[lancamentos]]. |
| `transaction_tags` | `transactions.py` — Ver [[lancamentos]]. |
| `credit_card_transaction_tags` | `credit_cards.py` — Ver [[cartoes]]. |
| `spending_limits` | `spending_limits.py` — Ver [[limites-gastos]]. |
| `financial_goals` | `financial_goals.py` — definição, estado e premissas de projeção. Ver [[specs/objetivos-financeiros]]. |
| `financial_goal_movements` | `financial_goals.py` — livro auditável de aportes, retiradas e ajustes manuais. Ver [[specs/objetivos-financeiros]]. |
| `financial_goal_funding_sources` | `financial_goals.py` — vínculos exclusivos por `asset_key` do ativo consolidado; `source_type/source_id` mantêm a referência canônica legada e o saldo acompanha todos os lotes e movimentos, inclusive aportes posteriores. A Reserva de Emergência usa adicionalmente a identidade lógica do investimento, sem separar aportes de Renda Fixa por vencimento. Ver [[specs/objetivos-financeiros]]. |
| `loans` | `loans.py` — contratos, sistema Price/SAC, indexador, principal informado/data-base, taxa remuneratória e compromisso nominal; cálculos separados por moeda. Ver [[specs/emprestimos-quitacao]]. |
| `loan_payment_links` | `loans.py` — referências aos lançamentos existentes e estado de reconhecimento após conciliação; não cria movimentos financeiros duplicados. Ver [[specs/emprestimos-quitacao]]. |
| `revolving_loans` | `revolving_loans.py` — saldos, taxas, data-base, modalidade, status e referência ao residual existente de cartão. Ver [[specs/emprestimos-quitacao]]. |
| `revolving_loan_terms_history` | `revolving_loans.py` — histórico de saldo e premissas por data de vigência. Ver [[specs/emprestimos-quitacao]]. |
| `revolving_loan_payment_links` | `revolving_loans.py` — associações a lançamentos de conta já existentes, reconhecidas após conciliação. Ver [[specs/emprestimos-quitacao]]. |
| `investment_opening_positions` | `portfolio.py` — inclui `emergency_reserve_eligible`; desde o schema `20003`, `quantity_micros` preserva o nome legado, mas representa unidades de `1e-8`. Ver [[investimentos-portfolio]]. |
| `investment_operations` | `transactions.py` grava aportes e `portfolio.py` consolida; inclui `emergency_reserve_eligible`; desde o schema `20003`, `quantity_micros` preserva o nome legado, mas representa unidades de `1e-8`. Ver [[investimentos-portfolio]]. |
| `investment_redemptions` | `portfolio.py` — Ver [[investimentos-portfolio]]. |
| `investment_closed_positions` | `portfolio.py` — Ver [[investimentos-portfolio]]. |
| `investment_value_overrides` | `portfolio.py` — Ver [[investimentos-portfolio]]. |
| `investment_monthly_snapshots` | `portfolio_returns.py` — snapshots mensais por ativo para rentabilidade; leitura agregada por moeda. Ver [[specs/rentabilidade-portfolio]], [[adr/0017-snapshots-rentabilidade-portfolio]]. |
| `quote_cache` | `portfolio_quotes.py` — Ver [[investimentos-portfolio]]. |
| `market_holidays` | `market_calendar.py` — calendário nacional ANBIMA atual, sem histórico de versões. Ver [[investimentos-portfolio]], [[adr/0016-calendario-mercado-anbima]]. |
| `market_calendar_state` | `market_calendar.py` — controle da fonte, última tentativa/importação, ano verificado, hash e quantidade de feriados. |
| `user_ai_settings` | `secure_config.py` — metadados não secretos de configuração opcional de IA por usuário; segredo fica em `secure_configs`. Ver [[tendencias-saude-financeira]]. |
| `user_ai_provider_settings` | `secure_config.py` — endpoint, modelo e parâmetros não secretos de cada provedor de IA salvo pelo usuário; apenas um provedor é referenciado como ativo em `user_ai_settings`. Ver [[specs/consultor]], [[adr/0023-configuracoes-ia-por-provedor]]. |
| `ai_execution_settings` | `ai_execution.py` — política compartilhada por usuário: prioridade local/remota, `local_model_id`, consentimento de transporte remoto e ordem efetiva com fallback determinístico. |
| `secure_configs` | `secure_config.py` — envelopes criptografados por usuário para SMTP, IA, Mais Retorno e senha lembrada do backup; `source_path` indica arquivo legado migrado quando aplicável. Ver [[specs/preferencias-abas]], [[adr/0010-segredos-criptografados-sqlite]]. |
| `backup_settings` | `backup_settings.py` — política única da instalação, usuário responsável, frequência, retenção e estado da última execução; nunca contém senha em claro. |
| `consultor_settings` | `consultor_settings.py` — configuração do Consultor por usuário (`consultor_enabled`, `investor_profile`); a política de IA fica em `ai_execution_settings`. Ver [[specs/consultor]]. |
| `consultor_analyses` | `database.py` — histórico de execuções bem-sucedidas do Consultor, indexado por usuário, data e `analysis_id` para leitura e quota diária. Ver [[specs/consultor]]. |
| `consultor_perfil_complementar` | `database.py` — payload criptografado do Perfil Complementar por usuário (`payload_enc`, `schema_version`). Ver [[specs/consultor]]. |
| `notification_reads` | `database.py` — registro de leitura de informativos do Cockpit por usuário (`user_id`, `notification_id`, `seen_at`). Ver [[specs/alertas-cockpit]]. |
| `import_adjustments` | `import_adjustments.py` — correções de descrição/classificação para prévias futuras após importação bem-sucedida ou duplicidade explicitamente ignorada, por usuário e origem financeira. |

`transactions` e `credit_card_transactions` persistem `normalized_description` para a classificação assistida. Ambas também mantêm valor normalizado em BRL (`amount_brl_cents`); em moedas estrangeiras sem cotação manual, a normalização usa a última PTAX de venda disponível até a data do lançamento. Bancos existentes são retroalimentados de forma idempotente durante a inicialização.

`import_adjustments` guarda correções de descrição, categoria, subcategoria e tags feitas na revisão quando a linha é importada com sucesso ou explicitamente ignorada como duplicidade ativa. A confirmação revalida a duplicidade antes de salvar o aprendizado; ignorar não cria nem altera lançamento. A chave primária de busca é a descrição original normalizada, com um alias normalizado da descrição editada; ambas são limitadas ao usuário, tipo de lançamento e conta ou cartão. As regras locais são reaplicadas na próxima prévia e não gravam correções de linhas apenas desmarcadas ou rejeitadas.

`user_ai_settings` referencia o provedor ativo e mantém o estado geral da IA; `user_ai_provider_settings` conserva endpoint, modelo, autenticação e parâmetros operacionais isolados por usuário e provedor. Chaves de API de IA são salvas por provedor em `secure_configs.payload_enc` como envelope criptografado por usuário; APIs nunca devem retornar o segredo. Instalações antigas com `data/*_config_user_{id}.enc` continuam legíveis: o payload criptografado é copiado para `secure_configs` no primeiro uso e a configuração legada ativa é associada ao provedor sem exigir que o usuário recadastre a chave.

A chave mestra padrão de `secure_config.py` fica fora de `data/`, em `secure/config.key` ao lado da pasta de dados; `data/email_config.key` continua aceito e é copiado para o novo caminho no primeiro uso. Operações de servidor podem fixar o caminho com `SISTEMA_FINANCEIRO_CONFIG_KEY_PATH` ou fornecer o material diretamente por `SISTEMA_FINANCEIRO_CONFIG_KEY`.

Após inicializar e migrar o banco, o processo verifica a política global de backup antes de abrir o servidor HTTP. Se ela estiver vencida e possuir senha lembrada, executa uma única cópia online consistente que inclui todos os usuários do SQLite. Destinos indisponíveis registram falha e geram alerta crítico para o responsável, sem impedir a abertura do servidor. Travas em memória impedem criações/restaurações simultâneas no processo; o WAL mantém leituras disponíveis durante a cópia. A restauração exige validação autenticada, token efêmero vinculado ao responsável e nova confirmação com senha; a promoção só ocorre após criar um `.sfbackup` de segurança do estado ativo.

### Índices principais

- `idx_transactions_user_date`
- `idx_transactions_account`
- `idx_transactions_user_account_date`
- `idx_transactions_user_destination_date`
- `idx_transactions_user_series_date`
- `idx_transactions_user_type_normalized_description`
- `idx_subcategories_category`
- `idx_transaction_tags_tag`
- `idx_password_resets_token`
- `idx_auth_attempts_locked_until`
- `idx_spending_limits_category`
- `idx_spending_limits_subcategory`
- `idx_investment_operations_user`
- `idx_investment_opening_positions_user`
- `idx_investment_redemptions_source`
- `idx_investment_value_overrides_user`
- `idx_investment_monthly_snapshots_user_month`
- `idx_investment_monthly_snapshots_user_asset`
- `idx_investment_closed_positions_user`
- `idx_investment_closed_positions_user_closed`
- `idx_credit_card_transactions_card_month`
- `idx_credit_card_transactions_user_card_invoice_date`
- `idx_credit_card_transactions_user_invoice_date`
- `idx_credit_card_transactions_user_series_invoice_date`
- `idx_card_transactions_user_type_normalized_description`
- `idx_credit_card_payments_user_card_invoice`
- `idx_credit_card_payments_user_date`
- `idx_credit_card_transaction_tags_tag`
- `idx_quote_cache_expires_at`

---

## Fluxos principais

### Autenticação

1. Usuário registra ou autentica pela interface.
2. `app.py` chama `financeiro.auth`.
3. Senha validada contra hash PBKDF2.
4. Sessão criada em `sessions`, persistindo somente o hash SHA-256 do token.
5. API grava cookie `session` com `HttpOnly` e `SameSite=Lax`.
6. Troca ou recuperação de senha revoga todas as sessões do usuário.
7. A sessão expira definitivamente 30 dias após a criação, sem renovação por atividade.

Ver [[seguranca-autenticacao]], [[recuperacao-senha]].

### Detecção de nova versão

1. O frontend carrega metadados do app (`/api/app-info`) e, em seguida, consulta `/api/latest-version`.
2. `app.py` chama `financeiro.version_check.latest_version_info()`, que consulta o endpoint `/api/latest-version` da landing page oficial com timeout curto.
3. O resultado é cacheado por 1 hora para evitar requisições repetidas.
4. O frontend compara a versão local com a versão publicada e exibe um alerta no Cockpit quando a publicada for maior.
5. Se a landing page ou a rede estiver indisponível, o app omite o alerta silenciosamente.

Ver [[alerta-nova-versao]].

### Operação financeira (fluxo comum)

1. Interface chama uma rota `/api/*`.
2. `app.py` identifica o usuário pelo cookie.
3. Módulo de domínio valida os dados e a propriedade dos registros.
4. SQLite alterado dentro de uma conexão local.
5. API retorna JSON para a interface renderizar.

### Lançamentos e saldos

1. `transactions.py` valida tipo, data, valor, conta, categoria e tags.
2. Receita/despesa: saldo da conta de origem ajustado.
3. Transferência: origem e destino ajustados em sentidos opostos.
4. Exclusão: impacto financeiro revertido.

Ver [[lancamentos]].

### Classificação assistida

1. O frontend aguarda 300 ms após a digitação da descrição.
2. `GET /api/classification-suggestion` normaliza descrição e grupo.
3. SQLite busca correspondências exatas, isoladas por usuário, nos índices de lançamentos de conta e cartão; se houver origem informada com pelo menos 2 confirmações, prioriza apenas essa conta ou cartão.
4. Sem suporte contextual suficiente, o backend usa o histórico geral. Em ambos os casos agrega por categoria/subcategoria e só retorna resultado com pelo menos 2 ocorrências e 80% de dominância.
5. O frontend preenche campos ainda não alterados manualmente e ignora respostas obsoletas; falhas nunca bloqueiam o cadastro.

Ver [[classificacao-assistida]], [[adr/0006-classificacao-assistida-local]].

### Cartões de Crédito e Fatura

1. Lançamentos em cartões são associados a um cartão e a uma fatura mensal (`AAAA-MM`).
2. A fatura é calculada pela data do lançamento e pelo dia de fechamento do cartão.
3. Faturas acumulam despesas/receitas e exibem total atual, total conciliado e contador de não conciliados.
4. Lançamentos de fatura podem ser movidos para fatura anterior/posterior se a fatura destino estiver aberta.
5. Pagamento de fatura deduz saldo da conta-corrente, respeita moeda e conta preferencial.
6. Pagamento pode ser **integral** (saldo em aberto) ou **parcial** (`amount` < saldo): no parcial, a fatura fecha como no integral e o saldo restante é gravado como novo lançamento de cartão na próxima fatura aberta, categoria **Empréstimos**, descrição `Saldo da fatura MM/AAAA`, junto da mesma transação atômica do pagamento.

Ver [[cartoes]].

### Portfólio de Investimentos

1. Carteira consolidada unindo posições iniciais e operações em contas de investimento.
2. Cotações de Renda Variável, Cripto e Stablecoin são buscadas de APIs externas (Yahoo Finance / CoinGecko) e cacheadas em `quote_cache`; Stablecoins constituem classe própria, mas usam o par definido pela moeda da conta e posições legadas conhecidas são reclassificadas em leitura. Tickers internacionais que exigem código de bolsa usam aliases explícitos e testados, como `VWRA`/USD → `VWRA.L`.
3. Rendimentos de Renda Fixa pós-fixados/híbridos indexados via SGS/BCB, com fallback local.
4. Valor líquido projetado aplicando tributação regressiva de IOF e IR baseada no tempo de aquisição.
5. Poupança tratada como ativo próprio com aniversários; Previdência Privada como `private_pension`.
6. Resgates usam FIFO; encerramentos movem posições para histórico.
7. Ativos em moeda estrangeira exibidos na moeda da carteira; conversão via lançamentos de câmbio.
8. Consolidações do Portfólio mantêm valores exibidos na moeda original, mas expõem valor atual normalizado em BRL para a escala das barras visuais, usando cotação do fechamento anterior quando a moeda não é BRL.
9. A UI do Portfólio carrega a aba **Posição** primeiro; Análise, Eventos, Histórico e rentabilidade detalhada são renderizados/carregados sob demanda. Eventos usa rota própria, somente para posições abertas de renda variável, e pode expor uma estimativa bruta por `valor por cota/ação × quantidade aberta atual`, sem prometer valor líquido; a agenda futura cobre o mês atual e os dois seguintes, é agrupada por competência, virtualizada quando extensa e desmontada ao trocar de aba. Para a B3, inclui proventos, bonificações, desdobramentos e grupamentos compatíveis com a espécie do ativo. A Data ex derivada de `lastDatePrior` avança pelo calendário nacional ANBIMA persistido localmente; a data de pagamento é opcional. Ausência de anúncio ou calendário resulta em estado vazio neutro, sem aviso de erro.
10. A central de Informativos reutiliza o calendário futuro de Eventos e filtra somente a semana corrente; nenhuma chamada carrega histórico desde a primeira aquisição.
11. Renda fixa e Poupança exibem variação do dia calculada como a diferença do valor na curva entre hoje e o dia anterior (base limitada à data de aquisição), reutilizando `fixed_income_value_as_of`/`savings_value_as_of` com cache de fatores compartilhado; dias sem taxa publicada produzem variação zero em pós-fixados.

Ver [[investimentos-portfolio]].

### Cockpit e Relatórios

1. `GET /api/cockpit?month=AAAA-MM` consolida lançamentos de conta pelo mês selecionado e lançamentos de cartão pela fatura (`invoice_month`). O payload `open_debts.trend_by_currency` compara, por moeda, as parcelas abertas na competência selecionada contra a competência anterior para apresentação do indicador de tendência no card de Dívidas.
2. `GET /api/cockpit/calendar` retorna contas a receber/pagar atrasadas e vencimentos de renda fixa em 30 e 60 dias, calculados pela data atual do servidor, independentemente do mês selecionado. Ver [[specs/cockpit-calendario]].
3. O Cockpit usa um seletor mensal compartilhado pelas abas **Situação do mês**, **Calendário**, **Tendências** e **Saúde Financeira**.
4. Planejamento do mês considera receitas/despesas/investimentos recorrentes, incluindo recorrências de cartão.
5. Faturas de cartão de crédito continuam visíveis no Cockpit pelo mês de competência mesmo após pagamento; o pagamento agregado em conta-corrente permanece excluído das despesas analíticas.
6. Relatórios no frontend agrupam por categoria, subcategoria, conta, tag e fluxo diário.
7. Lançamentos de cartão entram em relatórios e limites pela competência da fatura.
8. `GET /api/reports/category-evolution` retorna séries mensais por categoria/subcategoria para o drawer de evolução, com `periodo` igual a `3m`, `6m`, `12m`, `ytd` ou `all`. `categories.py` preserva a leitura/competência; `reports.build_evolution_presentation` acrescenta `total_cents`, `trend_percent` (nullable) e `forecast` (12 pontos SMA), mantendo `evolution` compatível. Frontend apenas seleciona o horizonte e formata/desenha.
9. O consolidado `currency_totals` do Cockpit usa três consultas agregadas e limitadas ao usuário/competência: saldos por conta, faturas do mês por cartão e reservas conciliadas ainda não pagas. A rota não chama os leitores detalhados de lançamentos, compras ou pagamentos e não constrói o mapa de datas da projeção do Extrato.
10. A Central de Notificações do Cockpit expõe `GET /api/cockpit/notifications` compilando no backend os alertas críticos (limites excedidos, saldo negativo projetado, contas/faturas vencidas, falha de backup para o responsável e indisponibilidade de recuperação de senha por falta de configuração SMTP utilizável) e informativos periódicos (dividendos e vencimentos da semana). O alerta de recuperação é individual por usuário, consulta a configuração SMTP criptografada sem expor a senha de app e direciona a Preferências > Recuperação por email; desaparece quando remetente, senha e servidor SMTP estão configurados. O frontend em `web/` permanece de apresentação para os indicadores e flyout global; `POST /api/cockpit/notifications/mark-seen` registra leitura de informativos por usuário; o `app.js` traduz os metadados de ação em navegação contextual para Limites, Extrato, Cartões, Calendário, Portfólio ou Preferências.

Ver [[relatorios]], [[limites-gastos]], [[specs/cockpit-calendario]], [[specs/alertas-cockpit]].

### Importação de Arquivos

1. `import_parsers.py` lê formatos tabulares (`.xls`, `.xlsx`, `.csv`); `import_ofx.py` lê `.ofx`/`.qfx`; `import_templates.py` gera modelos `.xlsx` do sistema.
2. `imports.py` orquestra a prévia seletiva, validação, deduplicação, aprendizado de ajustes e persistência, usando os parsers e o gerador de templates como dependências puras.
3. A revisão valida categorias/subcategorias existentes e compatíveis com o tipo; tags existentes podem ser sugeridas e tags novas podem ser criadas pelo usuário.
4. Ajustes confirmados de descrição/classificação são aprendidos por usuário e instrumento em `import_adjustments`, tanto em importações bem-sucedidas quanto em linhas explicitamente ignoradas após revalidar a duplicidade; ignorar não altera lançamentos.
5. A prévia identifica duplicatas apenas por igualdade de instrumento, tipo, data, valor, categoria e subcategoria. O usuário pode ignorar ou substituir descrição/classificação/tags/observações do candidato; múltiplos candidatos exigem seleção. A confirmação revalida o candidato na transação de importação e não altera os campos que identificam a duplicidade.
6. A consulta dinâmica de candidatos é feita nas rotas existentes de importação por meio do modo `duplicate_check`, sem novo endpoint nem conciliação automática.
7. A confirmação retorna os detalhes de todas as linhas importadas e ignoradas; o frontend apresenta cada resultado em uma linha compacta e mantém os motivos de descarte sem limite de 50 itens.

Ver [[importacao-dados]].

### Configuração de E-mail

1. Usuário autenticado abre Preferências > Recuperação por e-mail.
2. `GET /api/email-config` retorna status e remetente configurado do usuário autenticado, sem expor senha de app.
3. `POST /api/email-config` salva a configuração criptografada em `secure_configs` e mantém compatibilidade de leitura com `data/email_config_user_{id}.enc`.
4. Presets: Gmail (`smtp.gmail.com:587`) e Outlook/Microsoft (`smtp.office365.com:587`), ambos com STARTTLS.
5. Configuração manual permite servidor SMTP, porta e uso de STARTTLS.

Ver [[recuperacao-senha]].

---

## Convenções

- Valores monetários persistidos em centavos.
- Datas de lançamento em ISO `YYYY-MM-DD`.
- Registros históricos preferem arquivamento quando houver impacto financeiro.
- Escritas que alteram saldos devem usar deltas atômicos (`saldo atual = saldo atual + delta`) ou uma transação curta que proteja o cálculo.
- Erros de domínio expõem mensagem amigável e status HTTP; sem detalhes internos.
- Novas tabelas e colunas devem ser criadas de forma idempotente.
- **Novos documentos e funcionalidades devem nascer duplicando [[templates/spec-template|`docs/templates/spec-template.md`]] como base.** Ver [[sdd]].

---

## Decisões técnicas

Decisões não triviais estão documentadas como ADRs para preservar o raciocínio:

- [[adr/0001-stack-local-sem-framework]] — Sem framework web: servidor HTTP puro em Python para manter o app simples e portável.
- [[adr/0002-modularizacao-frontend]] — ES Modules nativos sem build step; fronteiras de responsabilidade entre views, utilitários e domínio Python.
- [[adr/0003-sqlite-fonte-de-verdade]] — SQLite local como fonte de verdade: offline-first, sem servidor de banco externo.
- [[adr/0004-importador-xls-sem-dependencia]] — Parser `.xls` implementado sem pacote externo para reduzir requisitos de instalação.
- [[adr/0005-smtp-criptografado-local]] — Configuração SMTP criptografada no próprio ambiente; pacotes distribuíveis nunca incluem credenciais.
- [[adr/0006-classificacao-assistida-local]] — Correspondência exata normalizada como MVP local; ML local reservado para V2.
- [[adr/0014-desconcentracao-fachadas-e-roteamento]] — Fachadas compatíveis, roteamento declarativo e módulos internos menores para a fundação v2.

## Changelog

- `4.68` — 2026-11-27 — Inclui `localhost` na lista de origens locais aceitas pelo backend, mantendo o login compatível quando a homologação é aberta por esse alias.
- `4.67` — 2026-11-26 — Documenta os blocos visíveis de destino nos formulários de Lançamentos, com seletor sincronizado e logos de conta/emissor/bandeira.
- `4.66` — 2026-11-26 — Documenta `open_debts.trend_by_currency`, que compara as parcelas abertas nas competências selecionada/anterior para o indicador discreto do card de Dívidas do Cockpit.
- `4.65` — 2026-11-26 — Sincroniza os metadados da arquitetura com o contrato atual do app e com a documentação do schema `20012`.
- `4.64` — 2026-11-26 — Atualiza o contrato da rota de Eventos com `estimated_value_micros`, calculado no backend a partir da quantidade aberta atual, e documenta a natureza bruta da estimativa.
- `4.63` — 2026-11-18 — Registra a migração `20012`, garantindo que bancos existentes recebam a tabela de configurações por provedor e a permissão de uso do DeepSeek.
- `4.62` — 2026-11-18 — Documenta `user_ai_provider_settings`, o isolamento de endpoints/modelos por provedor e o payload criptografado de credenciais múltiplas, incluindo DeepSeek. Ver [[adr/0023-configuracoes-ia-por-provedor]].
- `4.57` — 2026-11-01 — O Consultor remoto passa a usar orçamento de saída com piso de 2500 e teto de 4000 tokens (`CONSULTOR_REMOTE_MIN_OUTPUT_TOKENS`/`CONSULTOR_REMOTE_MAX_OUTPUT_TOKENS` em `financeiro/consultor.py`), porque o raciocínio interno do Gemini consome o mesmo limite e truncava as seções obrigatórias com 700–900 tokens; a análise local mantém 900. Ver [[adr/0022-orcamento-tokens-saida-consultor]] e [[specs/consultor]] v2.37.
- `4.58` — 2026-11-18 — Documenta o catálogo persistente de modelos WebLLM em `ai_execution_settings.local_model_id`, cache separado por modelo e controles de download, atualização e remoção do modelo selecionado. Ver [[adr/0019-inferencia-local-webllm]] v0.6 e [[specs/consultor]] v2.40.
- `4.59` — 2026-11-18 — Documenta o fallback local temporário para Gemma 3 1B quando o modelo selecionado perde o dispositivo GPU por falta de memória durante a geração. Ver [[adr/0019-inferencia-local-webllm]] v0.7 e [[specs/consultor]] v2.41.
- `4.61` — 2026-11-18 — Documenta o cache-buster v182 e o retry do Gemma 3 1B no contexto principal após falha serializada do Worker WebLLM no Safari. Ver [[adr/0019-inferencia-local-webllm]] v0.9.
- `4.60` — 2026-11-18 — Documenta o cache-buster v181 dos módulos WebLLM e a invalidação dos módulos pais (`app.js`, `cockpit-view.js` e Preferências), necessária para que a produção carregue o fallback local atualizado após alterações do cliente/worker. Ver [[specs/consultor]] v2.42.
- `4.56` — 2026-10-31 — Documenta o limite de itens enviados pelo card Melhor Destino ao modelo local e a janela de contexto de 8192 tokens do WebLLM, com [[adr/0021-janela-contexto-local-consultor]] e [[specs/consultor]] v2.34.
- `4.55` — 2026-10-28 — Documenta a rota `/api/financial-goals/funding-options`, que centraliza no núcleo a lista de origens para vínculo de objetivos.
- `4.54` — 2026-10-27 — Documenta o schema `20011` e a identidade persistente dos ativos vinculados a objetivos.
- `4.53` — 2026-10-19 — Documenta os headers `Cache-Control: no-store` e `Pragma: no-cache` aplicados às respostas JSON da API.
- `4.52` — 2026-10-18 — Atualiza a arquitetura da view de Limites/Objetivos e sincroniza a versão com as specs revisadas de frontend, limites e objetivos.
- `4.51` — 2026-10-12 — Documentada a separação de `financeiro/imports.py` em `import_utils.py`, `import_parsers.py`, `import_ofx.py` e `import_templates.py`.
- `4.50` — 2026-10-11 — Documenta a pesquisa web macroeconômica sem dados do usuário, restrita à preparação de Análise da Carteira e condicionada à política de IA.

- `4.49` — 2026-10-10 — Documenta os controles de preparo, estado e remoção do modelo WebLLM no cache do navegador; instalações por servidor não armazenam nem compartilham pesos.
- `4.48` — 2026-10-10 — Centraliza em `ai_execution.py` a política de IA local/remota/determinística, consumida por Consultor e Tendências; adiciona rotas de preferência e preparo local de Tendências.
- `4.47` — 2026-10-10 — Documenta a implantação em andamento da inferência local WebLLM no Consultor, suas rotas de preparação/conclusão e a prioridade local/remota por usuário. Ver [[specs/consultor]] e [[adr/0019-inferencia-local-webllm]].

- `4.46` — 2026-10-10 — Documenta aprendizado de correções em duplicidades ignoradas, com revalidação e sem escrita financeira.
- `4.45` — 2026-10-05 — Documenta retorno integral e apresentação compacta das linhas importadas e ignoradas.
- `4.44` — 2026-10-05 — Documenta validação de classificação compatível e detecção/substituição seletiva de duplicatas na prévia de importação.
- `4.43` — 2026-10-05 — Documenta descrição original e editável na prévia, busca de aprendizado pela descrição corrigida e sugestões de tags em uma linha.
- `4.42` — 2026-10-05 — Documenta opções de classificação devolvidas pela prévia de importação para seleção de categorias, subcategorias e tags.
- `4.41` — 2026-10-05 — Documenta `import_adjustments`, o módulo de aprendizado por instrumento e a reaplicação de correções somente após importação bem-sucedida.
- `4.40` — 2026-09-27 — Documenta o alerta individual de recuperação de senha na Central, a verificação SMTP criptografada e o atalho para Preferências.
- `4.39` — 2026-09-27 — Documenta a rota de reinício de provisão anual, com ajuste auditável e manutenção de vínculos a investimentos com saldo.
- `4.38` — 2026-09-27 — Documenta a aba Histórico, a listagem opcional de contratos arquivados e a preservação de pagamentos, distinguindo contratos arquivados com saldo em aberto.
- `4.37` — 2026-09-27 — Documenta as jornadas separadas Quitar agora/Amortizar e o cálculo de quitação pelo principal atual estimado.
- `4.36` — 2026-09-27 — Documenta o uso da última taxa diária CDI publicada como premissa constante, com data de referência e convenção de 252 dias úteis.
- `4.35` — 2026-09-27 — Registra a comparação hipotética da economia de quitação com os mesmos aportes investidos a 100% CDI bruto.
- `4.34` — 2026-09-26 — Documenta a estimativa futura de indexadores pela janela móvel de doze meses oficiais e a revisão obrigatória do principal após pagamento conciliado posterior à data-base.
- `4.33` — 2026-09-25 — Registra que o alerta de troca fica lido após salvar o Price iniciado no rascunho e não repete o atalho.
- `4.32` — 2026-09-25 — Documenta a ação do alerta de troca, que prepara um rascunho Price editável sem criar o contrato automaticamente.
- `4.31` — 2026-09-25 — Atualiza detalhes do endpoint de estudo individual do rotativo, incluindo horizonte comum e limite da projeção.
- `4.30` — 2026-09-25 — Documenta endpoint de estudo individual do rotativo e sua comparação determinística com proposta Price.
- `4.29` — 2026-09-25 — Documenta schema `20010`, rotas iniciais e integrações unidirecionais do monitoramento de Crédito Rotativo.
- `4.28` — 2026-09-25 — Registra a fronteira planejada do Crédito Rotativo: Contas/Cartões alimentam o monitoramento e Empréstimos não gera movimentos financeiros.
- `4.27` — 2026-09-25 — Falha de backup automático não bloqueia a inicialização e aparece na Central de Notificações para o responsável.
- `4.26` — 2026-09-25 — Estratégias de quitação incluem contratos indexados e apresentam correção estimada separadamente.
- `4.25` — 2026-09-25 — Simulação individual de empréstimo calcula correção histórica e hipótese anual futura para contratos indexados.
- `4.24` — 2026-09-25 — Schema `20009` documenta os dados contratuais para indexação; a projeção com fatores oficiais permanece em implementação.
- `4.23` — 2026-09-25 — Schema `20008` persiste o sistema Price/SAC; a API de empréstimos e os estudos aplicam a amortização selecionada.
- `4.22` — 2026-09-25 — A listagem de empréstimos expõe principal e juros Price estimados para o resumo de transparência da V1.1.
- `4.21` — 2026-09-25 — Exclusão definitiva de empréstimo exige senha, remove associações sem apagar lançamentos; arquivamento usa rota própria.
- `4.20` — 2026-09-25 — Pagamentos vinculados só amortizam o compromisso após conciliação; schema `20007` adiciona estado de reconhecimento idempotente.
- `4.19` — 2026-09-25 — A aba Objetivos carrega objetivos e Reserva de Emergência em uma única rota e reutiliza o mesmo snapshot valorizado do Portfólio.
- `4.18` — 2026-09-25 — Builders do Consultor documentados com agregados de metas/recursos reservados, empréstimos por moeda e projeção de 90 dias com faturas abertas e lançamentos futuros registrados.
- `4.17` — 2026-09-25 — Documenta Empréstimos e Financiamentos como MVP implementado e corrige a descrição visual para a barra de quitação; versão do app `2.1.0`.
- `4.16` — 2026-09-24 — Schema `20006` dá identidade estável à categoria de pagamentos de empréstimos; renomear a categoria não interrompe a associação.
- `4.15` — 2026-09-24 — Formulário de Lançamentos passa a associar pagamentos aos empréstimos no backend; painel apresenta gráfico mensal e confirmação de arquivamento.

- `4.14` — 2026-09-24 — Efeito Borboleta passa a hospedar os estudos determinísticos de Empréstimos em aba própria; `loans-view.js` concentra cadastro, acompanhamento, pagamentos e alimentação dos formulários de simulação.
- `4.13` — 2026-09-24 — Registra rotas, tabelas e módulo Python da funcionalidade Empréstimos.

- `4.12` — 2026-09-24 — Rota da classificação assistida documenta origem opcional e seleção contextual por conta/cartão.
- `4.11` — 2026-09-24 — Documentada a prioridade contextual por conta/cartão na classificação assistida, mantendo fallback ao histórico geral.
- `4.10` — 2026-09-23 — Objetivos passam a vincular ativos de investimento consolidados; o valor atual agregado compõe saldo e projeções, sem vínculo direto com contas.
- `4.9` — 2026-09-23 — Adicionados schema `20004`, domínio, rotas e fluxo frontend de Objetivos Financeiros, com exclusividade em relação à Reserva de Emergência e projeções renderizadas pela fundação ApexCharts da V2.
- `4.8` — 2026-09-11 — Resgates passam a reduzir o valor manual correspondente pelo bruto dentro da mesma transação SQLite da baixa FIFO e do crédito líquido, preservando rollback e isolamento por posição.
- `4.7` — 2026-09-11 — Portfólio passa a preservar quantidades com oito casas no schema `20003`; o contrato separa a quantidade operacional exata da exibição arredondada e mantém o nome legado das colunas para compatibilidade.
- `4.6` — 2026-09-05 — Documentada a arquitetura do backup completo da instalação: schema `20002`, política global multiusuário, cinco rotas, AES-256-GCM incremental, execução na abertura, retenção autenticada e restauração com salvaguarda e acesso exclusivo durante a promoção.
- `4.5` — 2026-09-05 — Persistência passa a usar `synchronous=FULL`, WAL configurado somente na inicialização, estatísticas via `PRAGMA optimize` e migração incremental rastreável `20000` → `20001` em `schema_migrations`.
- `4.4` — 2026-09-04 — Inicialização reconcilia o baseline aditivo idempotente também em bancos já marcados como v2, antes de atender requisições.
- `4.3` — 2026-09-04 — Registrada `investment_monthly_snapshots` e seus índices para a futura rentabilidade baseada em snapshots por ativo, conforme ADR-0017.
- `4.2` — 2026-09-04 — Adicionado `market_calendar.py` e tabelas locais para importar o calendário ANBIMA com atualização anual transacional e aplicá-lo às datas derivadas dos eventos B3.
- `4.1` — 2026-09-04 — Transporte de B3, Nasdaq e Yahoo compartilha contexto TLS verificado com falha segura; parser B3 passa a abranger bonificações, desdobramentos e grupamentos.
- `4.0` — 2026-09-04 — Cadeia de eventos implementada com B3/Nasdaq como fontes primárias, Yahoo como fallback, cache diário e normalização segura no núcleo Python.
- `3.99` — 2026-09-04 — Documentada a estratégia de fontes da aba Eventos: B3 para ativos brasileiros, Nasdaq para internacionais e Yahoo Finance como fallback, com cache diário.
- `3.98` — 2026-09-04 — Aba Eventos usa estado vazio neutro quando não há anúncio futuro ou calendário do provedor, evitando sinalizar ETFs acumuladores e divulgações ainda não publicadas como erro.
- `3.97` — 2026-09-04 — Eventos usa `calendarEvents` autenticado por sessão Yahoo para a janela futura de três meses, agrupa por mês, associa carteiras e mantém a fonte em nota de rodapé; o Cockpit reutiliza a mesma leitura e filtra a semana.
- `3.96` — 2026-09-04 — Eventos distingue Data ex e pagamento opcional, valida escalares externos e virtualiza/desmonta históricos extensos; o Cockpit limita a consulta de proventos à semana corrente.
- `3.95` — 2026-09-04 — Nova rota `GET /api/portfolio/events` e módulo `portfolio_events.py` consultam proventos históricos sob demanda, depois de fechar o snapshot SQLite; `portfolio-events.js` mantém a apresentação isolada e não estima valor total. Eventos da semana alimentam os Informativos do Cockpit com falha externa não bloqueante.
- `3.94` — 2026-09-04 — Rankings extensos de Relatórios passam dados brutos diretamente ao virtualizador, sem DOM/`outerHTML` intermediário, e produzem detalhes apenas na expansão; Portfólio reutiliza as fábricas de linha da primeira passagem e mantém agrupamento/expansão.
- `3.93` — 2026-09-03 — Calendário e notificações compartilham leitura SQLite de vencimentos abertos em `portfolio_positions.py`; o endpoint do Calendário deixa de montar e cotar a carteira, eliminando acesso externo de Poupança/SELIC/TR nesse fluxo.
- `3.92` — 2026-09-03 — Central de Notificações conclui ações contextuais e marcação persistente de informativos; o flyout mantém erros operacionais visíveis e o composition root traduz rotas sem incorporar regras financeiras. Testes de integração cobrem autenticação, isolamento por usuário e fatura vencida.
- `3.91` — 2026-09-03 — Cockpit integra indicadores acessíveis de críticos/informativos e botão condensado responsivo ao flyout global, usando endpoint dedicado com cache local curto e deduplicação; banner de versão permanece independente.

- `3.90` — 2026-09-03 — Criado `notification-flyout.js` como overlay global acessível e responsivo, ainda desacoplado dos indicadores e da navegação do Cockpit previstos nos próximos passos.

- `3.89` — 2026-09-03 — Implementadas no roteador e no adaptador HTTP as rotas autenticadas `GET /api/cockpit/notifications` e `POST /api/cockpit/notifications/mark-seen`, preservando validação de origem e isolamento das leituras por usuário.

- `3.88` — 2026-09-03 — Criado `cockpit_notifications.py` para agregação independente das notificações críticas e informativas, com leitura local de maturidades e persistência de visualização desacoplada das futuras rotas HTTP.

- `3.87` — 2026-09-03 — Registradas as rotas `GET /api/cockpit/notifications` e `POST /api/cockpit/notifications/mark-seen` e o fluxo de montagem centralizada de notificações críticas e informativas do Cockpit com flyout desacoplado em camada global. Ver [[specs/alertas-cockpit]].
- `3.86` — 2026-09-03 — Adicionada fronteira `financeiro/ai_endpoint_security.py` para proteger endpoints configuráveis de IA contra SSRF, com DNS pinning, validação da URL final e variáveis de ambiente `AI_ALLOW_PRIVATE_ENDPOINTS`, `AI_ALLOWED_LOCAL_HOSTS` e `AI_ALLOWED_LOCAL_ENDPOINTS` para operadores.

- `3.85` — 2026-09-03 — Transporte externo passa a falhar fechado em erros TLS de cotações e centraliza leitura JSON limitada para cotações, PTAX, IA, Consultor e versão.

- `4.51` — 2026-10-12 — `financeiro/imports.py` desacoplado em `import_utils.py`, `import_parsers.py` (XLS/XLSX/CSV), `import_ofx.py` e `import_templates.py`; `imports.py` mantém a orquestração do pipeline e reexports compatíveis. Ver [[specs/desacoplamento-importacao-parsers]].

- `3.84` — 2026-09-03 — Lançamentos de Cartões carregam apenas a fatura ativa e cinco totais mensais agregados por `credit_card_invoice.py`; o relatório mensal de tags separa o SQL com competência para preservar o uso dos índices temporais.

- `3.83` — 2026-09-03 — `GET /api/transactions` com `month + account_id` passa a retornar intervalo mensal estrito; saldos acumulados do Extrato permanecem sob autoridade de `/api/balance-projection`.

- `3.82` — 2026-09-01 — Limites recebem consumo mensal agregado no SQLite e a Busca Global passa a consultar lançamentos históricos sob demanda pela nova rota paginada `/api/global-search`, sem restaurar históricos no estado global.

- `3.81` — 2026-09-01 — `/api/cockpit` deixa de montar a projeção detalhada a partir de três históricos completos; `currency_totals` passa a vir de agregações SQLite específicas, preservando o contrato financeiro e mantendo a projeção completa restrita ao Extrato.

- `3.80` — 2026-09-01 — Boot e troca mensal do Cockpit passam a carregar somente recortes mensais; Relatórios isolam seu recorte por competência; Cockpit e Tags usam agregações SQL em vez de leitores detalhados.

- `3.79` — 2026-09-01 — Cadastro público passa pela contenção persistente de `auth.py`, com orçamento independente por endereço de origem antes do hash de senha e das escritas de criação. Ver [[specs/seguranca-autenticacao]] v1.6.

- `3.78` — 2026-09-01 — Extraída a fronteira defensiva `financeiro/xlsx_security.py` para validar pacotes XLSX e limitar membros, expansão, compressão e caminhos antes do parsing XML e de qualquer escrita financeira. Ver [[specs/importacao-dados]] v1.6.

- `3.77` — 2026-08-31 — Apresentação de demonstrativo e evolução extraída de `reports-view.js`; fachada preservada como composition root local e módulos possuem ciclo de vida assíncrono independente.

- `3.76` — 2026-08-31 — Total, tendência e SMA da evolução calculados por `reports.py`; payload aditivo e erro explícito substituem fallback financeiro local.

- `3.75` — 2026-08-31 — Agregações do demonstrativo transferidas a `reports.py` e expostas por `/api/reports/statement`; frontend mantém desenho/impressão, sem fallback financeiro para este relatório.

- `3.74` — 2026-08-31 — Serviço compartilhado de parcelas em aberto e endpoint de Relatórios; frontend deixa de classificar liquidação e somar este indicador. Sem alteração de schema ou do score de saúde financeira.

- `3.73` — 2026-08-31 — Resultados, composição, alocação e prévias residuais do Portfólio centralizados em Python. `portfolio-preview.js` coordena debounce e respostas obsoletas; a view somente apresenta valores. `POST /api/portfolio/preview` é analítico, autenticado e não invalida caches de mutação.

- `3.72` — 2026-08-31 — Separados motores de valorização por data e rentabilidade histórica, com fachada compatível e dependências explícitas. Sem novas rotas, tabelas ou regras financeiras.

- `3.71` — 2026-08-31 — Transporte e estado/políticas de cache transferidos para `portfolio_quotes.py`. Fachada mantém wrappers e aliases dos objetos públicos; SQLite fechado antes de HTTP. Sem novas rotas, tabelas ou mudança nas políticas de cotação.
- `3.70` — 2026-08-31 — Observador compartilhado acompanha `hidden` para destruir gráficos de telas/abas/drawers ocultos e restaurar somente a apresentação ao retornar. Reset de sessão descarta instâncias e configurações; nenhuma consulta nova ou mudança de contrato financeiro.
- `3.69` — 2026-08-31 — Tela do Portfólio e preparo interno compartilham `load_position_inputs` e `assemble_portfolio_positions`. Snapshot fechado antes de cotar e aplicar overrides; histórico mantém nomes e ordem. Removidas consultas e montagem paralelas da fachada, sem alteração de rotas ou schema.
- `3.68` — 2026-08-31 — Salvamento de lançamentos não aguarda recargas globais para mostrar a resposta confirmada. Projeções acumulam lotes cronológicos e eventos de vencimento de faturas, sem percorrer integralmente o histórico a cada data. Nenhuma rota ou tabela nova.
- `3.67` — 2026-08-31 — Conciliação com atualização imediata; cache limitado e concorrência por seleção no Extrato; projeção por conta filtra lançamentos/cartões irrelevantes antes de calcular. Apoio restrito a link local na tela Sobre, sem widget global.

- `3.66` — 2026-08-31 — Documentada confirmação sem rede com comparação otimista das entradas locais; mudanças concorrentes retornam 409 sem escrita financeira. Corrigida descrição das responsabilidades ainda concentradas no Portfólio.

- `3.65` — 2026-08-31 — Concluída separação de configurações e catálogo do Consultor; exceção compartilhada em módulo mínimo e API pública preservada por reexports. Fachada sem SQL, com execução e pós-processamento mantidos.

- `3.64` — 2026-08-31 — Extraídos os builders e helpers de contexto para `consultor_context.py`, sem dependência circular nem alteração dos payloads; composição dos perfis preservada na fachada.

- `3.63` — 2026-08-31 — Extraído o adaptador `consultor_provider.py`, preservando funções públicas e mocks do transporte em `consultor.py`.

- `3.62` — 2026-08-31 — Histórico, quota diária e cooldown do Consultor extraídos para `consultor_history.py`; `consultor.py` preserva sua API pública por wrappers explícitos.
- `3.61` — 2026-08-31 — `transactions-view.js` torna-se fachada compatível sobre módulos de gráfico, lista, formulário base/investimento e classificação compartilhada; a prévia cambial passa a `financeiro/exchange_rates.py`.
- `3.60` — 2026-08-31 — Documentados `bank-logos.js`, os catálogos de assets compartilhados por Contas/Cartões e o gate automatizado efetivamente aplicado por `tests/test_code_quality.py`.
- `3.59` — 2026-08-30 — Carregamentos de Preferências, Histórico, Extrato e Simulações adotam política compartilhada `dirty + loadedAt + in-flight`, invalidada centralmente após mutações HTTP.
- `3.58` — 2026-08-30 — Portfólio adota ciclo seletivo `onEnter()`/`onLeave()`, snapshot fresco por 30 segundos e invalidação imediata após mutações para reduzir memória e chamadas redundantes.
- `3.57` — 2026-08-30 — Documentada a extração de `app-state.js` e `app-data-loader.js`, preservando `app.js` como composition root e as regras financeiras no núcleo Python.

- `3.56` — 2026-08-30 — [[qualidade-codigo]] incorporada como referência implementada de fronteiras de responsabilidade, sinais de alerta e prevenção de regressões arquiteturais.
- `3.55` — 2026-08-30 — Projeções de saldos/faturas migram de `app.js` para `balance_projections.py` e `portfolio-view.js` passa a coordenar módulos dedicados de gráfico, agrupamento e formulário.
- `3.54` — 2026-08-30 — Roteamento declarativo e fronteiras internas de Portfólio/Cockpit reduzem concentração sem alterar contratos públicos. Ver [[specs/desconcentracao-arquitetura-v2]] e [[adr/0014-desconcentracao-fachadas-e-roteamento]].
- `3.53` — 2026-08-30 — Documentados os utilitários puros de dinheiro, calendário, identificadores e recorrência compartilhados pelo núcleo. Ver [[specs/utilitarios-dominio]].
- `3.64` — 2026-09-04 — `financeiro/trends.py` passa a detectar limites de gastos ultrapassados em 3 meses consecutivos e a emitir achado estruturado `limite_recorrente` sugerindo revisão do valor. Ver [[specs/tendencias-saude-financeira]].
- `3.63` — 2026-09-03 — Migração legada dividida em fases (tabelas → compatibilização → índices) em `financeiro/database_migrations.py`; adicionado `database_config.py` para constantes SQLite e teste com fixture legado genuíno. Ver [[specs/migracao-banco-v2]].
- `3.66` — 2026-09-04 — Workflows GitHub Actions de distribuição validam presença de `web/vendor/imask/` e `web/vendor/apexcharts/` no runtime PyInstaller antes da publicação; pendência de pacotes sem `web/vendor/` resolvida. Ver [[docs/distribuição]].
- `3.65` — 2026-09-04 — Faturas (`cards-view.js`) e Histórico de Operações (`operation-history-view.js`) integrados ao virtualizador compartilhado (`virtual-list.js`), mantendo ações por event delegation e limpeza de listeners. Ver [[specs/frontend-fundacao-v2]].
- `3.64` — 2026-09-04 — Command Palette nativa (`command-palette.js`) integrada ao `index.html` e `app.js` com atalho `Cmd/Ctrl+K`, botão no cabeçalho, comandos de navegação/preferências/busca/ajuda e teste de contrato. Ver [[specs/frontend-fundacao-v2]] e [[adr/0013-dependencias-frontend-v2]].
- `3.63` — 2026-09-04 — IMask 7.6.1 vendorizado e integrado via `web/modules/input-mask.js`; máscaras aplicadas em campos monetários do `index.html` preservando parsers e formato brasileiro, com ciclo de vida em boot, formulários dinâmicos e logout. Ver [[specs/frontend-fundacao-v2]] e [[adr/0013-dependencias-frontend-v2]].
- `3.62` — 2026-09-03 — Orquestração física e recuperável da migração legada extraída para `financeiro/database_migrations.py`; `database.py` passa a ser apenas ponto de entrada público e fábrica de conexões. Ver [[specs/migracao-banco-v2]].
- `3.61` — 2026-09-03 — Descrição canônica do baseline v2 extraída para `financeiro/database_schema.py`; `database.py` e `database_compatibility.py` passam a consumir schema, índices e versão do novo módulo. Ver [[specs/migracao-banco-v2]].
- `3.60` — 2026-09-03 — Compatibilizações históricas de schema segregadas de `database.py` para `database_compatibility.py`; migração legada aplica `normalize_legacy_schema` apenas na cópia de trabalho. Ver [[specs/migracao-banco-v2]].
- `3.59` — 2026-09-03 — Rotinas operacionais de manutenção do `quote_cache` segregadas de `database.py` para `database_maintenance.py`, desacoplando schema/migração da poda e compactação. Ver [[specs/manutencao-cache-cotacoes]].
- `3.52` — 2026-08-30 — Documentada manutenção automática do `quote_cache` com retenção stale, limites e `VACUUM` condicionado. Ver [[specs/manutencao-cache-cotacoes]].
- `3.51` — 2026-08-30 — ApexCharts 4.7.0 incorporado localmente e isolado por `chart-adapter.js`; gráficos atuais migrados sem alterar contratos de dados.
- `3.50` — 2026-08-30 — Documentada a fundação planejada do frontend v2: ApexCharts 4.7.0/IMask locais, Command Palette nativa por `Cmd/Ctrl+K` e virtualização compartilhada, mantendo ES Modules sem build step. Ver [[specs/frontend-fundacao-v2]] e [[adr/0013-dependencias-frontend-v2]].
- `3.49` — 2026-08-30 — Persistência passa a usar baseline v2 `user_version = 20000` e migração automática, validada e recuperável do legado, preservando `finance-v1.bkp` e mantendo `finance.db` como banco ativo. Ver [[specs/migracao-banco-v2]].
- `3.48` — 2026-08-29 — Metas de alocação passam a integrar o contexto minimizado dos cards `alocacao_perfil` e `analise_carteira`; auditoria aceita a entidade `portfolio_allocation_goals`.
- `3.47` — 2026-08-29 — Adicionada persistência `portfolio_allocation_goals` e rota `PUT /api/portfolio/allocation-goals`; consolidação por classe usa valores normalizados em BRL para atual versus meta.
- `3.46` — 2026-08-29 — Adicionada `investment_redemption_summaries` para preservar o snapshot financeiro de cada resgate e alimentar a aba Histórico sem recálculo retroativo.
- `3.45` — 2026-08-29 — Portfólio documenta catálogo local compartilhado de ativos e resgate quantitativo persistido em `investment_redemptions`, com baixa FIFO e crédito líquido em `transactions`.
- `3.44` — 2026-08-29 — Resolvedor do Yahoo passa a aceitar alias explícito de bolsa para VWRA em USD (`VWRA.L`).
- `3.43` — 2026-08-29 — `DELETE /api/portfolio/value` remove o override manual de uma posição e recarrega sua cotação automática.
- `3.42` — 2026-08-29 — Portfólio passa a distinguir Stablecoins de criptoativos voláteis, preservando cotação pela moeda da conta e compatibilidade de posições legadas.
- `3.41` — 2026-08-28 — Efeito Borboleta substitui cortes semanais por `daily_projection` de 15 dias e `daily_projection_summary`, identificando a primeira data negativa e se o cenário causa ou evita o risco; `weekly_projection` permanece como alias transitório. Ver [[specs/efeito-borboleta]] v1.5.
- `3.40` — 2026-08-28 — Inventário arquitetural sincronizado com `decision-modal.js`, `theme-utils.js`, `privacy-utils.js`, `simulations-view.js` e `financeiro/reports.py`; despacho das rotas `GET` de perfil e coleções passa a exigir caminho exato. Ver [[specs/frontend-modularizacao]] v2.9 e [[specs/seguranca-autenticacao]] v1.4.
- `3.39` — 2026-08-23 — Relatórios: nova rota `GET /api/reports/tags?month=AAAA-MM` e módulo `financeiro/reports.py` responsáveis pelo agrupamento por tag com Receitas, Despesas, Saldo e Investimentos; `web/modules/reports-view.js` renderiza a tabela a partir do backend. Ver [[specs/relatorios]] v2.13.
- `3.38` — 2026-08-23 — Efeito Borboleta: rota `POST /api/simulations/butterfly-effect` passa a retornar `weekly_projection` (saldo atual + 8 semanas, com linhas Previsto, Simulado e Diferença); `financeiro/simulations.py` e `web/modules/simulations-view.js` responsáveis pelo cálculo e renderização. Ver [[specs/efeito-borboleta]] v1.3.
- `3.37` — 2026-08-22 — Consultor: catálogo ampliado para 9 análises com o card `evolucao_score_tempo` (Evolução do Score no Tempo), que envia série histórica dos 5 pilares do Score para 6 ou 12 meses; `AnalysisCard` passa a declarar `period_window_options` por card e o frontend renderiza as opções declaradas pelo backend. Ver [[specs/consultor]] v1.7.
- `3.36` — 2026-08-22 — `consultor-view.js` passa a exibir seletor fechado de análises, botão único de geração e período condicional para ralos; a resposta ocupa a largura abaixo dos controles. Ver [[specs/consultor]] v1.6.
- `3.35` — 2026-08-20 — Sincronizada a data do callout de status com o frontmatter; documentadas a rota `POST /api/simulations/butterfly-effect` e a responsabilidade de `financeiro/simulations.py`. Ver [[specs/efeito-borboleta]].
- `3.34` — 2026-08-16 — Consultor: prompt do card `analise_carteira` orienta a IA a encerrar todas as seções obrigatórias dentro do teto de 900 tokens de saída (encurtando justificativas se preciso, sem deixar seção pela metade), eliminando truncamento que bloqueava a entrega da análise; `max_tokens` do usuário na homologação elevado para 900. Ver [[specs/consultor]] v1.5.
- `3.33` — 2026-08-15 — Consultor: correções no pós-processamento em `financeiro/consultor.py` — `has_section` passa a reconhecer cabeçalhos markdown (`###`) e `contains_forbidden_recommendation` ignora negações/ressalvas na janela anterior ao match (frases defensivas da IA), mantendo bloqueio de recomendações afirmativas. Ver [[specs/consultor]] v1.4.
- `3.32` — 2026-08-15 — Consultor: todos os cards passam a receber `investor_profile` e Perfil Complementar (quando preenchido) no payload, com enriquecimento centralizado em `build_analysis_context` (perfil injetado também no card `analise_carteira`, cujo builder delegou a leitura ao contexto central) e regra global no `system_prompt` para contextualizar qualquer análise com esses dados. Ver [[specs/consultor]] v1.3.
- `3.31` — 2026-08-15 — Card `analise_carteira` do Consultor aprofundado: contexto enriquecido com `investor_profile`, Perfil Complementar e pilar Reserva do Score; prompt exige tabela por classe de ativo e seção Adequação ao Perfil Configurado; concisão suspensa para o card e `consultor-view.js` passa a renderizar tabelas markdown como HTML. Ver [[specs/consultor]] v1.2.
- `3.30` — 2026-08-15 — Catálogo do Consultor ampliado para 8 análises com o card `analise_carteira` (contexto consolidado por classe/moeda/mercado via `summarize_portfolio` + `group_positions_by`, sem nomes/identificadores de ativos). Ver [[specs/consultor]] v1.1.
- `3.29` — 2026-08-13 — Pagamento parcial de fatura documentado: `POST /api/credit-card-invoice/pay` aceita `amount` opcional; no parcial, saldo residual é lançado na próxima fatura aberta (categoria Empréstimos, `Saldo da fatura MM/AAAA`) na mesma transação atômica. Ver [[specs/cartoes]] v2.9.
- `3.28` — 2026-08-10 — Renda fixa e Poupança passam a calcular variação do dia no Portfólio pela diferença do valor na curva entre hoje e o dia anterior, via `day_variation_cents` com cache de fatores compartilhado. Ver [[specs/investimentos-portfolio]] v2.22.
- `3.27` — 2026-08-10 — Arquitetura sincronizada após implementação do Consultor: removidas marcações de "futuro", documentado fluxo Preferências/Cockpit, catálogo fechado de 7 análises, histórico em subaba própria e persistência criptografada do Perfil Complementar.
- `3.26` — 2026-08-10 — `consultor-view.js` documentado com grade de cards, execução sob demanda e histórico da aba Consultor no Cockpit. Ver [[specs/consultor]] v0.33.
- `3.25` — 2026-08-10 — Preferências documentadas com ativação do Consultor, seleção de perfil e Perfil Complementar opcional. Ver [[specs/consultor]] v0.32.
- `3.24` — 2026-08-10 — Documentadas as rotas autenticadas do Consultor (`/api/consultor/config`, `/api/consultor/perfil-complementar`, `/api/consultor/analyze` e `/api/consultor/history`). Ver [[specs/consultor]] v0.31.
- `3.23` — 2026-08-10 — `financeiro/consultor.py` documentado com persistência somente de execuções bem-sucedidas, quota diária e cooldown por falha de card. Ver [[specs/consultor]] v0.30.
- `3.22` — 2026-08-10 — `financeiro/consultor.py` documentado com pós-processamento de respostas para estrutura obrigatória, disclaimer, risco e bloqueio de recomendações vedadas. Ver [[specs/consultor]] v0.29.
- `3.21` — 2026-08-10 — `financeiro/consultor.py` documentado com executor de IA que reutiliza `user_ai_settings`, respeita timeout configurado e limita tokens de resposta a 900. Ver [[specs/consultor]] v0.28.
- `3.20` — 2026-08-10 — `financeiro/consultor.py` documentado com metadados de cotações herdados do Portfólio (`market_data`), sem novas fontes de mercado no Consultor. Ver [[specs/consultor]] v0.27.
- `3.19` — 2026-08-10 — `financeiro/consultor.py` documentado com construtores de contexto minimizado por `analysis_id`, reaproveitando agregados existentes sem transações cruas. Ver [[specs/consultor]] v0.26.
- `3.18` — 2026-08-10 — `financeiro/consultor.py` documentado com Perfil Complementar criptografado por usuário em `consultor_perfil_complementar.payload_enc`. Ver [[specs/consultor]] v0.25.
- `3.17` — 2026-08-10 — `financeiro/consultor.py` documentado com configuração por usuário e expurgo de histórico quando Consultor/consentimento/IA geral são desabilitados. Ver [[specs/consultor]] v0.24.
- `3.16` — 2026-08-10 — Documentado `financeiro/consultor.py` como domínio base futuro do Consultor, ainda sem rotas ou execução de IA. Ver [[specs/consultor]] v0.23.
- `3.15` — 2026-08-10 — Documentadas as tabelas futuras do Consultor (`consultor_settings`, `consultor_analyses`, `consultor_perfil_complementar`) criadas por migrações idempotentes. Ver [[specs/consultor]] v0.21.
- `3.14` — 2026-08-10 — Documentada rota `GET /api/portfolio/fund-quote?cnpj={cnpj}` para busca assistida de cota de fundos via Mais Retorno no formulário de Lançamentos.
- `3.13` — 2026-08-09 — Ajustes finais de performance: índice `idx_investment_closed_positions_user_closed`, filtro por intervalo de datas nas Tendências, widget terceiro assíncrono e modo privacidade sem `filter: blur()` em massa.
- `3.12` — 2026-08-09 — Documentadas revalidação HTTP com `ETag`/`Last-Modified`, gzip para JSON grande, cache em memória limitado para cotações/câmbio e lazy rendering das abas do Portfólio.
- `3.11` — 2026-08-09 — Documentada a tabela `secure_configs`, a migração compatível de arquivos `.enc` legados e a chave mestra padrão em `secure/config.key` fora de `data/`.
- `3.10` — 2026-08-07 — Saldo de conta-corrente passa a ser reconciliação curta (`current_balance_cents = saldo inicial + soma dos deltas de lançamentos com data <= hoje`) dentro da mesma transação imediata de escrita; `apply_balance_delta` deixa de existir; lançamentos futuros não movem o saldo. Ver [[specs/contas-correntes]].
- `3.9` — 2026-08-07 — Aba **Saúde Financeira** extraída para módulo próprio `web/modules/financial-health-view.js` (fábrica `registerFinancialHealthView`), seguindo o padrão de `trends-view.js`/`consultor-view.js`; estado local de tela migra para o módulo e `invalidateFinancialHealth` passa a ser delegado pelo `cockpit-view.js`.
- `3.8` — 2026-08-06 — Rota `GET /api/portfolio/returns`: série mensal por moeda (BRL/USD em %) com benchmarks CDI e IPCA; gráfico de linhas no drawer. Ver [[specs/rentabilidade-portfolio]].
- `3.7` — 2026-08-06 — Ajustada rota `GET /api/portfolio/returns`: série mensal consolidada (carteira inteira em BRL) vs CDI do mês, últimos 12 meses ou todo o período disponível. Ver [[specs/rentabilidade-portfolio]].
- `3.6` — 2026-08-06 — Documentada rota `GET /api/portfolio/returns` para rentabilidade da carteira por moeda com benchmark CDI. Ver [[specs/rentabilidade-portfolio]].
- `3.5` — 2026-08-06 — Documentada implementação da rota `GET /api/cockpit/calendar` e do módulo `financeiro/calendar.py`, com autenticação e validação de `Host`/`Origin`. UI da aba **Calendário** ainda pendente. Ver [[specs/cockpit-calendario]].
- `3.4` — 2026-08-04 — Documentada rota `GET /api/cockpit/calendar` para a futura aba **Calendário** do Cockpit, com contas a receber/pagar atrasadas e vencimentos de renda fixa em 30 e 60 dias. Ver [[specs/cockpit-calendario]].
- `3.3` — 2026-08-04 — Documentada rota pública `/api/latest-version`, módulo `financeiro/version_check.py` e fluxo de detecção de nova versão no Cockpit.
- `3.2` — 2026-08-04 — Atualizada descrição de `instructions-view.js` para incluir botões contextuais `?` e responsividade em telas estreitas.
- `3.1` — 2026-08-04 — Documentada view `instructions-view.js` da central de ajuda, integrada ao menu Usuário e ao orquestrador `web/app.js`.
- `3.0` — 2026-08-04 — Documentado módulo utilitário `instructions-content.js` com conteúdo estático, offline e versionado da central de ajuda.
- `2.9` — 2026-08-02 — Documentada normalização em BRL de lançamentos de conta e cartão por cotação manual ou última PTAX de venda disponível, incluindo `amount_brl_cents` em cartões.
- `2.8` — 2026-08-02 — Documentada aba **Tendências** no Cockpit (`trendsPanel`, `trends-view.js`) integrada à rota `GET /api/financial-health-trends` com gráfico mês a mês, Budget x Realizado e achados local.
- `2.7` — 2026-08-02 — Documentada UI de Preferências para configuração de IA (`aiConfigForm`, `user-admin-view.js`) integrada às rotas `/api/ai-settings`.
- `2.6` — 2026-08-02 — Documentadas rotas de Tendências (`/api/financial-health-trends`, `/api/ai-settings`, `/api/financial-health-trends/ai-summary`) e módulo `financeiro/ai_summary.py`.
- `2.5` — 2026-08-02 — Documentado módulo `financeiro/trends.py` como núcleo local de cálculo de tendências para a aba Tendências.
- `2.4` — 2026-08-02 — Documentada a tabela `user_ai_settings` e o armazenamento criptografado local de segredos de IA por usuário para a futura aba de Tendências.
- `2.3` — 2026-08-02 — Fluxo do Cockpit documentado com seletor mensal compartilhado e faturas de cartão preservadas por competência após pagamento.
- `2.2` — 2026-07-29 — Documentado metadado `emergency_reserve_eligible` também em `investment_operations`, permitindo marcar aportes de Renda Fixa/Poupança como reserva de emergência.
- `2.1` — 2026-07-29 — Documentadas rotas do Score de Saúde Financeira (`/api/financial-health-score` e `/api/financial-health-score/history`) e a validação de `months` (1-36) no histórico; descrição de `financial_health.py` atualizada para incluir função de histórico.
- `2.0` — 2026-07-28 — Documentado módulo `financial_health.py` como núcleo analítico do Score de Saúde Financeira.
- `1.9` — 2026-07-28 — Documentado metadado `emergency_reserve_eligible` em posições iniciais do Portfólio para suporte ao Score de Saúde Financeira.
- `1.8` — 2026-07-27 — Documentado endpoint público `/api/app-info` para metadados centralizados de nome e versão do app.
- `1.7` — 2026-07-23 — Documentados módulo, rota, colunas, índices e fluxo do MVP de classificação assistida local.
- `1.6` — 2026-07-09 — Histórico de Operações documentado na arquitetura com view, módulo Python e rotas de auditoria.
- `1.5` — 2026-07-05 — Configuração SMTP documentada como preferência criptografada por usuário autenticado.
- `1.4` — 2026-07-04 — Configuração de origem/rede documentada para `APP_ALLOWED_HOSTS`, `APP_ALLOWED_ORIGINS`, modo LAN e reverse-proxy HTTPS.
- `1.3` — 2026-07-03 — Persistência documenta WAL, espera por locks, transações imediatas curtas e regra de deltas atômicos para saldos.
- `1.2` — 2026-06-30 — Rotas de Cockpit/relatórios documentadas, método de `/api/portfolio/value` corrigido para `PUT`, índices atuais de performance detalhados, regra de template alinhada ao SDD e escala BRL das barras de consolidação do Portfólio documentada.
- `1.1` — 2026-06-29 — Frontmatter, tabelas de rotas e módulos por área, wikilinks e referência para ADRs.
- `1.0` — versão original.

## Relacionados

- [[requisitos]]
- [[sdd]]
- [[glossario]]
- [[adr/0001-stack-local-sem-framework]]
- [[adr/0023-configuracoes-ia-por-provedor]]
- [[adr/0002-modularizacao-frontend]]
