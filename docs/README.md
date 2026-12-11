---
tipo: produto
area: meta
status: implementado
versao: 16.79
atualizado: 2026-12-11
relacionados:
  - "[[sdd]]"
  - "[[requisitos]]"
  - "[[arquitetura]]"
tags: [meta, moc]
aliases: ["Home", "Índice", "Map of Content"]
---

# Sistema Financeiro — Documentação

> [!info] Status
> **implementado** · tipo: `produto` · atualizado em 2026-12-11 · relacionados: [[sdd]], [[requisitos]], [[arquitetura]]

## Sobre o produto

O **Sistema Financeiro** é um aplicativo gratuito e open source de finanças pessoais para controlar contas, lançamentos, cartões de crédito, faturas, investimentos, orçamento e Saúde Financeira. O produto segue uma abordagem **local-first**: os dados permanecem no computador do usuário por padrão, em um banco SQLite, sem dependência obrigatória de nuvem para o uso diário.

Para uma visão rápida, consulte o [README público do projeto](../README.md), a [página oficial do aplicativo](https://sistemafinanceiro.app.br) e a [página de download para Windows, macOS e Linux](https://sistemafinanceiro.app.br/download).

### Caminhos rápidos

- [Visão geral do produto](visao-produto.md) — proposta, princípios e estado atual dos módulos.
- [Como instalar e executar](../README.md#como-rodar-a-partir-do-código) — execução a partir do código-fonte.
- [Como baixar uma versão pronta](https://sistemafinanceiro.app.br/download) — pacotes oficiais para desktop e servidor.
- [Documentação de distribuição](distribuição.md) — geração, instalação e validação dos pacotes.
- [Arquitetura do sistema](arquitetura.md) — camadas, rotas, tabelas e fluxos principais.

> [!info] Como usar este vault
> Abra esta pasta no **Obsidian** para navegação por wikilinks, grafo de dependências e painel de tags. Funciona igualmente como markdown puro em qualquer IDE ou agente de IA. O processo de desenvolvimento está em [[sdd]].

Este é o **Map of Content (MoC)** do vault. Cada link leva ao documento canônico da área. Antes de alterar qualquer parte do app, localize a spec correspondente aqui e siga o fluxo descrito em [[sdd]].

---

## Documentos estruturais

| Documento | Descrição |
|---|---|
| [[sdd]] | Metodologia SDD: como criar e manter specs, ciclo de vida, convenções do vault. |
| [[requisitos]] | Escopo funcional completo, regras de negócio e requisitos não funcionais. |
| [[arquitetura]] | Camadas, rotas da API, tabelas, módulos Python e fluxos principais. |
| [[visao-produto]] | Direção de produto, princípios de experiência e estado atual dos módulos. |
| [[roadmap]] | Sequência de evolução, status por módulo e próximas prioridades. |
| [[glossario]] | Vocabulário de domínio com links para as specs onde cada conceito é definido. |
| [[qualidade-codigo]] | Fronteiras de responsabilidade, sinais de alerta e regras de organização do código. |
| [[distribuição]] | Regras de geração, limpeza, instalação e validação dos pacotes macOS e Windows. |
| [`README-deploy.md`](../README-deploy.md) | Guia público e genérico de rede local e servidor Linux com systemd e Nginx. A documentação operacional privada permanece fora do repositório. |
| [Política de segurança](../SECURITY.md) | Escopo de segurança, propriedades esperadas, versões suportadas e canal privado para vulnerabilidades. |
| [[seguranca]] | Transparência sobre dados locais, criptografia, tráfego externo, IA, backups, limitações e modelo de ameaças. |
| [Changelog público](../CHANGELOG.md) | Histórico de versões 2.x, compatibilidade, segurança e migração de dados por release. |
| [[templates/spec-template]] | Template obrigatório para criar novos documentos. |

---

## Specs por módulo

| Spec | Status | Área |
|---|---|---|
| [[specs/contas-correntes]] | ✅ implementado | Contas |
| [[specs/lancamentos]] | ✅ implementado | Lançamentos |
| [[specs/categorias-tags-gestao]] | ✅ implementado | Classificação |
| [[specs/cartoes]] | ✅ implementado | Cartões |
| [[specs/limites-gastos]] | ✅ implementado | Limites |
| [[specs/objetivos-financeiros]] | ✅ implementado | Objetivos financeiros |
| [[specs/classificacao-assistida]] | ✅ implementado | Classificação |
| [[specs/investimentos-portfolio]] | ✅ implementado | Investimentos |
| [[specs/relatorios]] | ✅ implementado | Relatórios |
| [[specs/importacao-dados]] | ✅ implementado | Importação |
| [[specs/historico-operacoes]] | ✅ implementado | Auditoria |
| [[specs/recuperacao-senha]] | ✅ implementado | Segurança |
| [[specs/seguranca-autenticacao]] | ✅ implementado | Segurança |
| [[specs/seguranca-transporte-externo]] | ✅ implementado | Segurança |
| [[specs/seguranca-ai-ssrf]] | ✅ implementado | Segurança |
| [[specs/sobre-app]] | ✅ implementado | Usuário |
| [[specs/instrucoes-app]] | ✅ implementado | Usuário |
| [[specs/preferencias-abas]] | ✅ implementado | Usuário |
| [[specs/frontend-modularizacao]] | ✅ implementado | Frontend |
| [[specs/bank-logos]] | ✅ implementado | Frontend |
| [[specs/tendencias-saude-financeira]] | 🚧 em implementação | Diagnóstico |
| [[specs/score-saude-financeira]] | ✅ implementado | Diagnóstico |
| [[specs/consultor]] | 🚧 em implementação | Consultor |
| [[specs/privacidade-valores]] | ✅ implementado | Privacidade |
| [[specs/alerta-nova-versao]] | ✅ implementado | Atualização |
| [[specs/rentabilidade-portfolio]] | ✅ implementado | Investimentos |
| [[specs/cockpit-calendario]] | ✅ implementado | Cockpit |
| [[specs/Update Server]] | ✅ implementado | Distribuição |
| [[distribuição]] | ✅ implementado | Distribuição |
| [[specs/landing-page]] | ✅ implementado | Institucional |
| [[specs/migracao-banco-v2]] | ✅ implementado | Migração de dados |
| [[specs/manutencao-cache-cotacoes]] | ✅ implementado | Persistência |
| [[specs/utilitarios-dominio]] | ✅ implementado | Arquitetura |
| [[specs/desconcentracao-arquitetura-v2]] | ✅ implementado | Arquitetura v2 |
| [[specs/desacoplamento-importacao-parsers]] | ✅ implementado | Arquitetura / Importação |
| [[specs/alertas-cockpit]] | ✅ implementado | Cockpit |
| [[specs/frontend-fundacao-v2]] | ✅ implementado | Frontend v2 |
| [[specs/backup-restauracao]] | ✅ implementado | Backup e restauração |
| [[specs/emprestimos-quitacao]] | 🚧 em implementação | Empréstimos e Financiamentos |
| [[specs/efeito-borboleta]] | ✅ implementado | Simulações |

---

## Specs em outros status

> Specs `rascunho`, `em-implementacao` ou `depreciado` ficam na mesma pasta `specs/` das demais — o status é sempre o campo `status` do frontmatter (e a tag `status/<valor>`), nunca a localização do arquivo. Use o painel de tags do Obsidian para filtrar por status sem depender desta tabela.

| Spec | Status | Área |
|---|---|---|
| [[specs/open-finance]] | ❌ depreciado — provedor adequado ao usuário padrão não definido; integração continua fora do escopo atual | Open Finance |
| [[specs/consolidacao-familiar]] | 📝 rascunho | Consolidação Familiar |
| [[specs/imposto-renda]] | ❌ depreciado — custo de manter regras fiscais atualizadas não compensa para uso familiar | Investimentos |
| [[specs/exportacao-dados]] | ❌ depreciado — arquivo SQLite já acessível por leitor genérico ou agente de IA | Exportação |

---

## ADRs — Decisões técnicas

| ADR | Decisão |
|---|---|
| [[adr/0001-stack-local-sem-framework]] | Servidor HTTP puro em Python, sem framework web. |
| [[adr/0002-modularizacao-frontend]] | ES Modules nativos sem build step. |
| [[adr/0003-sqlite-fonte-de-verdade]] | SQLite local como única fonte de verdade. |
| [[adr/0004-importador-xls-sem-dependencia]] | Parser `.xls` implementado sem biblioteca externa. |
| [[adr/0005-smtp-criptografado-local]] | Configuração SMTP criptografada em arquivo local. |
| [[adr/0006-classificacao-assistida-local]] | Proposta de classificação assistida por hábitos locais, com IA externa apenas como fallback opcional. |
| [[adr/0007-landing-page-institucional-isolada]] | Landing Page institucional em repositório separado, deployável pela Vercel fora da distribuição do app. |
| [[adr/0008-licenca-apache-2-0]] | App principal disponibilizado gratuitamente como projeto open source sob Apache License 2.0. |
| [[adr/0009-mais-retorno-cotas-opt-in]] | Cotas de fundos via API Mais Retorno em integração opt-in. |
| [[adr/0010-segredos-criptografados-sqlite]] | Segredos de SMTP, IA e integrações em SQLite criptografado, com chave fora de `data/`. |
| [[adr/0011-criptografia-snapshots-familiares]] | Rascunho da criptografia transportável dos snapshots familiares com `cryptography`, `scrypt` e `AES-256-GCM`. |
| [[adr/0012-fundacao-v2-contrato-e-migracao-de-dados]] | Fundação da linha 2.x com contrato congelado, schema-base canônico e migração controlada do banco 1.x para um novo banco 2.x. |
| [[adr/0013-dependencias-frontend-v2]] | ApexCharts 4.7.0 e IMask vendorizados, Command Palette nativa no padrão cmdk e virtualização compartilhada sem framework. |
| [[adr/0014-desconcentracao-fachadas-e-roteamento]] | Fachadas compatíveis, roteamento declarativo e responsabilidades internas menores na fundação v2. |
| [[adr/0015-ssrf-ai-endpoints]] | Validação de endpoints configuráveis de IA contra SSRF, com opt-in por env para provedores locais. |
| [[adr/0016-calendario-mercado-anbima]] | Calendário nacional ANBIMA persistido localmente como fonte única para dias úteis derivados de eventos B3. |
| [[adr/0019-inferencia-local-webllm]] | Inferência local WebLLM compartilhada, com prioridade local/remota e fallback consentido. |
| [[adr/0020-pesquisa-macro-consultor]] | Pesquisa macroeconômica web sem dados do usuário para enriquecer a Análise da Carteira. |
| [[adr/0021-janela-contexto-local-consultor]] | Janela de contexto do WebLLM no Consultor, limite do payload local e repetição de erros transitórios da IA remota. |
| [[adr/0022-orcamento-tokens-saida-consultor]] | Orçamento de tokens de saída do Consultor remoto: piso de 2500 e teto de 4000, contra o truncamento causado pelo raciocínio interno do Gemini. |
| [[adr/0018-backup-completo-criptografado]] | Pacote completo de backup com container ZIP e payload criptografado autenticado, validado nos runtimes distribuídos. |

---

## Design

| Documento | Descrição |
|---|---|
| [[design/design-system]] | Tokens visuais, paleta, tipografia, espaçamento, bordas e componentes. |

---

## Regra prática para qualquer mudança

```
1. Localize ou crie a spec/documento usando [[templates/spec-template]]
2. Atualize requisitos se o escopo geral mudar  →  [[requisitos]]
3. Atualize arquitetura se houver nova rota, tabela ou fluxo  →  [[arquitetura]]
4. Se houver decisão técnica não trivial, registre um ADR em adr/
5. Implemente a menor mudança que cumpre a spec
6. Atualize status, versao, atualizado e Changelog da spec
7. Mantenha o código simples e passivel de manutenção e entendimento humano
```

---

## Stack

| Camada | Tecnologia |
|---|---|
| Servidor | Python 3 (biblioteca padrão, sem framework) |
| Banco | SQLite em `data/finance.db` |
| Frontend | HTML + CSS + JavaScript (ES Modules nativos, sem build) |
| Distribuição | Pacotes macOS e Windows offline-first, com modo local padrão e modo LAN explícito |

## Licença

O Sistema Financeiro é disponibilizado gratuitamente como projeto open source sob a **Apache License 2.0** (`Apache-2.0`). Consulte o arquivo [`LICENSE`](../LICENSE) na raiz do repositório.

## Changelog

- `16.79` — 2026-12-11 — [[distribuição]] v2.21 preserva `Contents/Info.plist` como metadado-fonte versionado do bundle macOS; os binários continuam sendo gerados no CI.
- `16.78` — 2026-12-11 — Adicionado gate de qualidade no CI para suíte completa, citações de specs e bytecode; `cards-view.js` fica monitorado entre a linha-base de 1.228 e o teto operacional de 1.300 linhas, sem refatoração obrigatória imediata.
- `16.77` — 2026-12-11 — Normalizada a estrutura do MoC com frontmatter `relacionados`, callout de status e seção de relacionados; o ajuste é documental e não altera o produto.
- `16.76` — 2026-12-11 — [[distribuição]] v2.20 fixa `pefile`, dependência transitiva do PyInstaller no Windows, com hashes para destravar a auditoria de dependências em todos os runners; ajuste exclusivo de empacotamento, sem alteração da versão do aplicativo.
- `16.75` — 2026-12-11 — [[specs/sobre-app]] v1.16 e [[distribuição]] v2.19 identificam a versão corrigida do produto como `2.2.2`, com a correção do GHSA-qpv9-v244-pjr7 no instalador macOS.
- `16.74` — 2026-12-11 — [[distribuição]] v2.19 corrige a passagem de caminhos no fallback administrativo do instalador macOS e adiciona regressão contra injeção de shell privilegiado.
- `16.73` — 2026-12-11 — [[distribuição]] v2.18 atualiza `cryptography` para 51.0.1, regenera hashes e adiciona auditoria obrigatória de dependências aos workflows de PR, agenda e release.
- `16.72` — 2026-12-11 — [[arquitetura]] v4.71 registra o endurecimento do servidor de arquivos estáticos e [[specs/backup-restauracao]] v1.3 documenta a fronteira de confiança dos caminhos de backup.
- `16.71` — 2026-12-11 — [[seguranca]] v1.2 enumera endpoints externos, [[specs/alerta-nova-versao]] v1.3 adiciona opt-out e consulta manual, e [[specs/landing-page]] v2.3 documenta a verificação dos downloads; dependências runtime/build passam a ter versões fixadas.
- `16.70` — 2026-12-11 — [[distribuição]] v2.16 torna o launcher macOS universal e reproduzível no CI, remove binários pré-compilados e material operacional privado do repositório e mantém o guia público de deploy com placeholders.
- `16.69` — 2026-12-11 — [[distribuição]] v2.15 e [[adr/0013-dependencias-frontend-v2]] v1.5 passam a verificar os bytes dos vendors no CI, separar hashes upstream/repositório e preservar os fins de linha vendorizados; bytecode Python rastreado foi removido.
- `16.68` — 2026-12-11 — Adicionado [[seguranca]], guia público sobre localização dos dados, criptografia, tráfego externo, IA, backups, limitações e ausência de garantia/auditoria independente.
- `16.67` — 2026-12-11 — Adicionado o CHANGELOG público, reconstruído a partir das tags, commits e PRs da linha 2.x, com validação obrigatória das seções Segurança e Migração de dados nas releases.
- `16.66` — 2026-12-11 — Adicionada a política raiz [[../SECURITY|SECURITY.md]], alinhada ao modo local-first/LAN, às fronteiras de autenticação, backups, IA configurável e distribuição, com canal privado de reporte.
- `16.65` — 2026-12-10 — Adicionada uma entrada pública orientada a pessoas no MoC, com resumo do aplicativo de finanças pessoais, caminhos rápidos e links descritivos para instalação, downloads, arquitetura e distribuição.
- `16.64` — 2026-12-10 — [[specs/sobre-app]] v1.15 registra a versão do produto `2.2.1` (PATCH), consolidando as correções de configuração e acesso em rede, especialmente no launcher Windows.
- `16.63` — 2026-11-27 — [[specs/consultor]] v2.63 e [[adr/0019-inferencia-local-webllm]] v1.6 adicionam Qwen 2.5 0.5B e SmolLM2 135M ao catálogo local, com resumo de uso e estimativa de memória.
- `16.62` — 2026-11-27 — [[specs/consultor]] v2.62, [[specs/tendencias-saude-financeira]] v2.35 e [[adr/0019-inferencia-local-webllm]] v1.5 serializam gerações locais entre Tendências e Consultor para evitar perda cruzada do engine WebGPU.
- `16.61` — 2026-11-27 — [[specs/seguranca-autenticacao]] v1.9 impede o frontend de disparar endpoints privados antes da confirmação de `/api/me`, removendo `401` esperados ao abrir a página sem login.
- `16.60` — 2026-11-27 — [[specs/consultor]] v2.61 e [[adr/0019-inferencia-local-webllm]] v1.4 tratam `BindingError`/`GPUDeviceLostInfo` como perda da GPU, evitam warning de limpeza incompatível e orientam recarregar o Safari.
- `16.59` — 2026-11-27 — [[specs/consultor]] v2.60 e [[adr/0019-inferencia-local-webllm]] v1.3 sincronizam a tela de Preferências com preparos locais em segundo plano, cancelam o polling ao sair, forçam nova leitura ao retornar e incluem o source map do WebLLM.
- `16.58` — 2026-11-27 — [[specs/consultor]] v2.59 e [[adr/0019-inferencia-local-webllm]] v1.2 atualizam o WebLLM para 0.2.89, tornam o engine cancelável/single-flight, encerram falhas do Worker rapidamente, evitam o fallback automático pelo Worker no Safari e usam Qwen3 0.6B como fallback de memória.

- `16.53` — 2026-11-27 — [[specs/Update Server]] v1.6 e especificação operacional local v1.10 corrigem a cópia de caminho Unicode para o staging Linux do operador montado no macOS, evitando falha `chflags`.
- `16.54` — 2026-11-27 — [[specs/consultor]] v2.56 remove a referência fixa ao Edge nas mensagens de falha do adaptador WebGPU.
- `16.55` — 2026-11-27 — [[specs/score-saude-financeira]] v3.9 corrige o alinhamento do botão **Ver análise** no card de Saúde Financeira do Cockpit.
- `16.56` — 2026-11-27 — [[specs/consultor]] v2.57 corrige os controles do modelo local que permaneciam desabilitados após o engine ficar pronto.
- `16.57` — 2026-11-27 — [[specs/consultor]] v2.58 encerra preparos locais pendurados após 60 segundos e reabilita os controles do modelo.
- `16.52` — 2026-11-27 — [[specs/tendencias-saude-financeira]] v2.34 corrige a separação de listas numeradas retornadas pela IA na tela de Tendências.
- `16.51` — 2026-11-27 — [[specs/Update Server]] v1.5 e especificação operacional local v1.9 corrigem a sincronização de `docs/distribuição.md` entre a homologação e o staging do operador com normalizações Unicode diferentes.
- `16.50` — 2026-11-26 — [[specs/consultor]] v2.55 otimiza os prompts dos cards e compacta a série histórica do Score, mantendo a janela de 12 meses abaixo do orçamento local.
- `16.49` — 2026-11-26 — [[specs/consultor]] v2.54 e [[adr/0021-janela-contexto-local-consultor]] v0.5 compactam o contexto da Análise da Carteira para IA local e remota, preservando agregados e totais omitidos.
- `16.48` — 2026-11-26 — [[specs/consultor]] v2.53 corrige o contexto do card de Ralos Financeiros, incluindo série da janela, valores de orçamento e proteção contra ranking sem dados.
- `16.47` — 2026-11-26 — [[specs/consultor]] v2.52 e [[adr/0019-inferencia-local-webllm]] v1.1 priorizam a criação do engine WebLLM na página para contornar falhas do Worker no Edge, mantendo fallback e diagnóstico técnico seguro.
- `16.46` — 2026-11-26 — [[specs/consultor]] v2.51 e [[adr/0019-inferencia-local-webllm]] v1.0 diferenciam pesos baixados de engine local pronto, verificam o adaptador WebGPU e adicionam timeout/cancelamento do preparo e da inferência.
- `16.45` — 2026-11-26 — [[specs/consultor]] v2.50 e [[adr/0021-janela-contexto-local-consultor]] v0.4 compactam o payload de vencimentos para IA local e remota, agrupando ativos equivalentes e removendo projeções repetidas.
- `16.44` — 2026-11-26 — [[specs/consultor]] v2.49 diferencia respostas vazias do provedor e orienta nova tentativa ou troca de modelo.
- `16.43` — 2026-11-26 — [[specs/consultor]] v2.48 diferencia falhas de cota/limite (`429`) e orienta o usuário sem expor detalhes brutos do provedor.
- `16.42` — 2026-11-26 — [[specs/consultor]] v2.47 preserva respostas parciais do Consultor, sinaliza seções não identificadas e evita descartar conteúdo válido por falha de formatação.
- `16.41` — 2026-11-26 — Sincroniza o vault com a versão do app `2.2.0`, registra o polimento visual premium e atualiza a documentação da migração para o schema `20012`; `trends.py` fica registrado como pendência monitorada.
- `16.40` — 2026-11-01 — [[specs/consultor]] v2.36 e v2.37: prompt local acima da janela de 11.000 caracteres usa a IA remota quando permitida; a chamada remota repete erros transitórios em até 3 tentativas; e o orçamento de saída remoto sobe para piso 2500 / teto 4000 tokens. [[adr/0021-janela-contexto-local-consultor]] v0.3, [[adr/0022-orcamento-tokens-saida-consultor]] e [[arquitetura]] v4.57 registram as decisões.
- `16.39` — 2026-10-31 — [[specs/consultor]] v2.34 limita o payload do card Melhor Destino enviado ao modelo local e solicita janela de 8192 tokens; [[adr/0021-janela-contexto-local-consultor]] e [[arquitetura]] v4.56 registram a decisão.
- `16.38` — 2026-10-27 — [[specs/objetivos-financeiros]] v0.24 e [[arquitetura]] v4.54 documentam a identidade persistente dos ativos vinculados a objetivos e a migração de schema `20011`.
- `16.37` — 2026-10-20 — [[specs/sobre-app]] v1.13 registra a versão do produto `2.1.2` (PATCH).
- `16.36` — 2026-10-20 — [[specs/investimentos-portfolio]] v2.69 e [[specs/lancamentos]] v3.43 movem orientações dos aportes para ícones de informação e simplificam a referência bruta.

- `16.35` — 2026-10-20 — [[specs/investimentos-portfolio]] v2.68 implementa a isenção de IR estimado para LCI/LCA e explicita a apuração de renda fixa por lote; IOF zera ao completar 30 dias.
- `16.34` — 2026-10-20 — [[specs/investimentos-portfolio]] v2.67 e [[specs/lancamentos]] v3.42 esclarecem o total debitado nos aportes, custos opcionais e referência do valor bruto negociado.
- `16.33` — 2026-10-19 — [[specs/limites-gastos]] v1.10 impede sobrescrever definição futura independente ao editar limite herdado para outra categoria.
- `16.32` — 2026-10-19 — [[specs/seguranca-autenticacao]] v1.8 e [[arquitetura]] v4.53 passam a exigir `Cache-Control: no-store` e `Pragma: no-cache` nas respostas JSON da API.
- `16.31` — 2026-10-18 — [[specs/objetivos-financeiros]] v0.23 define e implementa o status de ritmo pela necessidade de aporte atual contra o plano original, com atenção até 20%.
- `16.30` — 2026-10-18 — Sincroniza o inventário frontend em [[specs/frontend-modularizacao]] v4.35, corrige metadados de specs e registra [[arquitetura]] v4.52 com as mudanças atuais em Limites e Objetivos.
- `16.29` — 2026-10-18 — [[specs/objetivos-financeiros]] v0.22 mantém aportes iguais nos cenários, destaca o valor planejado e confirma o uso do saldo presente dos investimentos vinculados no aporte sugerido.
- `16.28` — 2026-10-12 — [[specs/desacoplamento-importacao-parsers]] v1.0 implementa a separação de `financeiro/imports.py` em `import_utils.py`, `import_parsers.py`, `import_ofx.py` e `import_templates.py`; [[specs/importacao-dados]] v1.17 e [[arquitetura]] v4.51 sincronizados.

- `16.27` — 2026-10-11 — Remove o script inline de inicialização do `index.html` para `web/theme-init.js`, respeitando a CSP sem adicionar exceções; elimina a referência ao source map ausente do IMask para evitar erro 404 no console.
- `16.26` — 2026-10-11 — [[specs/consultor]] v2.17 registra logging operacional seguro para diagnosticar falhas remotas sem expor dados financeiros ou conteúdo da IA.
- `16.25` — 2026-10-11 — [[specs/consultor]] v2.16 especifica pesquisa macroeconômica remota sem dados do usuário para a Análise da Carteira; [[arquitetura]] v4.50 e [[requisitos]] v3.42 sincronizados; decisão registrada em [[adr/0020-pesquisa-macro-consultor]].
- `16.24` — 2026-10-11 — [[specs/consultor]] v2.15 elimina disclaimers duplicados e instrui a IA a não exibir valores monetários internos em centavos.
- `16.23` — 2026-10-11 — [[specs/consultor]] v2.14 permite recomendações educacionais de compra, veda recomendações de venda de ativos da carteira e atualiza o disclaimer.
- `16.22` — 2026-10-10 — [[specs/consultor]] v2.5 e [[adr/0019-inferencia-local-webllm]] v0.4 registram os controles do modelo local no cache privado do navegador e o comportamento em instalações por servidor.
- `16.21` — 2026-10-10 — [[specs/tendencias-saude-financeira]] v2.26 e [[specs/consultor]] v2.4 centralizam a política de IA para os dois recursos; arquitetura v4.48.

- `16.20` — 2026-10-10 — [[specs/consultor]] v2.2 e [[adr/0019-inferencia-local-webllm]] iniciam a implantação da IA local WebLLM, com download no primeiro uso e prioridade local padrão.

- `16.19` — 2026-10-10 — [[specs/importacao-dados]] v1.16 aprende correções de linhas ignoradas como duplicidades, após revalidação e sem escrita de lançamentos; arquitetura v4.46.
- `16.18` — 2026-09-27 — [[specs/recuperacao-senha]] v1.2 e [[specs/alertas-cockpit]] v1.5 definem alerta persistente quando não há recuperação por e-mail utilizável.
- `16.17` — 2026-09-27 — [[specs/lancamentos]] v3.40 e [[requisitos]] v3.35 incluem recorrência diária de conta com a opção de média histórica.
- `16.16` — 2026-09-27 — [[specs/lancamentos]] v3.40 adiciona recorrência diária de conta, incluindo média histórica.
- `16.15` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.21 adapta cards à largura útil; [[design/design-system]] v4.2 define reflow por container e contenção da navegação lateral.
- `16.17` — 2026-11-11 — [[specs/emprestimos-quitacao]] v0.61 e [[specs/lancamentos]] v3.44 permitem associar a um empréstimo cada parcela de série da categoria `loan_payment`, editada individualmente.
- `16.16` — 2026-11-11 — [[specs/emprestimos-quitacao]] v0.60 faz pagamento conciliado reduzir o contrato mesmo com revisão pendente; `adm/reparar_emprestimo_pagamento.py` ajusta contratos com pagamento reconhecido sem redução (dry-run por padrão).
- `16.15` — 2026-11-11 — [[specs/emprestimos-quitacao]] v0.58 corrige o reconhecimento de parcela vinculada editada antes da conciliação, que deixava o contrato sem atualizar parcelas restantes.
- `16.14` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.20 remove o rótulo redundante “atendido” do indicador de progresso.
- `16.13` — 2026-09-27 — Corrige o carregamento da tela de Objetivos após erro de sintaxe no gráfico; hash CSP do script inline sincronizado.
- `16.12` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.18 ajusta o gráfico de projeção, eixos e legenda para cards em duas colunas.
- `16.11` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.17 e [[specs/instrucoes-app]] v1.27 documentam cálculo e comportamento operacional de Meta, Provisão anual e Reserva contínua.
- `16.10` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.16 define reinício auditável de provisão anual e retenção de investimentos com saldo; [[specs/instrucoes-app]] v1.26 sincronizada; arquitetura v4.39 e requisitos v3.34 atualizados.
- `16.9` — 2026-09-27 — [[specs/objetivos-financeiros]] v0.15 compacta os cards e explica os tipos de objetivo; [[specs/instrucoes-app]] v1.25 sincronizada.
- `16.8` — 2026-09-27 — [[specs/efeito-borboleta]] v2.16 esclarece o resultado de amortização e reduz a ênfase das ressalvas CDI.
- `16.7` — 2026-09-27 — [[specs/emprestimos-quitacao]] v0.57 adiciona a aba Histórico para contratos quitados/arquivados e pagamentos preservados; arquitetura v4.38 e requisitos v3.33 atualizados.
- `16.6` — 2026-09-27 — [[specs/emprestimos-quitacao]] v0.56 e [[specs/efeito-borboleta]] v2.15 separam o estudo entre quitar agora (com comparação CDI automática) e amortizar (com parâmetros adicionais).
- `16.5` — 2026-09-27 — [[specs/emprestimos-quitacao]] v0.55 e [[specs/efeito-borboleta]] v2.14 simplificam a premissa CDI para a última taxa diária publicada, mantida constante como cenário hipotético.
- `16.4` — 2026-09-27 — [[specs/emprestimos-quitacao]] v0.54 e [[specs/efeito-borboleta]] v2.13 implementam a comparação indicativa entre quitação e investimento bruto dos mesmos aportes a 100% CDI no prazo original.
- `16.3` — 2026-09-26 — [[specs/emprestimos-quitacao]] v0.53 implementa a premissa automática de indexadores com histórico oficial de doze meses e sinaliza/bloqueia o principal indexado desatualizado após pagamento conciliado.
- `16.2` — 2026-09-26 — [[specs/emprestimos-quitacao]] v0.52 define a premissa futura dos indexadores pela taxa efetiva acumulada dos últimos 12 meses publicados, sinaliza revisão do principal após pagamento conciliado e amplia os testes Price/SAC × TR/IPCA/poupança.
- `16.1` — 2026-09-25 — [[specs/emprestimos-quitacao]] v0.51 torna auditoria transacional no Crédito Rotativo e corrige avalanche/bola de neve com rotativos; [[specs/historico-operacoes]] v1.5 documenta o módulo e entidade.
- `16.0` — 2026-09-25 — Registra o ciclo do alerta de troca: rascunho Price editável e lembrete marcado como lido após salvar o novo contrato.
- `15.9` — 2026-09-25 — Registra o atalho editável para abrir cadastro Price a partir do alerta de troca do Crédito Rotativo.
- `15.8` — 2026-09-25 — Registra etapa concluída do estudo individual do rotativo e atualização das instruções para pagamentos datados e comparação opcional Price.
- `15.7` — 2026-09-25 — Atualiza [[specs/efeito-borboleta]] e [[specs/emprestimos-quitacao]] com estudo individual de rotativo e comparação opcional Price.
- `15.6` — 2026-09-25 — [[specs/emprestimos-quitacao]] inicia o acompanhamento rotativo e inclui os contratos nas estratégias; estudo individual permanece em implementação.
- `15.5` — 2026-09-25 — Documenta o início da implantação de Crédito Rotativo em Empréstimos e a integração unidirecional com Conta/Cartão.
- `15.4` — 2026-09-25 — [[specs/emprestimos-quitacao]] fecha critérios e plano do Crédito Rotativo com regra explícita de mão única; [[specs/cartoes]] sincronizada.
- `15.3` — 2026-09-25 — [[specs/emprestimos-quitacao]] define convenção de taxa diária/mensal, base de dias, data de pagamento e arredondamento para Crédito Rotativo.
- `15.2` — 2026-09-25 — Rotativos têm prioridade nos estudos avalanche/bola de neve e podem ser encerrados como quitação ou troca, com alerta para cadastrar manualmente o Price.
- `15.1` — 2026-09-25 — Pagamento parcial de fatura passa a ser a origem desenhada do saldo de um card rotativo, com alerta de dados incompletos e sem duplicação contábil.
- `15.0` — 2026-09-25 — Iniciado na spec de Empréstimos o desenho do Crédito Rotativo para cheque especial e cartão, separando-o dos modelos Price/SAC.
- `14.9` — 2026-09-25 — Backup automático com destino inválido deixa de bloquear a inicialização e gera alerta na Central de Notificações.
- `14.8` — 2026-09-25 — Estratégias avalanche/bola de neve passam a incluir contratos indexados e destacar a correção estimada.
- `14.7` — 2026-09-25 — Estudo individual aplica fatores históricos TR/IPCA/poupança e mostra a hipótese anual usada para períodos futuros.
- `14.6` — 2026-09-25 — Schema `20009` e cadastro inicial de dados contratuais para indexadores; cálculos seguem em implementação.
- `14.5` — 2026-09-25 — Spec de Empréstimos reaberta para indexação TR/IPCA/poupança; Crédito Rotativo fica registrado como evolução futura própria.
- `14.4` — 2026-09-25 — Empréstimos passa a selecionar Price ou SAC prefixado, com migração compatível e guia comparativo no cadastro e na Central de Ajuda.
- `14.3` — 2026-09-25 — Cards de empréstimos deixam de interpretar campos de estimativa ausentes como valores zerados.
- `14.2` — 2026-09-25 — Central de Ajuda explica a leitura dos valores nominais e estimados do painel de empréstimos.
- `14.1` — 2026-09-25 — Central de Ajuda explica a leitura do compromisso nominal, principal e juros estimados no painel de empréstimos.
- `14.0` — 2026-09-25 — Empréstimos passa a distinguir no card compromisso nominal, principal estimado e juros futuros do modelo Price.
- `13.9` — 2026-09-25 — Empréstimos posiciona editar, arquivar e excluir no topo do card; exclusão valida senha e preserva os lançamentos associados.
- `13.8` — 2026-09-25 — Empréstimos agrupa gestão no cabeçalho dos cards e permite excluir contratos com senha, preservando os lançamentos da conta.
- `13.7` — 2026-09-25 — Estudos de empréstimos passam a compartilhar uma área de resultado abaixo dos formulários; cada nova simulação substitui a anterior.
- `13.6` — 2026-09-25 — A Central de Ajuda explica que o adicional mensal é somado à parcela contratual, enquanto a opção de redução se aplica à amortização extraordinária única.
- `13.5` — 2026-09-25 — Efeito Borboleta separa parcela, adicional e desembolso total, além de exibir os resultados abaixo dos formulários.
- `13.4` — 2026-09-25 — Empréstimos reconhecem pagamentos apenas após conciliação; schema `20007` mantém a migração segura e sinaliza vínculos pendentes legados para revisão.
- `13.3` — 2026-09-25 — Spec de Objetivos v0.14 registra a rota de visão consolidada e o compartilhamento do snapshot do Portfólio para reduzir o tempo de abertura.
- `13.2` — 2026-09-25 — Consultor distingue por moeda recursos reservados, dívidas e liquidez prevista; o destino de vencimentos considera faturas abertas e a sequência diária dos recebimentos/pagamentos. Guardrail permite análise educacional de quitação sem recomendar ativos específicos.
- `13.1` — 2026-09-25 — Efeito Borboleta validado visualmente no Safari; Consultor passa a cruzar Objetivos, Empréstimos e faturas abertas nos cards de carteira e vencimentos.
- `13.0` — 2026-09-25 — MVP de Empréstimos e Financiamentos aprovado; specs de Objetivos, Classificação e Empréstimos sincronizadas como implementadas; app atualizado para `2.1.0`.
- `12.99` — 2026-09-25 — [[specs/efeito-borboleta]] e [[specs/instrucoes-app]] adicionam ajuda contextual específica aos estudos de pagamento adicional e plano por estratégia.
- `12.98` — 2026-09-24 — [[specs/instrucoes-app]] documenta Objetivos e Empréstimos; título do módulo passa a ser **Empréstimos e Financiamentos** no menu e na tela.
- `12.97` — 2026-09-24 — [[specs/instrucoes-app]] inclui orientação geral para Objetivos Financeiros e Empréstimos.
- `12.96` — 2026-09-24 — [[specs/emprestimos-quitacao]] diferencia o ícone de Empréstimos do Portfólio com moeda, seta de pagamento e mão simplificada.
- `12.95` — 2026-09-24 — [[specs/categorias-tags-gestao]] e [[specs/emprestimos-quitacao]] definem **Empréstimos e Financiamentos** com identidade estável, preservada ao renomear.
- `12.94` — 2026-09-24 — [[specs/emprestimos-quitacao]] mostra a jornada de quitação em barra 100% preenchida pelos pagamentos, com total pago e parcelas no hover.
- `12.93` — 2026-09-24 — [[specs/emprestimos-quitacao]] alinha o formulário de cadastro e suas ações ao padrão da aba Objetivos, abrindo-o no topo do painel.
- `12.92` — 2026-09-24 — [[specs/emprestimos-quitacao]] simplifica associação pelo lançamento, recolhe o cadastro e adiciona evolução mensal de pagamentos e explicação ao arquivar.
- `12.91` — 2026-09-24 — [[specs/efeito-borboleta]] reúne estudos de Receitas/Despesas e Empréstimos em abas; cadastro e acompanhamento das dívidas permanecem em Empréstimos.
- `12.90` — 2026-09-24 — Portfólio identifica visualmente ativos vinculados a objetivos com uma bandeira compacta distinta do escudo da Reserva de Emergência.
- `12.89` — 2026-09-24 — [[specs/alertas-cockpit]] v1.3 integra lembrete de vencimento de empréstimo à Central, com navegação para o novo módulo.

- `12.88` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.19 aprovada para implementação; inicia persistência, rotas, tela Gestão → Empréstimos e simulação Price.

- `12.87` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.18 adiciona lembrete de vencimento na Central e aviso de pagamento não registrado com revisão manual.
- `12.86` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.17 invalida vínculos de pagamentos alterados e sinaliza revisão manual no empréstimo.
- `12.85` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.16 oferece redução de prazo ou de parcela para amortização extraordinária.
- `12.84` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.15 calcula automaticamente o compromisso nominal pelas parcelas restantes, com ajuste de última parcela.
- `12.83` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.14 esclarece que prazo e pagamentos sem taxa ou principal não identificam juros e registra possível campo para saldo principal.
- `12.82` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.13 torna obrigatória a quantidade de parcelas restantes e elimina a inferência do prazo.
- `12.81` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.12 aceita taxa efetiva mensal ou CET efetivo anual com conversão equivalente para a simulação.
- `12.80` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.11 mantém seguros e tarifas embutidos na parcela e identifica a projeção Price como estimativa simplificada.
- `12.79` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.10 define compromisso nominal restante como saldo exibido e data da próxima parcela como início do cronograma.
- `12.78` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.9 explicita as pendências sobre saldo-base, data-base e encargos das parcelas.
- `12.77` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.8 mantém quitação dentro de Empréstimos e explicita o Efeito Borboleta como estudo visual sem ações.
- `12.76` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.7 define taxa mensal como fonte de verdade e prazo informado como referência de consistência.
- `12.75` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.6 exige tratamento independente por moeda, inclusive nas estratégias e nos vínculos a pagamentos.
- `12.74` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.5 delimita o módulo a empréstimos e dívidas contratuais relevantes, excluindo compras parceladas de consumo.
- `12.73` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.4 delimita a V1 ao sistema Price prefixado e explicita SAC e contratos indexados como fora de escopo.
- `12.72` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.3 define cadastro do saldo atual, prestação, taxa mensal e prazo restante, exigindo taxa ou prazo no mínimo.
- `12.71` — 2026-09-24 — [[specs/emprestimos-quitacao]] v0.2 define decomposição estimada de parcelas Price usando taxa mensal ou prazo restante junto do saldo e da prestação.
- `12.70` — 2026-09-24 — Criado rascunho da spec [[specs/emprestimos-quitacao]] para cadastro manual, vinculação de pagamentos existentes e estratégias de quitação.
- `12.69` — 2026-09-24 — Backup e ADR-0018 marcados como implementados após confirmação de que os testes foram concluídos.

- `12.68` — 2026-09-24 — [[specs/open-finance]] v0.9 depreciada por ausência de provedor com onboarding adequado e por permanecer fora do escopo do produto.
- `12.67` — 2026-09-24 — [[specs/classificacao-assistida]] v1.1 adiciona contexto de conta/cartão; [[arquitetura]] v4.12 documenta os parâmetros da rota.
- `12.66` — 2026-09-24 — [[specs/classificacao-assistida]] v1.1 prioriza exemplos confirmados na mesma conta/cartão; [[arquitetura]] v4.11 sincronizada.
- `12.65` — 2026-09-24 — [[specs/objetivos-financeiros]] v0.10 garante que a Reserva de Emergência carregue sem depender de objetivos cadastrados.
- `12.64` — 2026-09-24 — [[specs/objetivos-financeiros]] v0.9 recolhe o formulário e o abre sob demanda pelo botão **+ Novo objetivo**, mantendo o fluxo de edição.
- `12.63` — 2026-09-24 — [[specs/objetivos-financeiros]] v0.8 agrupa componentes da Reserva de Emergência por carteira, com subtotal e expansão sob demanda.
- `12.62` — 2026-09-24 — [[specs/objetivos-financeiros]] v0.7 troca o roxo dos aportes futuros por azul claro via token `--chart-6`.
- `12.61` — 2026-09-23 — [[specs/objetivos-financeiros]] v0.6 consolida vínculos por investimento, incorpora saldo atual do ativo ao objetivo e remove contas correntes das origens elegíveis.
- `12.60` — 2026-09-23 — [[specs/objetivos-financeiros]] v0.5 porta objetivos, provisões, Reserva de Emergência e comparação gráfica de projeções para a arquitetura e os gráficos ApexCharts da V2.
- `12.59` — 2026-09-18 — [[specs/investimentos-portfolio]] v2.65 consolida a consulta mensal de IPCA/IGP-M e diferencia competência ainda não publicada de indisponibilidade real do SGS.
- `12.58` — 2026-09-11 — [[specs/investimentos-portfolio]] v2.64 melhora o espaçamento de quantidades longas e corrige a unidade exibida nos resgates do Histórico.
- `12.57` — 2026-09-11 — [[specs/investimentos-portfolio]] v2.63 faz o resgate descontar atomicamente o valor bruto do valor manual e padroniza a exibição de cripto e stablecoins com oito casas.
- `12.56` — 2026-09-11 — [[specs/sobre-app]] v1.12 registra o incremento PATCH do produto para `2.0.1` após a correção de resgates fracionários do Portfólio.
- `12.55` — 2026-09-11 — [[specs/investimentos-portfolio]] v2.62 e [[specs/migracao-banco-v2]] v1.8 corrigem resgates fracionários e elevam quantidades do Portfólio a oito casas no schema `20003`.
- `12.54` — 2026-09-06 — [[distribuição]] v2.8 adiciona aos três pacotes um guia genérico de servidor Linux, separado da configuração operacional pessoal em especificação operacional local.
- `12.53` — 2026-09-06 — [[specs/Update Server]] v1.4 e especificação operacional local v1.6 removem a validação privilegiada duplicada no cliente, mantendo a confirmação no script remoto.
- `12.52` — 2026-09-06 — [[specs/Update Server]] v1.3 e especificação operacional local v1.5 endurecem o pipeline `procedimento de deploy do operador` com exclusões simétricas, sincronização limpa, recuperação de falha e validação do serviço.
- `12.51` — 2026-09-06 — especificação operacional local v1.4 documenta a atualização manual do script remoto sem modificar a rotina habitual do `procedimento de deploy do operador`.
- `12.50` — 2026-09-06 — [[specs/Update Server]] v1.2 e especificação operacional local v1.3 versionam o script remoto e protegem `data/`, `secure/` e `.venv/` no deploy Linux.
- `12.49` — 2026-09-06 — especificação operacional local v1.2 e [[specs/Update Server]] v1.1 passam a refletir o pipeline real de promoção controlada e o script remoto efetivamente instalado.
- `12.48` — 2026-09-06 — especificação operacional local v1.1 fecha montagem persistente do staging do operador, primeira carga, dependência `cryptography`, firewall, script remoto de deploy, criação automática de `data/` e autenticação SSH dedicada.
- `12.47` — 2026-09-05 — Backup completo da instalação implementado e colocado em revisão: pacote `.sfbackup` AES-256-GCM, política multiusuário, cópia SQLite online, retenção, automação na abertura e restauração com salvaguarda.
- `12.46` — 2026-09-05 — Reforçado no tema claro o degradê vertical compartilhado pelos gráficos de Contas, Cartões e Evolução de Relatórios, preservando término suave e leitura das linhas.
- `12.45` — 2026-09-05 — Gráficos de saldo de Contas e evolução de Faturas passam a compartilhar com a Evolução de Relatórios a área vertical contínua do ApexCharts e a mesma família cromática entre realizado e previsão.
- `12.44` — 2026-09-05 — [[specs/migracao-banco-v2]] v1.6 e [[adr/0003-sqlite-fonte-de-verdade]] v1.2 definem migrações incrementais rastreáveis, WAL apenas na inicialização, durabilidade `FULL` e estatísticas do planner via `PRAGMA optimize`.
- `12.43` — 2026-09-05 — Criados [[specs/backup-restauracao]] e [[adr/0018-backup-completo-criptografado]], ambos em rascunho, para backup completo, restauração validada, retenção e senha criptografada em Preferências.
- `12.42` — 2026-09-05 — [[specs/open-finance]] v0.8 corrigida para refletir o suporte já existente a múltiplas tags por lançamento e seus separadores de entrada.
- `12.41` — 2026-09-05 — [[specs/open-finance]] v0.7 permanece em rascunho e documenta staging com descrição bruta/normalizada, memória local de classificação e tags de projeto; Pluggy segue como candidato enquanto não houver provedor gratuito e simples para o usuário padrão.
- `12.40` — 2026-09-04 — Snapshots de rentabilidade passam a consolidar corretamente múltiplos lotes do mesmo ativo antes da persistência.
- `12.39` — 2026-09-04 — Corrigido o baseline da primeira captura de rentabilidade para não interpretar todo o estoque histórico como aporte do mês corrente.
- `12.38` — 2026-09-04 — Corrigida a reconciliação de tabelas aditivas em bancos v2 existentes, incluindo snapshots de rentabilidade e leitura de notificações.
- `12.37` — 2026-09-04 — Rentabilidade conclui captura antes da resposta, classificação rigorosa da cobertura e aplicação dos fluxos mensais persistidos.
- `12.36` — 2026-09-04 — [[specs/rentabilidade-portfolio]] v2.5 e [[adr/0017-snapshots-rentabilidade-portfolio]] v1.0 concluem snapshots mensais, cobertura explícita e flyover agregado por moeda.
- `12.35` — 2026-09-04 — Contrato de rentabilidade ampliado com cobertura de snapshots, sem alteração das séries agregadas consumidas pelo frontend.
- `12.34` — 2026-09-04 — Rentabilidade passa a priorizar snapshots mensais persistidos, mantendo fallback aproximado para competências ainda sem cobertura.
- `12.33` — 2026-09-04 — Camada de valorização passou a fornecer metadados de origem/status para a futura captura de snapshots, mantendo fallback aproximado.
- `12.32` — 2026-09-04 — [[specs/rentabilidade-portfolio]] v2.0 entra em implementação e [[adr/0017-snapshots-rentabilidade-portfolio]] define snapshots mensais por ativo com apresentação agregada por moeda.
- `12.31` — 2026-09-04 — Rentabilidade do Portfólio passa a usar o ano civil corrente completo, com explicação explícita para aportes, aproximações e meses futuros.
- `12.30` — 2026-09-04 — Preenchimento dos gráficos de Contas e Cartões centralizado em uma camada contínua, eliminando a quebra de cor entre saldo atual e previsto.
- `12.29` — 2026-09-04 — Corrigida a renderização DOM das listas de cartões e invertido o degradê dos gráficos de contas/cartões para uma única paleta azul.
- `12.28` — 2026-09-04 — Gráficos de saldo de Contas e faturas de Cartões ganharam área degradê horizontal sob as linhas, sem alterar séries ou dados.
- `12.27` — 2026-09-04 — Fechamento dos achados UX P2/P3: Histórico responsivo, ARIA de Relatórios, microcopy do Cockpit, densidade de Sobre e atenção preventiva em Limites.
- `12.26` — 2026-09-04 — [[specs/importacao-dados]] v1.7 e [[specs/efeito-borboleta]] v1.9 adotam estados iniciais semânticos e ocultam resultados dependentes até haver dados válidos.
- `12.25` — 2026-09-04 — [[specs/frontend-modularizacao]] v4.31 reforça a acessibilidade da Busca global no WebKit com semântica modal, foco confinado e restauração segura.
- `12.24` — 2026-09-04 — [[specs/categorias-tags-gestao]] v1.2 reduz a densidade de listas extensas com busca local, subcategorias recolhíveis e menus contextuais acessíveis.
- `12.23` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.61 e [[adr/0016-calendario-mercado-anbima]] adotam calendário ANBIMA local para datas derivadas de eventos B3, sem fallback BrasilAPI.
- `12.22` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.60 inclui eventos societários B3, corrige a documentação da coluna Fonte e compartilha TLS verificado entre os provedores da agenda.
- `12.21` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.55 elimina o aviso ambíguo de indisponibilidade na aba Eventos e usa estado vazio neutro para ausência de anúncios futuros ou calendários não publicados.
- `12.20` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.54 transforma Eventos em agenda futura mensal com carteiras associadas, fonte em nota de rodapé e sessão Yahoo `calendarEvents`; [[specs/alertas-cockpit]] v1.2 reutiliza a janela limitada.
- `12.19` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.53 e [[specs/alertas-cockpit]] v1.1 limitam a consulta semanal de proventos no Cockpit, endurecem o parser e virtualizam/desmontam a aba Eventos, distinguindo Data ex de pagamento opcional.
- `12.18` — 2026-09-04 — Fundação da versão 2.0.0 encerrada: [[specs/frontend-fundacao-v2]] e [[specs/alertas-cockpit]] alcançam v1.0 implementada; eventos semanais passam a alimentar os Informativos do Cockpit.
- `12.17` — 2026-09-04 — [[specs/investimentos-portfolio]] v2.52 conclui a fundação da versão 2.0.0 com a aba Eventos: proventos históricos detectados, fonte e confirmação, sem estimativa de valor total.
- `12.16` — 2026-09-04 — [[specs/frontend-fundacao-v2]] v0.19 conclui a remoção da pré-montagem integral dos rankings de Relatórios e do preparo duplicado das linhas virtuais do Portfólio.
- `12.15` — 2026-09-04 — Workflows GitHub Actions de distribuição (macOS/Windows/Linux) atualizados para validar dependências browser vendorizadas (`web/vendor/imask/`, `web/vendor/apexcharts/`) antes da publicação. [[distribuição]] v2.6.
- `12.14` — 2026-09-04 — [[specs/frontend-fundacao-v2]] v0.18: Faturas e Histórico de Operações integrados ao virtualizador compartilhado (`virtual-list.js`); teste de contrato verifica imports e estilos.
- `12.13` — 2026-09-04 — [[specs/frontend-fundacao-v2]] v0.17 e [[adr/0013-dependencias-frontend-v2]] v1.4: Command Palette nativa (`command-palette.js`) com navegação, preferências, busca e ajuda via `Cmd/Ctrl+K`; teste de contrato verifica estrutura e acessibilidade.
- `12.12` — 2026-09-04 — [[specs/frontend-fundacao-v2]] v0.16 e [[adr/0013-dependencias-frontend-v2]] v1.3: IMask 7.6.1 vendorizado e integrado via `web/modules/input-mask.js`; máscaras monetárias aplicadas em formulários preservando parsers e formato brasileiro. [[arquitetura]] e [[specs/frontend-modularizacao]] sincronizadas.
- `12.11` — 2026-09-03 — Indexada [[specs/alertas-cockpit]] em rascunho para a reformulação dos alertas do Cockpit em indicadores dedicados (críticos e informativos) com flyout global.
- `12.10` — 2026-09-03 — Indexada [[specs/seguranca-ai-ssrf]] e [[adr/0015-ssrf-ai-endpoints]] para proteção SSRF de endpoints de IA configuráveis.
- `12.9` — 2026-09-03 — Indexada [[specs/seguranca-transporte-externo]] para TLS verificado e leitura JSON externa limitada.
- `12.8` — 2026-08-31 — Indexada [[specs/bank-logos]] e sincronizadas [[arquitetura]] e [[qualidade-codigo]] com o catálogo compartilhado e o gate automatizado de qualidade.
- `12.7` — 2026-08-30 — Preferências, Histórico, Extrato e Simulações passam a evitar recargas redundantes com invalidação segura e deduplicação de requisições.
- `12.6` — 2026-08-30 — Portfólio passa a liberar recursos de apresentação ao sair e a reaproveitar snapshot recente sem recarga redundante; specs e arquitetura sincronizadas.
- `12.5` — 2026-08-30 — Atualizadas [[arquitetura]] e [[specs/frontend-modularizacao]] para registrar estado e carregamentos coordenados como serviços de aplicação separados do composition root.

- `12.4` — 2026-08-30 — Incorporada [[qualidade-codigo]] como referência implementada para fronteiras de responsabilidade e prevenção de regressões arquiteturais.
- `12.3` — 2026-08-30 — Portfólio frontend modularizado e projeções financeiras movidas ao núcleo Python por contrato de leitura dedicado.
- `12.2` — 2026-08-30 — Implementada a desconcentração inicial da arquitetura v2, com roteamento declarativo e módulos internos de Portfólio/Cockpit. Ver [[specs/desconcentracao-arquitetura-v2]] e [[adr/0014-desconcentracao-fachadas-e-roteamento]].
- `12.1` — 2026-08-30 — Extraídos utilitários conceituais compartilhados de dinheiro, calendário, identificadores e recorrência. Ver [[specs/utilitarios-dominio]].
- `12.0` — 2026-08-30 — Implementada [[specs/manutencao-cache-cotacoes]] com retenção de 30 dias, limites e compactação controlada do cache regenerável de mercado.
- `11.99` — 2026-08-30 — Fundação frontend v2 iniciada com ApexCharts 4.7.0 local, adaptador compartilhado e migração dos gráficos existentes sem mudança de dados ou finalidade.
- `11.98` — 2026-08-30 — Criada [[specs/frontend-fundacao-v2]] v0.1 e [[adr/0013-dependencias-frontend-v2]] v1.0 para gráficos com ApexCharts MIT vendorizado, máscaras IMask, Command Palette nativa por `Cmd/Ctrl+K` e virtualização de listas extensas.
- `11.97` — 2026-08-30 — Implementada [[specs/migracao-banco-v2]] v1.0; [[arquitetura]] v3.49 e [[adr/0012-fundacao-v2-contrato-e-migracao-de-dados]] v0.2 documentam o baseline `20000`, o backup `finance-v1.bkp` e a promoção validada do novo `finance.db`.
- `11.96` — 2026-08-30 — Criada [[specs/migracao-banco-v2]] v0.1 para a migração automática e recuperável do banco 1.x ao baseline v2, preservando `finance-v1.bkp` e mantendo `finance.db` como nome do banco ativo.
- `11.95` — 2026-08-30 — [[adr/0012-fundacao-v2-contrato-e-migracao-de-dados]] define o congelamento do contrato atual, a modernização incremental e a migração controlada para um banco canônico da linha 2.x, como fundação para Open Finance e Consolidação Familiar sem antecipar automaticamente a versão `2.0.0`.
- `11.94` — 2026-08-29 — Versão `1.8.2`: corrige a auditoria do salvamento de Metas e integra a comparação definida/real/referência do perfil ao Consultor.
- `11.93` — 2026-08-29 — [[arquitetura]] v3.48 documenta a integração das Metas com o Consultor e a entidade de auditoria correspondente.
- `11.92` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.43 corrige a auditoria das Metas; [[specs/consultor]] v2.0 compara alocação definida, real e faixa de referência do perfil.
- `11.91` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.42 corrige a inicialização dos campos da aba Metas durante transições nativas.
- `11.90` — 2026-08-29 — [[design/design-system]] v4.0 padroniza marcador e desvios visuais do comparativo de alocação.
- `11.89` — 2026-08-29 — Versão `1.8.1`: [[specs/investimentos-portfolio]] v2.41 adiciona Metas de alocação e comparativo atual versus planejado; [[requisitos]] v2.9 e [[arquitetura]] v3.47 sincronizados.
- `11.88` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.40 adiciona histórico imutável de ganho/perda realizado e custo remanescente; [[requisitos]] v2.8 e [[arquitetura]] v3.46 sincronizados.
- `11.87` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.39 corrige a abertura do resgate quantitativo ao transportar a quantidade da posição até o modal.
- `11.86` — 2026-08-29 — [[specs/frontend-modularizacao]] v4.3 inventaria o autocomplete compartilhado de ativos e o cálculo reativo em modais.
- `11.85` — 2026-08-29 — Versão `1.8.0`: [[specs/investimentos-portfolio]] v2.38 e [[specs/lancamentos]] v3.25 adicionam autocomplete de ativos e resgate quantitativo FIFO com crédito líquido; [[requisitos]] v2.7 e [[arquitetura]] v3.45 sincronizados.
- `11.84` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.37 corrige o falso erro de carteira ausente ao salvar posições iniciais, inclusive Stablecoins.
- `11.83` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.36 revalida o Portfólio ao retornar à tela, sem exigir recarga manual nem forçar atualização externa de cotações.
- `11.82` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.35 torna visível o processamento e a conclusão do retorno à cotação automática.
- `11.81` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.34 e [[arquitetura]] v3.44 corrigem a restauração automática de VWRA com o símbolo Yahoo `VWRA.L`.
- `11.80` — 2026-08-29 — [[specs/investimentos-portfolio]] v2.33 e [[arquitetura]] v3.43 adicionam retorno explícito de valor manual para cotação automática.
- `11.79` — 2026-08-29 — Versão `1.7.1`: [[specs/investimentos-portfolio]] v2.32 adiciona Stablecoin como classe própria, com cotação pela moeda da carteira e compatibilidade legada; [[requisitos]] v2.6 e [[arquitetura]] v3.42 sincronizados.
- `11.78` — 2026-08-29 — [[specs/frontend-modularizacao]] v4.2 mantém o resumo pré-salvamento recolhido em lançamentos à vista e o expande em operações repetidas.
- `11.77` — 2026-08-29 — [[specs/frontend-modularizacao]] v4.1 corrige o resumo pré-salvamento para ignorar estado inicial e campos condicionais ocultos.
- `11.76` — 2026-08-29 — [[specs/frontend-modularizacao]] v4.0 e [[design/design-system]] v3.9 consolidam os seis padrões finais de UX.
- `11.75` — 2026-08-29 — [[specs/frontend-modularizacao]] v3.9 e [[design/design-system]] v3.8 padronizam estados loading, erro, vazio e informação em toda a interface.
- `11.74` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.8 e [[design/design-system]] v3.7 adicionam densidade visual configurável e persistida localmente.
- `11.73` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.7 e [[design/design-system]] v3.6 adicionam busca global local e preservação de contexto por módulo.
- `11.72` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.6 e [[design/design-system]] v3.5 mantêm abas de Portfólio/Preferências visíveis e alinham offsets sticky ao cabeçalho global.
- `11.71` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.5 e [[design/design-system]] v3.4 promovem cabeçalho sticky a padrão global e unificam filtros e tabelas.
- `11.70` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.4 e [[design/design-system]] v3.3 padronizam hierarquia, validação contextual e estado ocupado dos formulários.
- `11.69` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.3 e [[design/design-system]] v3.2: cabeçalho e abas sticky do Cockpit passam a usar superfícies opacas e contíguas, eliminando mistura visual durante a rolagem.
- `11.68` — 2026-08-28 — Versão do app elevada para `1.7.0` (MINOR): consolida a modernização da experiência com fluidez compartilhada entre módulos e o novo layout executivo/sticky do Cockpit. Ver [[specs/frontend-modularizacao]] v3.2.
- `11.67` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.2 e [[design/design-system]] v3.1: Cockpit reorganizado como painel executivo, com alertas prioritários, KPIs compactos, título/controles sticky e seções secundárias recolhíveis.
- `11.66` — 2026-08-28 — Versão do app elevada para `1.6.3` (PATCH): conclui o pacote de fluidez e acessibilidade da interface, com padrão compartilhado de abas, transições progressivas, estados ocupados localizados e proteção contra respostas obsoletas.
- `11.65` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.1 e [[design/design-system]] v3.0: transições, teclado roving e estados ocupados localizados padronizados em Cockpit, Portfólio, Relatórios, Consultor e Preferências.
- `11.64` — 2026-08-28 — [[specs/frontend-modularizacao]] v3.0 e [[design/design-system]] v2.9: Cockpit inicia modernização fluida com transições progressivas entre subtabs, atualização mensal localizada e navegação por teclado.
- `11.63` — 2026-08-28 — Versão do app elevada para `1.6.2` (PATCH): os nove cards do Consultor passam a receber valores monetários formatados em reais e o prompt impede conversões de centavos pela IA. Ver [[specs/consultor]] v1.9.
- `11.62` — 2026-08-28 — [[specs/consultor]] v1.9: todos os campos monetários dos nove cards, inclusive aninhados, passam a ter valor `_display` em reais; o prompt global elimina conversões monetárias pela IA.
- `11.61` — 2026-08-28 — [[specs/consultor]] v1.8: o card Sustentabilidade do Padrão de Vida envia valores monetários já formatados em reais e proíbe conversão dos campos em centavos pela IA, evitando respostas com escala dez vezes maior.
- `11.60` — 2026-08-28 — [[specs/importacao-dados]] v1.5: geração UTC compatível com Python 3.9 corrige a inicialização pelo launcher oficial da homologação, sem reintroduzir `datetime.utcnow()`.
- `11.59` — 2026-08-28 — Versão do app elevada para `1.6.1` (PATCH): corrige a implementação da projeção diária do Efeito Borboleta prevista para a `1.6.0`, sem caracterizar nova capacidade de produto. Ver [[specs/efeito-borboleta]] v1.5.
- `11.58` — 2026-08-28 — [[specs/efeito-borboleta]] v1.5: projeção diária de 15 pontos substitui a visão semanal e passa a indicar a data exata e se o cenário causa ou evita saldo negativo; [[arquitetura]] v3.41 sincronizada.
- `11.57` — 2026-08-28 — [[specs/efeito-borboleta]] v1.4: projeção semanal tolera combinação transitória de arquivos estáticos durante atualização, evitando erro quando o contêiner ainda não foi injetado pelo `app.js` em cache.
- `11.56` — 2026-08-28 — Auditoria código/documentação: rotas `GET` exatas, testes de contratos do frontend, timestamps UTC sem API depreciada, inventários arquiteturais e referências código↔spec sincronizados; entradas históricas duplicadas deste changelog foram consolidadas sem perda de conteúdo.
- `11.55` — 2026-08-28 — [[adr/0011-criptografia-snapshots-familiares]] v0.4 fixa `scrypt n=2^17, r=8, p=1` para o envelope v1 e registra os alvos iniciais de validação macOS Apple Silicon e Windows x86-64 com 8 GB/i5 ou equivalente.
- `11.54` — 2026-08-28 — [[specs/consolidacao-familiar]] v0.6 fecha o MVP funcional (`.sffamily` até 1 MB, Portfólio por classe, Score parcial com cobertura, limites recorrentes/aliases, snapshots arquiváveis e mensagens educativas); [[adr/0011-criptografia-snapshots-familiares]] v0.3 concentra as validações técnicas restantes.
- `11.53` — 2026-08-28 — [[specs/consolidacao-familiar]] v0.5: consolidador inclui ou atualiza seus próprios dados sob demanda usando o snapshot analítico canônico, com persistência direta no SQLite, confirmação de substituição e sem arquivo ou senha.
- `11.52` — 2026-08-28 — [[specs/consolidacao-familiar]] v0.4 e [[adr/0011-criptografia-snapshots-familiares]] v0.2 definem senha por arquivo com 8 a 128 caracteres, ao menos uma maiúscula e um número, confirmação obrigatória, troca livre para arquivos futuros e ausência de revogação sobre cópias já distribuídas.
- `11.51` — 2026-08-28 — [[specs/consolidacao-familiar]] v0.3 define `cryptography`, `scrypt`, `AES-256-GCM` e senha somente em memória; criado o rascunho [[adr/0011-criptografia-snapshots-familiares]] v0.1 com gates de PyInstaller e interoperabilidade macOS/Windows/Linux.
- `11.50` — 2026-08-28 — [[specs/consolidacao-familiar]] v0.2: snapshots importados serão persistidos em colunas analíticas normais no SQLite; a senha familiar protege o transporte e a validação ocorre em memória antes da escrita.
- `11.49` — 2026-08-28 — Criado o rascunho [[specs/consolidacao-familiar]] v0.1: snapshots mensais criptografados entre instalações, persistência isolada, cobertura por integrante, evolução histórica e Score Familiar recalculado pelos cinco pilares.
- `11.48` — 2026-08-28 — [[specs/relatorios]] v2.16: agrupamento e evolução de subcategorias corrigidos; linhas sem subcategoria preservam filtro nulo, faturas usam a competência e a série combina valores normalizados em BRL. A spec temporária da investigação foi consolidada na spec canônica.
- `11.47` — 2026-08-23 — [[specs/relatorios]] v2.13: relatório de Tags reformulado com nova rota `GET /api/reports/tags` e tabela por tag mostrando Receitas, Despesas, Saldo e Investimentos; backend centralizado em `financeiro/reports.py`. [[arquitetura]] v3.39 sincronizada.
- `11.46` — 2026-08-23 — [[specs/efeito-borboleta]] v1.3: módulo Efeito Borboleta ganha tabela de projeção semanal abaixo do gráfico, com saldo atual + 8 semanas e linhas Previsto, Simulado e Diferença; [[arquitetura]] v3.38 sincronizada.
- `11.45` — 2026-08-22 — Documentação de produto e ajuda sincronizada ao novo fluxo do Consultor: [[requisitos]] v2.5 e [[specs/instrucoes-app]] v1.9 registram seletor fechado de análises e botão **Gerar**.
- `11.44` — 2026-08-22 — [[specs/consultor]] v1.6: grade de cards substituída por seletor fechado de análises e botão único **Gerar**; período condicional de ralos fica ao lado e resposta passa a usar largura integral abaixo dos controles. [[arquitetura]] v3.36 sincronizada.
- `11.43` — 2026-08-22 — [[specs/rentabilidade-portfolio]] v1.7 e [[specs/investimentos-portfolio]] v2.31: flyover de rentabilidade ampliado para aproximadamente metade da viewport em desktop e gráfico SVG refinado, sem dependências externas.
- `11.42` — 2026-08-20 — [[specs/lancamentos]] v3.24 e [[specs/cartoes]] v2.15: modal de escopo de série recorrente com média ativa passa a explicar que editar somente a ocorrência atual não recalcula os próximos, enquanto aplicar aos próximos recalcula pela média.
- `11.41` — 2026-08-20 — Auditoria documental: [[arquitetura]] v3.35 passa a registrar a rota e o módulo do [[specs/efeito-borboleta]]; callouts de status sincronizados em [[specs/investimentos-portfolio]] v2.30, [[specs/relatorios]] v2.11 e [[specs/sobre-app]] v1.9.
- `11.40` — 2026-08-17 — [[specs/lancamentos]] v3.23 e [[specs/cartoes]] v2.14: modal de escopo de edição restaurado em séries recorrentes — o modal `Apenas este lançamento` / `Este e os próximos` volta a aparecer quando a flag de média **não** é alterada (ativa ou inativa); apenas a mudança da flag (marcar em série sem marcação ou desmarcar em série marcada) continua pulando o modal e aplicando a cascata automaticamente.
- `11.39` — 2026-08-17 — [[specs/cartoes]] v2.13: linha de referência da média no gráfico de evolução de faturas passa a usar o token `--chart-average-line` (cinza no tema claro, branca no escuro) e exibe o valor da média formatado na moeda do cartão em texto compacto ao final (lado direito) da linha. [[design/design-system]] ganha a regra do token para linhas de referência neutras.
- `11.38` — 2026-08-17 — [[specs/cartoes]] v2.12: gráfico de evolução de faturas ganha linha horizontal de referência com a média aritmética dos valores absolutos das 5 faturas em tela (2 anteriores, atual e 2 futuras), no mesmo estilo das linhas atuais (contínua, branca) e na mesma escala vertical.
- `11.37` — 2026-08-17 — [[specs/lancamentos]] v3.22 e [[specs/cartoes]] v2.11: ao editar um lançamento recorrente, o checkbox de cálculo dos próximos pela média fica habilitado — ativando a flag, a edição aplica em cascata às ocorrências futuras não conciliadas (sem modal) persistindo a marcação e recalculando valores pela média; desmarcando em série que tinha a flag, a cascata segue sem recálculo e a marcação é removida no escopo.
- `11.36` — 2026-08-16 — [[specs/consultor]] v1.5: prompt do card **Análise da Carteira** orienta completude dentro do teto de 900 tokens de saída (encerrar todas as seções, encurtando justificativas se preciso), corrigindo truncamento que bloqueava a análise com "indisponível"; [[arquitetura]] v3.34 sincronizada.
- `11.35` — 2026-08-15 — [[specs/consultor]] v1.4: correções no pós-processamento de cabeçalhos e recomendações; [[specs/frontend-modularizacao]] v2.8: modo ícones da sidebar compactado para manter todos os itens visíveis sem rolagem.
- `11.34` — 2026-08-15 — Versão do app elevada para `1.5.0` (MINOR), com perfil aplicado a todos os cards do Consultor; [[specs/frontend-modularizacao]] v2.7: grupos colapsáveis e **Cockpit** como item de primeiro nível.
- `11.33` — 2026-08-13 — Versão do app elevada para `1.4.2` (PATCH): [[specs/cartoes]] v2.9 pagamento parcial de fatura (registrada também na spec como v2.10).
- `11.32` — 2026-08-13 — [[specs/cartoes]] v2.9: pagamento parcial de fatura — botões **Pagar fatura integral** / **Pagar parte da fatura** (modal com valor); no parcial, a fatura fecha como hoje e o saldo restante é lançado na próxima fatura aberta como despesa na categoria **Empréstimos**, com descrição `Saldo da fatura MM/AAAA`. [[arquitetura]] atualizada para v3.29.
- `11.31` — 2026-08-11 — Versão do app elevada para `1.4.1` (PATCH): [[specs/tendencias-saude-financeira]] v2.21 passa a sinalizar oportunidade de revisar caixa quando o saldo previsto no fim do mês em contas de liquidez/carteira fica igual ou acima de 2x as despesas planejadas.
- `11.30` — 2026-08-11 — [[specs/lancamentos]] v3.21 e [[specs/investimentos-portfolio]] v2.29: cotações de moeda estrangeira corrigidas — formulário de Lançamentos pré-preenche a PTAX (campo manual visível se indisponível); posição inicial do Portfólio consulta PTAX; sem mais taxa `1,0` silenciosa.
- `11.29` — 2026-08-11 — [[specs/investimentos-portfolio]] v2.28: coluna **Tipo** da aba Posição mostra ícone de escudo para posições de reserva de emergência.
- `11.28` — 2026-08-11 — [[specs/lancamentos]] v3.20 e [[specs/cartoes]] v2.8: escala vertical dos gráficos de histórico de saldos (Extrato) e de evolução de faturas ampliada para a faixa 10–88 do plot (antes 24–48 e 28–74), sem aumentar a área do gráfico.
- `11.27` — 2026-08-11 — [[specs/lancamentos]] v3.19 e [[specs/investimentos-portfolio]] v2.27: helper (?) de modalidade alinhado inline ao rótulo nos dois formulários (correção de layout).
- `11.26` — 2026-08-11 — [[specs/investimentos-portfolio]] atualizada para v2.26: formulário do Portfólio equalizado com Lançamentos — modalidade em combo com helper (?); controles segmentados/chips/presets removidos do app.
- `11.25` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.18: modalidade de renda fixa (Pós/Pré/Híbrida) volta a ser combo ao lado do Indexador com helper (?); CSS de presets/chips removido (sem usos restantes).
- `11.24` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.17: checkboxes de média histórica sem moldura pill (checkbox simples); layout pill de checkboxes descontinuado no app (CSS removido).
- `11.23` — 2026-08-15 — [[specs/consultor]] v1.3 aplica perfil a todos os cards; [[specs/lancamentos]] v3.16 e [[specs/investimentos-portfolio]] v2.25 removem presets de renda fixa e refinam os controles visuais.
- `11.22` — 2026-08-15 — [[specs/consultor]] v1.2 aprofunda a Análise da Carteira; [[specs/lancamentos]] v3.15 e [[specs/investimentos-portfolio]] v2.24 simplificam o bloco visual de renda fixa.
- `11.21` — 2026-08-15 — [[specs/consultor]] v1.1 adiciona Análise da Carteira e amplia o catálogo; [[specs/lancamentos]] v3.14 remove o bloco escurecido de Fundo ou previdência.
- `11.20` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.13: **Valor investido** ocupa a mesma posição do Valor (abaixo da Descrição) no tipo Investimento — mesmo altura do valor em todos os tipos de lançamento.
- `11.19` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.12: campo Valor abaixo da Descrição em posição estável para todos os tipos; blocos escurecidos removidos também de Câmbio, Transferência e do agrupamento geral de Investimento (permanecem apenas Fundos/previdência e Renda fixa).
- `11.18` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.11: formulário de Lançamentos mais largo (até 460px) com espaçamento lateral equilibrado — 16px entre menu e formulário, iguais aos 16px entre formulário e extrato.
- `11.17` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.10: linhas simples do formulário (Valor, Repetição, Recorrência e Média) deixam de usar o bloco contextual escurecido com título em caixa alta — formulário mais denso; blocos permanecem apenas para grupos de múltiplos campos.
- `11.16` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.9: layout de Lançamentos ganha formulário compacto, blocos condicionais por tipo/categoria e lista diária mais limpa.
- `11.15` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.8: gráfico de saldos passa a usar a mesma linguagem visual refinada do gráfico de faturas.
- `11.14` — 2026-08-11 — [[specs/cartoes]] atualizada para v2.7: gráfico de evolução de faturas refinado visualmente com cards compactos e curva SVG nativa.
- `11.13` — 2026-08-11 — [[specs/lancamentos]] atualizada para v3.7: edição de lançamento avulso permite alterar a repetição para parcelado ou recorrente.
- `11.12` — 2026-08-11 — [[specs/tendencias-saude-financeira]] atualizada para v2.21: Tendências passa a sinalizar oportunidade de revisar caixa quando o saldo previsto de fim do mês em contas de liquidez/carteira fica igual ou acima de 2x as despesas planejadas.
- `11.11` — 2026-08-11 — [[specs/alerta-nova-versao]] atualizada para v1.2: validação operacional do alerta de nova versão e fallback TLS com `certifi` para ambientes Python sem bundle de certificados.
- `11.10` — 2026-08-10 — [[specs/sobre-app]] atualizada para v1.8: tela Sobre passa a exibir **Sansquer** como desenvolvedor e `darksansquer@gmail.com` como contato.
- `11.9` — 2026-08-10 — [[specs/investimentos-portfolio]] atualizada para v2.23: formulário de posição inicial do Portfólio exibe o campo CNPJ opcional também para Previdência Privada, alinhado aos Fundos (mesma integração Mais Retorno).
- `11.8` — 2026-08-10 — [[specs/investimentos-portfolio]] atualizada para v2.22: renda fixa e Poupança passam a exibir variação do dia no Portfólio (diferença do valor na curva entre hoje e o dia anterior); [[arquitetura]] v3.28 documenta o cálculo via `day_variation_cents`.
- `11.7` — 2026-08-10 — [[specs/consultor]] atualizada para v1.0 e movida para implementado; Passos 19 e 20 concluídos com homologação registrada e versão do app elevada para `1.4.0`.
- `11.6` — 2026-08-10 — [[specs/consultor]] atualizada para v0.50 com Passo 18 concluído: documentação pós-implementação sincronizada em [[arquitetura]], [[requisitos]], [[instrucoes-app]] e no MoC do vault.
- `11.5` — 2026-08-10 — [[specs/consultor]] atualizada para v0.49 com Passo 17 concluído: mocks e testes automatizados do executor de IA do Consultor.
- `11.4` — 2026-08-10 — [[specs/consultor]] atualizada para v0.48 com Passo 16 concluído: testes automatizados de API do Consultor.
- `11.3` — 2026-08-10 — [[specs/consultor]] atualizada para v0.47 com Passo 15 concluído: testes automatizados de domínio e persistência do Consultor.
- `11.2` — 2026-08-10 — [[specs/consultor]] atualizada para v0.46: desativação do Consultor confirma perda de histórico e sincroniza imediatamente a aba Consultor.
- `11.1` — 2026-08-10 — [[specs/consultor]] atualizada para v0.45: subtab Análises usa catálogo compacto à esquerda, resposta à direita e tipografia mais enxuta em telas largas.
- `11.0` — 2026-08-10 — [[specs/consultor]] atualizada para v0.44: timeout mínimo operacional de 20s no executor para reduzir indisponibilidade prematura em cards mais lentos.
- `10.9` — 2026-08-10 — [[specs/consultor]] atualizada para v0.43: removida a inserção automática de risco normalizado e endurecido o prompt para a IA classificar risco explicitamente.
- `10.8` — 2026-08-10 — [[specs/consultor]] atualizada para v0.42: payload de Portfólio do Consultor explicita centavos e inclui valores em reais formatados para reduzir erro de interpretação pela IA.
- `10.7` — 2026-08-10 — [[specs/consultor]] atualizada para v0.41: histórico de análises em subtab própria do Consultor, com filtro textual.
- `10.6` — 2026-08-10 — [[specs/consultor]] atualizada para v0.40 removendo o card "Teste de Estresse da Reserva de Emergência", já coberto pela aba Saúde Financeira.
- `10.5` — 2026-08-10 — [[specs/consultor]] atualizada para v0.39: prompt mais conciso e pós-processamento completa o disclaimer obrigatório quando só a seção final vier ausente/alterada.
- `10.4` — 2026-08-10 — [[specs/consultor]] atualizada para v0.38: pós-processamento aceita títulos com bullets e normaliza nível de risco descrito em linguagem natural.
- `10.3` — 2026-08-10 — [[specs/consultor]] atualizada para v0.37 corrigindo também a compatibilidade do card de Ralos Financeiros com o formato atual de `antecipacao_parcelas` em Tendências.
- `10.2` — 2026-08-10 — [[specs/consultor]] atualizada para v0.36 corrigindo a compatibilidade do card de Assinaturas e Recorrências com o formato atual de `assinaturas_e_servicos` em Tendências.
- `10.1` — 2026-08-10 — [[specs/consultor]] atualizada para v0.35 com ajuste fino de UX na aba Consultor: espaçamento entre calendário/status/catálogo e botões de cards em escala compacta.
- `10.0` — 2026-08-10 — [[specs/consultor]] atualizada para v0.34: Preferências deixa claro que a IA habilita o Consultor e bloqueia os controles do Consultor quando a IA geral está desligada.
- `9.9` — 2026-08-10 — [[specs/consultor]] atualizada para v0.33 com Passo 14 concluído; [[arquitetura]] v3.26 documenta a UI da aba Consultor no Cockpit.
- `9.8` — 2026-08-10 — [[specs/consultor]] atualizada para v0.32 com Passo 13 concluído; [[arquitetura]] v3.25 documenta Preferências do Consultor.
- `9.7` — 2026-08-10 — [[specs/consultor]] atualizada para v0.31 com Passo 12 concluído; [[arquitetura]] v3.24 documenta as rotas autenticadas do Consultor.
- `9.6` — 2026-08-10 — [[specs/consultor]] atualizada para v0.30 com Passo 11 concluído; [[arquitetura]] v3.23 documenta quota diária, cooldown e persistência apenas de execuções bem-sucedidas.
- `9.5` — 2026-08-10 — [[specs/consultor]] atualizada para v0.29 com Passo 10 concluído; [[arquitetura]] v3.22 documenta o pós-processamento de respostas do Consultor.
- `9.4` — 2026-08-10 — [[specs/consultor]] atualizada para v0.28 com Passo 9 concluído; [[arquitetura]] v3.21 documenta o executor de IA reutilizando `user_ai_settings`.
- `9.3` — 2026-08-10 — [[specs/consultor]] atualizada para v0.27 com Passo 8 concluído; [[arquitetura]] v3.20 documenta metadados de cotações herdados do Portfólio.
- `9.2` — 2026-08-10 — [[specs/consultor]] atualizada para v0.26 com Passo 7 concluído; [[arquitetura]] v3.19 documenta contexto minimizado por card.
- `9.1` — 2026-08-10 — [[specs/consultor]] atualizada para v0.25 com Passo 6 concluído; [[arquitetura]] v3.18 documenta Perfil Complementar criptografado por usuário.
- `9.0` — 2026-08-10 — [[specs/consultor]] atualizada para v0.24 com Passo 5 concluído; [[arquitetura]] v3.17 documenta configuração por usuário e expurgo de histórico no domínio do Consultor.
- `8.9` — 2026-08-10 — [[specs/consultor]] atualizada para v0.23 com Passo 4 concluído; [[arquitetura]] v3.16 documenta `financeiro/consultor.py`.
- `8.8` — 2026-08-10 — [[specs/consultor]] atualizada para v0.22 com Passo 3 concluído: helpers reutilizáveis de envelope JSON criptografado em memória para o Perfil Complementar.
- `8.7` — 2026-08-10 — [[specs/consultor]] atualizada para v0.21 com Passo 2 concluído; [[arquitetura]] v3.15 documenta as tabelas futuras do Consultor.
- `8.6` — 2026-08-10 — [[specs/consultor]] atualizada para v0.20 com Passo 1 concluído; [[requisitos]] v2.3 alinha regras de segurança ao [[adr/0010-segredos-criptografados-sqlite]].
- `8.5` — 2026-08-10 — [[specs/consultor]] atualizada para v0.19, ainda em rascunho, com plano de implementação transformado em passos executáveis antes do início do código.
- `8.4` — 2026-08-10 — [[specs/tendencias-saude-financeira]] v2.20 documenta indicador de fonte no card **Despesas** da aba Tendências.
- `8.3` — 2026-08-10 — [[specs/investimentos-portfolio]] v2.21 documenta resgates de Poupança consumindo aniversários por FIFO e resgate total removendo a posição aberta.
- `8.2` — 2026-08-10 — [[specs/lancamentos]] v3.6 e [[specs/investimentos-portfolio]] v2.20 ampliam o uso de CNPJ/Mais Retorno para Previdência Privada.
- `8.1` — 2026-08-10 — [[specs/lancamentos]] v3.5, [[specs/investimentos-portfolio]] v2.19 e [[arquitetura]] v3.14 documentam busca assistida de cota de fundos por CNPJ via Mais Retorno no formulário de Lançamentos.
- `8.0` — 2026-08-10 — [[specs/instrucoes-app]] atualizada para v1.7: instruções de Investimento/Aporte e Portfólio passam a detalhar fundos, cotas, preço unitário/preço médio, CNPJ e Mais Retorno.
- `7.9` — 2026-08-09 — [[specs/tendencias-saude-financeira]] atualizada para v2.19: IA passa a gerar síntese executiva integrada em 2 a 4 frases com contexto operacional agregado.
- `7.8` — 2026-08-09 — [[specs/tendencias-saude-financeira]] atualizada para v2.18: resumo local/IA deixa de repetir limites, eventos pontuais e antecipações que já aparecem como cards.
- `7.7` — 2026-08-09 — [[specs/landing-page]] atualizada para v2.1 com destaque público do Portfólio conectado a Yahoo Finance, CoinGecko, BACEN/SGS e Mais Retorno opcional.
- `7.6` — 2026-08-09 — [[specs/landing-page]] atualizada para v2.0 com nova vitrine de screenshots demonstrativos: APIs, Consultor, Tendências, Análise do Portfólio e Demonstrativos.
- `7.5` — 2026-08-09 — Fechamento dos ajustes leves de performance: removido log de debug no Portfólio, Tendências filtra por intervalo indexável, histórico do Portfólio ganha índice compatível, BMC carrega assíncrono, dashboard não anima grid estrutural e Modo Privacidade troca blur massivo por máscara textual leve.
- `7.4` — 2026-08-09 — Performance média do Portfólio/HTTP: abas do Portfólio e rentabilidade sob demanda, agrupamento renderiza só posições, cache de cotações/câmbio limitado, `ETag`/`Last-Modified` para estáticos e gzip para JSON grande.
- `7.3` — 2026-08-09 — Ajustes de performance documentados: Cockpit reaproveita snapshot em memória, histórico do Score reutiliza uma fotografia do Portfólio e cotações do Portfólio passam a paralelizar posições independentes.
- `7.2` — 2026-08-09 — Adicionado [[adr/0010-segredos-criptografados-sqlite]] e atualizada [[specs/preferencias-abas]] para v0.8 com segredos criptografados em `secure_configs` e migração compatível de arquivos legados.
- `7.1` — 2026-08-09 — [[specs/consultor]] atualizada para v0.18, ainda em rascunho, com ajustes pré-implementação sobre disponibilidade IA/Consultor/consentimento, 4 categorias e Perfil Complementar criptografado em SQLite por usuário.
- `7.0` — 2026-08-09 — [[specs/rentabilidade-portfolio]] atualizada para v1.5 com refinamento visual do gráfico de rentabilidade: linhas mais finas e pontos discretos.
- `6.9` — 2026-08-09 — [[specs/cockpit-calendario]] promovida para specs implementadas no MoC, alinhada à spec v0.8.
- `6.8` — 2026-08-09 — [[specs/efeito-borboleta]] promovida para specs implementadas no MoC, alinhada à spec v1.2.
- `6.7` — 2026-08-09 — MoC sincronizado com os arquivos de specs atuais: adicionadas as specs implementadas de Histórico de Operações, Preferências, Alerta de Nova Versão, Rentabilidade do Portfólio e Update Server; adicionada [[specs/efeito-borboleta]] em rascunho; [[specs/open-finance]] alinhada ao diretório `docs/specs/`.
- `6.6` — 2026-08-07 — [[specs/score-saude-financeira]] atualizada (v3.5): lançamentos de cartão passam a entrar no Score via `amount_brl_cents` (BRL normalizado) em todas as somas (resumo mensal, contexto de dívida e aderência a limites), alinhando com [[specs/tendencias-saude-financeira]] e a regra de normalização de moedas para cartões estrangeiros; teste de regressão adicionado.
- `6.5` — 2026-08-07 — Aba **Saúde Financeira** do Cockpit extraída para módulo próprio `web/modules/financial-health-view.js` (fábrica `registerFinancialHealthView`), seguindo o padrão de `trends-view.js`/`consultor-view.js`; estado de tela local migra para o módulo e `invalidateFinancialHealth` é delegado pelo `cockpit-view.js`. [[specs/score-saude-financeira]] em v3.4, [[specs/frontend-modularizacao]] em v2.3 e [[arquitetura]] atualizada.
- `6.4` — 2026-08-07 — [[specs/consultor]] atualizada (v0.12): adicionada a **blindagem de prompt injection** — `system_prompt` imutável com prioridade absoluta, esteira de neutralização lexical (`financeiro/consultor_injection.py`) tratando o input como dados, sinalização `injection_triggered` e pós-processamento que bloqueia recomendações de compra/venda na saída. Permanece em rascunho.
- `6.3` — 2026-08-07 — [[specs/consultor]] atualizada (v0.11): adicionada a camada **DLP (prevenção de vazamento de dados no prompt)** — esteira local de sanitização em `financeiro/consultor_dlp.py` com RegEx, dígitos verificadores de CPF, Luhn para cartões (evita falsos positivos), padrões de conta bancária e NER de nomes; ofuscação do payload com tags, retorno `dlp_triggered`, banner de alerta e reflexo no histórico (dado original nunca enviado, renderizado nem persistido). Permanece em rascunho.
- `6.2` — 2026-08-07 — [[specs/consultor]] atualizada (v0.10): adicionada a seção **Indisponibilidade e resiliência** — falhas da API externa exibem a mensagem padronizada "O Consultor está indisponível no momento", sem vazar detalhes; a pergunta que falhou não é persistida nem desconta da quota diária de 20 mensagens; cooldown de reenvio de 30s, com histórico preservado e auto-recuperação sem reenvio retroativo. Permanece em rascunho.
- `6.1` — 2026-08-07 — [[specs/consultor]] atualizada (v0.9): adicionada regra de **expurgo automático do histórico** — desabilitar a IA nas Preferências (revogação do consentimento) purga automaticamente todo o histórico de conversas (`consultor_messages`); ao reabilitar, o Consultor reinicia com histórico vazio. Permanece em rascunho.
- `6.0` — 2026-08-07 — [[specs/consultor]] atualizada (v0.8): pendência de versionamento do Perfil Complementar resolvida — `renda_mensal_aproximada` e `tolerancia_perdas` entram na v1; versionamento aditivo (append) e respostas sempre consideram o cenário atual cadastrado (histórico não é revisado com o cenário antigo). **Pendências todas resolvidas.** Permanece em rascunho.
- `5.9` — 2026-08-07 — [[specs/consultor]] atualizada (v0.7): pendência de limites de uso resolvida — pergunta máx. 600 caracteres, resposta limitada ao `max_tokens` das Preferências ou 900, contexto de histórico restrito às últimas 6 mensagens, contexto de dados minimizado e quota diária de 20 mensagens/usuário/dia (reset por data). Permanece em rascunho.
- `5.8` — 2026-08-07 — [[specs/consultor]] atualizada (v0.6): pendência do disclaimer resolvida — a exibição do disclaimer educacional ao final de cada resposta é suficiente, sem aceite explícito na ativação; o aceite do uso dos dados (`data_access_consent`) permanece obrigatório; removido o campo `disclaimer_accepted`. Permanece em rascunho.
- `5.7` — 2026-08-07 — [[specs/consultor]] atualizada (v0.5): resolvidas as pendências de provedor (reuso da config de IA das Preferências), histórico (persistido em SQLite, uma linha por mensagem em `consultor_messages`), acesso a dados (mediante pop-up de consentimento `data_access_consent`; recusa desabilita), cotações (mesmas fontes do Portfólio: Yahoo Finance, CoinGecko, PTAX, via `quote_cache`) e criptografia do Perfil Complementar (reaproveita `secure_config.py`); exemplos de uso substituídos pelas 3 sugestões transversais. Permanece em rascunho.
- `5.6` — 2026-08-07 — [[specs/cockpit-calendario]] atualizada (v0.6): novo subtítulo "Apoio no acompanhamento das suas contas" e, com `ia_ativa` verdadeiro, indicador de IA idêntico ao da aba **Tendências**; explicitado que o clique em item navega ao lançamento sem abrir o formulário de edição.
- `5.5` — 2026-08-07 — [[specs/consultor]] atualizada (v0.2): a aba **Consultor** do Cockpit passa a ser o único ponto de entrada — removido o ícone de cartola flutuante/pop-up acionável de qualquer tela — e, com a IA habilitada, a aba centraliza o campo de prompt. Permanece em rascunho.
- `5.4` — 2026-08-06 — Adicionada [[specs/open-finance]] em rascunho para conexão de contas via Conector 200/Meu Pluggy (Pluggy), com credenciais opt-in por usuário, sincronização manual e vínculo sempre manual a contas correntes; spec ainda contraria o escopo atual de [[requisitos]] e depende de resolução das pendências antes de implementação.
- `5.3` — 2026-08-06 — [[specs/consultor]] atualizada (v0.2): reutiliza configuração de IA existente (`user_ai_settings`), interface definida como pop-up acionável de qualquer tela e histórico persistido em arquivo criptografado no `DATA_DIR`.
- `5.2` — 2026-08-06 — Adicionada [[specs/consultor]] em rascunho para o módulo **Consultor Virtual** de investimentos e planejamento financeiro.
- `5.1` — 2026-08-06 — Reorganização do Map of Content: [[specs/instrucoes-app]], [[specs/landing-page]] e [[specs/score-saude-financeira]] movidas para a seção de specs implementadas; [[specs/cockpit-calendario]] permanece em `em-implementacao` na seção de specs em outros status.
- `5.0` — 2026-08-04 — Adicionada [[specs/cockpit-calendario]] em rascunho para a nova aba **Calendário** do Cockpit; especificação não implementa código, apenas documenta a aba, regras, API e plano de implementação.
- `4.9` — 2026-08-04 — [[specs/instrucoes-app]] atualizada com decisões sobre links internos, botões contextuais `?` e cobertura de todos os módulos operacionais.
- `4.8` — 2026-08-04 — Adicionada [[specs/instrucoes-app]] em rascunho para orientar o futuro módulo **Instruções** no menu Usuário.
- `4.7` — 2026-08-04 — [[specs/landing-page]] atualizada com orientação didática da seção “Como começar”, especialmente para o fluxo de Portfólio e ativos.
- `4.6` — 2026-08-04 — [[specs/landing-page]] atualizada para remover o link textual separado de notas da versão na seção de downloads.
- `4.5` — 2026-08-04 — [[specs/landing-page]] atualizada para incluir Linux e símbolos de sistema operacional nos botões de download.
- `4.4` — 2026-08-04 — [[specs/landing-page]] atualizada com downloads oficiais via última GitHub Release, cache server-side de 1h e botões Windows/macOS.
- `4.3` — 2026-08-04 — [[specs/landing-page]] atualizada para exibir Apache 2.0 na landing e contribuição voluntária via Buy Me a Coffee sem condicionar o uso gratuito.
- `4.2` — 2026-08-04 — [[specs/landing-page]] atualizada para remover PIX/cobrança e documentar download gratuito via GitHub Releases com contato apenas para sugestões/relatos.
- `4.1` — 2026-08-04 — Adicionado [[adr/0008-licenca-apache-2-0]] para registrar a adoção da Apache License 2.0 e distribuição gratuita sem suporte formal.
- `4.0` — 2026-08-03 — [[specs/landing-page]] avançou para v1.0 com regra de animação/alinhamento da árvore visual no repositório separado da landing.
- `3.9` — 2026-08-03 — [[specs/landing-page]] atualizada com seção pública de uso em família/rede local confiável.
- `3.8` — 2026-08-03 — [[specs/landing-page]] atualizada para preservar a árvore visual como metáfora de evolução financeira e evitar linguagem interna de homologação/massa fictícia na copy pública.
- `3.7` — 2026-08-03 — Registrada a remoção do diretório legado `landing-page/` do repositório principal e atualizada a regra de distribuição para a Landing Page em repositório separado.
- `3.6` — 2026-08-03 — [[adr/0007-landing-page-institucional-isolada]] e [[specs/landing-page]] atualizadas para registrar que a landing page passa a viver no repositório próprio `sistemafinanceiropage`.
- `3.5` — 2026-08-03 — [[specs/landing-page]] avançou para `em-implementacao` com adaptação inicial do template v0.app, screenshots demonstrativos e CTA manual por PIX/e-mail.
- `3.4` — 2026-08-02 — Adicionado [[adr/0007-landing-page-institucional-isolada]] para registrar a Landing Page como subprojeto independente com stack própria em `landing-page/`.
- `3.3` — 2026-08-02 — Adicionada [[specs/privacidade-valores]] como spec implementada do Modo Privacidade.
- `3.2` — 2026-08-02 — [[specs/tendencias-saude-financeira]] marcada como implementada após conclusão da reescrita opcional por IA, fallback local e testes automatizados.
- `3.1` — 2026-08-02 — [[specs/tendencias-saude-financeira]] avançou para `em-implementacao` com passo 3 concluído: núcleo local de tendências.
- `3.0` — 2026-07-31 — Adicionada [[specs/tendencias-saude-financeira]] em status `rascunho` para discutir tendências, achados e uso opcional de IA na Saúde Financeira.
- `2.9` — 2026-07-27 — Adicionada [[specs/score-saude-financeira]] em status `em-implementacao`.
- `2.8` — 2026-07-27 — Adicionada [[specs/exportacao-dados]] (depreciada) à seção "Specs em outros status".
- `2.7` — 2026-07-27 — Adicionada seção "Specs em outros status" para dar visibilidade a specs fora de `implementado` (ex.: `depreciado`) sem criar pasta separada por status — reforça que o status vive no frontmatter/tag, não na localização do arquivo.
- `2.6` — 2026-07-24 — Incluída a spec da tela Sobre no grupo Usuário.
- `2.5` — 2026-07-23 — MVP de classificação assistida concluído e documentação marcada como implementada.
- `2.4` — 2026-07-23 — MVP de classificação assistida aprovado e movido para implementação; ADR-0006 adotado.
- `2.3` — 2026-07-23 — Incluídos a spec e o ADR em rascunho para classificação assistida por hábitos locais.
- `2.2` — 2026-07-04 — Índice inclui a spec de distribuição, stack reflete macOS/Windows e reforça que novos documentos também partem do template de spec.
- `2.1` — 2026-06-30 — Regra prática ajustada para explicitar que novas specs devem usar `docs/templates/spec-template.md` como base.
- `2.0` — 2026-06-29 — Reestruturação completa do vault: frontmatter padronizado em todas as notas, glossário, ADRs, design system, template de spec, MoC como ponto de entrada único, wikilinks cruzados entre todos os documentos.
- `1.0` — versão original com documentos soltos sem estrutura de navegação.

## Relacionados

- [[sdd]]
- [[requisitos]]
- [[arquitetura]]
- [[qualidade-codigo]]
