# Changelog

Todas as mudanças relevantes do Sistema Financeiro são registradas neste arquivo.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e as versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

> Este histórico foi reconstruído em 2026-12-11 a partir das tags do repositório,
> dos commits entre releases e dos PRs #2 a #18. Não foi criada uma entrada
> fictícia para a versão 2.0.1 porque não há uma tag ou release correspondente.
> As notas de cada versão mantêm as seções obrigatórias “Segurança” e
> “Migração de dados”, mesmo quando não houve alteração nessas áreas.

## [Unreleased]

### Added

- Política de segurança pública em SECURITY.md.
- Processo de release com notas extraídas e validadas a partir deste arquivo.
- Guia público de segurança e transparência de dados em `docs/seguranca.md`,
  incluindo modelo de ameaças, tráfego externo, backups e limitações.
- Integridade de pacotes nas releases: checksum SHA-256, assinatura keyless
  Sigstore/Cosign, SBOM SPDX e atestado de proveniência do GitHub para cada
  plataforma.
- Verificação de integridade dos assets browser vendorizados com hashes dos
  bytes versionados, manifesto `web/vendor/SHA256SUMS` e gate nos três
  workflows de distribuição.
- Dependências de runtime e de empacotamento declaradas em
  `requirements.txt` e `requirements-build.txt`, com versões fixadas para
  execução do código-fonte e builds reproduzíveis.
- `cryptography` atualizado para `51.0.1`, com hashes SHA-256 regenerados
  para os requisitos runtime e de build.
- Dependência transitiva `pefile==2024.8.26`, usada pelo PyInstaller no
  Windows, adicionada ao `requirements-build.txt` com hashes SHA-256 para
  manter `pip-audit --require-hashes` reproduzível em todos os runners.

### Changed

- Organização da documentação pública e das instruções de contribuição,
  suporte e Discussions.
- Gate de qualidade adicionado ao CI para executar a suíte completa, verificar
  citações de specs e impedir o versionamento acidental de bytecode Python.
- Workflows de release preservam UTF-8 no Windows e reaplicam as notas
  validadas do CHANGELOG quando a Release já existe.
- O launcher macOS passa a ser compilado no CI como binário universal, sem
  binário pré-compilado ou caminhos pessoais no repositório; a documentação
  operacional privada fica localmente ignorada e os guias públicos usam
  placeholders.
- O template macOS mantém `Contents/Info.plist` versionado para identificar o
  executável `launcher`; somente os binários gerados do bundle continuam fora
  do repositório.
- A checagem automática de versão pode ser desabilitada com
  `SISTEMA_FINANCEIRO_DISABLE_UPDATE_CHECK=1`; a tela Sobre mantém uma ação
  manual que ignora o cache.
- A correção de `pefile` em `requirements-build.txt` é exclusivamente de
  empacotamento do Windows e não altera `APP_VERSION` nem o comportamento do
  aplicativo.
- A landing page passa a explicar a validação SHA-256, Sigstore/Cosign,
  proveniência GitHub e SBOM dos downloads oficiais.

### Segurança

- Os workflows de release agora usam OIDC, `attestations` e
  `artifact-metadata` para assinar e atestar os zips sem armazenar chaves
  privadas de longa duração.
- Auditoria obrigatória com `pip-audit` adicionada aos PRs, pushes, agenda
  semanal e aos três workflows de empacotamento; vulnerabilidades encontradas
  interrompem o job antes da geração do pacote.
- O README e o guia de segurança informam explicitamente que o software é
  fornecido sem garantia e ainda não passou por auditoria independente.
- A consulta de versão continua sem enviar dados financeiros; a checagem
  automática pode ser desligada e a consulta manual é explícita. As
  configurações de Private vulnerability reporting, Secret Scanning, Push
  Protection, Dependabot Security Updates e CodeQL ficam registradas na
  configuração do repositório.
- O servidor HTTP deixou de construir caminhos de filesystem diretamente a
  partir da URL recebida: arquivos estáticos são resolvidos por índice
  confiável, segmentos de travessia e caracteres de controle são rejeitados e
  os tipos MIME usados nos cabeçalhos são fixos.

### Migração de dados

- Nenhuma migração de banco acompanha esta prévia.

## [2.2.2] - 2026-12-11

### Fixed

- Corrigida a vulnerabilidade de injeção de shell no fallback administrativo
  do instalador macOS (GHSA-qpv9-v244-pjr7). `APP_SOURCE` passa como
  argumento ao AppleScript e o shell privilegiado usa `quoted form of`.

### Segurança

- Esta é a versão corrigida do instalador macOS. Caminhos contendo apóstrofos,
  aspas, barras invertidas ou quebras de linha não são mais interpolados como
  comandos executados como administrador.

### Migração de dados

- Nenhuma migração de banco é necessária para esta correção.

## [2.2.1] - 2026-12-10

### Changed

- Ajustada a configuração de rede para separar execução local, modo LAN e
  servidor publicado.
- Atualizados os launchers, as instruções de instalação e a documentação de
  operação para refletir a URL e as allowlists configuráveis. [PR #18]

### Fixed

- Corrigida a detecção de interface IPv4 e a propagação de APP_URL,
  APP_ALLOWED_HOSTS e APP_ALLOWED_ORIGINS no launcher Windows.
- O launcher informa explicitamente quando não encontra uma interface de rede
  elegível, em vez de iniciar com uma URL inválida.

### Segurança

- O modo LAN continua restrito a redes confiáveis; acesso remoto deve usar
  reverse-proxy com HTTPS.
- Removidos defaults dependentes da infraestrutura pessoal do mantenedor dos
  scripts e da configuração distribuível.

### Migração de dados

- Nenhuma alteração de schema ou conversão de dados nesta versão.
- A atualização preserva data/, secure/ e os bancos locais existentes.

## [2.2.0] - 2026-11-28

### Added

- Catálogo de modelos locais WebLLM, seleção de modelo e execução local
  compartilhada entre Consultor e Tendências de Saúde Financeira.
- Novas análises de Cockpit, tendências, eventos de carteira e contexto
  financeiro para o Consultor.
- Configuração por provedor de IA, incluindo provedores locais e remotos.

### Changed

- Atualizada a camada WebLLM para 0.2.89 e reorganizados os fluxos de
  preparação, cancelamento, fallback e diagnóstico do engine local.
- Revisados o design system, o Cockpit, os gráficos, os relatórios e a
  visualização de extratos de contas e cartões.
- Compactado o contexto enviado ao Consultor para preservar os agregados
  financeiros relevantes dentro dos limites dos modelos.
- Melhoradas acessibilidade, responsividade, estados vazios e mensagens de
  erro na experiência principal. [PR #17]

### Fixed

- Corrigidos estados de carregamento, perda de GPU/WebGPU, respostas parciais,
  limites de tokens e falhas transitórias dos provedores de IA.
- Corrigidos cálculos e apresentações de alertas, dívidas abertas, tendências,
  rentabilidade e eventos de carteira.

### Segurança

- As configurações por provedor continuam armazenadas localmente em
  configurações protegidas, sem incluir segredos no repositório.
- A execução local permanece prioritária e o compartilhamento de dados com
  provedores remotos depende de consentimento e configuração explícita.
- Mantidas as validações contra SSRF, limites de transporte externo e falha
  segura das integrações configuráveis.

### Migração de dados

- A migração versionada 20012 cria configurações por provedor de IA e adiciona
  a seleção persistente do modelo local.
- A migração é idempotente e preserva as preferências existentes do Consultor;
  não exige recadastro de dados financeiros.

## [2.1.2] - 2026-11-17

### Added

- Evolução dos Objetivos Financeiros e dos Limites, incluindo vínculos mais
  estáveis entre objetivos e ativos de investimento.
- Ajustes de IA e preparação dos fluxos locais e remotos. [PR #14]

### Changed

- Refinados os cálculos, estados e telas de objetivos, limites, empréstimos e
  investimentos.
- Melhoradas as mensagens e os controles de configuração da IA.

### Fixed

- Corrigidos cenários de edição de limites herdados, ritmo de objetivos e
  referências de ativos vinculados.

### Segurança

- Mantidos o armazenamento local protegido de configurações sensíveis e os
  controles de autenticação, sessão e transporte já introduzidos na v2.
- Ajustes de IA não expõem credenciais ou payloads financeiros em mensagens de
  erro.

### Migração de dados

- A migração versionada 20011 adiciona asset_key aos vínculos de financiamento
  de objetivos e cria índice único para manter a identidade dos ativos.
- A migração preserva os vínculos existentes e pode ser executada em bancos
  já usados sem recriar o banco do usuário.

## [2.1.1] - 2026-10-10

### Added

- Importação de extratos OFX, com normalização, ajustes, classificação e
  controles para contas e cartões. [PR #10]
- Alertas e orientações relacionados a senhas e autenticação. [PR #9]

### Changed

- Reorganizado o pipeline de importação para separar parser, templates,
  utilitários e ajustes persistidos.
- Melhoradas as telas de importação, notificações e mensagens de validação.

### Fixed

- Corrigidos casos de importação, conciliação e reaproveitamento de correções
  em lançamentos futuros.

### Segurança

- A importação valida a estrutura do arquivo antes de processar dados e evita
  que conteúdo abusivo seja tratado como uma operação financeira válida.
- Reforçadas as orientações de senha sem registrar credenciais em logs ou
  mensagens públicas.

### Migração de dados

- O schema de ajustes de importação é criado de forma idempotente e pode ser
  incorporado a bancos existentes sem remover lançamentos.
- Não há conversão destrutiva de dados financeiros nesta versão.

## [2.1.0] - 2026-09-27

### Added

- Objetivos financeiros com metas, aportes, projeções e acompanhamento.
- Empréstimos, financiamentos, amortização, parcelas e dívidas rotativas.
- Recorrência diária e ajustes relacionados ao calendário de lançamentos.
  PRs #7 e #8.

### Changed

- Centralizadas as regras de cálculo e de reconciliação de empréstimos no
  núcleo Python.
- Atualizadas categorias, limites, Cockpit e telas de acompanhamento para os
  novos fluxos financeiros.

### Fixed

- Corrigidos pagamentos vinculados, parcelas reconciliadas, projeções e
  compatibilidade com categorias antigas.

### Segurança

- Os novos domínios seguem as mesmas fronteiras de autenticação, autorização,
  auditoria e validação de origem da aplicação.
- Nenhuma credencial ou dado financeiro é enviado a serviço externo para usar
  objetivos ou empréstimos.

### Migração de dados

- As migrações 20004 a 20010 criam objetivos e empréstimos e adicionam campos
  de compatibilidade, mantendo os lançamentos existentes.
- Pagamentos legados que exigem revisão são marcados para análise, sem
  alterar silenciosamente o histórico financeiro.

## [2.0.2] - 2026-09-18

### Added

- Configuração de backup, retenção e senha de pacotes de backup.
- Modo servidor e ajustes de distribuição para uso local e em rede.
- Melhorias de portfólio, antecipação, limites e gráficos. PRs #3 a #6.

### Changed

- Melhorada a experiência visual de gráficos e o tratamento de posições de
  investimentos.
- Reforçada a operação dos pacotes e dos launchers para diferentes ambientes.

### Fixed

- Corrigidos cálculos de quantidade, antecipação de parcelas e cenários de
  atualização de portfólio.

### Segurança

- Configurações e senhas de backup permanecem protegidas e fora dos pacotes
  distribuíveis.
- Mantidos os limites de rede e as validações de Host/Origin para o modo
  servidor.

### Migração de dados

- As migrações 20002 e 20003 adicionam configurações de backup e aumentam a
  precisão das quantidades de investimentos.
- A conversão de precisão é aplicada aos valores existentes dentro de
  transação, preservando o significado dos dados.

## [2.0.0] - 2026-09-05

### Added

- Fundação da linha 2.x com arquitetura modular, banco SQLite versionado,
  Cockpit, Relatórios, Portfólio, eventos, calendário de mercado e frontend
  sem build step.
- ApexCharts 4.7.0 e IMask 7.6.1 vendorizados, Command Palette e melhorias de
  acessibilidade.
- Base documental com specs, ADRs, requisitos, arquitetura e workflows de
  distribuição. [PR #2]

### Changed

- Reorganizadas as responsabilidades do backend e do frontend, centralizando
  regras financeiras em financeiro/.
- Melhorados carregamento, paginação, virtualização, cache, ciclo de vida dos
  gráficos e uso de memória no Safari.
- A migração mantém finance.db como banco ativo e preserva o banco legado como
  finance-v1.bkp antes da promoção.

### Fixed

- Corrigidos cálculos de saldo, dívida aberta, projeções, rentabilidade,
  parcelas vencidas, cotações e estados de telas extensas.

### Segurança

- Removidos fallbacks TLS inseguros e compartilhado o contexto TLS verificado
  nas integrações externas.
- Adicionadas proteções contra SSRF, validação de hostname, porta, IP,
  redirecionamentos e DNS pinning nos endpoints configuráveis de IA.
- Adicionados limites de resposta externa, allowlist para provedores locais e
  proteção de importações potencialmente abusivas.

### Migração de dados

- Criada a migração automática e recuperável do banco legado 1.x para o schema
  canônico 2.x.
- O banco original é preservado como finance-v1.bkp; se a validação falhar, a
  promoção é interrompida e o original permanece intacto.
- A migração inicial e as migrações incrementais são rastreadas por
  user_version e schema_migrations.

[Unreleased]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.2.2...HEAD
[PR #2]: https://github.com/sansquer77/Sistema-Financeiro/pull/2
[PR #7]: https://github.com/sansquer77/Sistema-Financeiro/pull/7
[PR #8]: https://github.com/sansquer77/Sistema-Financeiro/pull/8
[PR #9]: https://github.com/sansquer77/Sistema-Financeiro/pull/9
[PR #10]: https://github.com/sansquer77/Sistema-Financeiro/pull/10
[PR #14]: https://github.com/sansquer77/Sistema-Financeiro/pull/14
[PR #17]: https://github.com/sansquer77/Sistema-Financeiro/pull/17
[PR #18]: https://github.com/sansquer77/Sistema-Financeiro/pull/18
[2.2.2]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.2.1...v2.2.2
[2.2.1]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.2.0...v2.2.1
[2.2.0]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.1.2...v2.2.0
[2.1.2]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.1.1...v2.1.2
[2.1.1]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.1.0...v2.1.1
[2.1.0]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.0.2...v2.1.0
[2.0.2]: https://github.com/sansquer77/Sistema-Financeiro/compare/v2.0.0...v2.0.2
[2.0.0]: https://github.com/sansquer77/Sistema-Financeiro/releases/tag/v2.0.0
