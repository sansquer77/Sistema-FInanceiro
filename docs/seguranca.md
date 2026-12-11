---
tipo: produto
area: seguranca
status: implementado
versao: 1.3
atualizado: 2026-12-11
relacionados:
  - "[[../SECURITY|Política de segurança]]"
  - "[[requisitos|Requisitos]]"
  - "[[arquitetura|Arquitetura]]"
  - "[[specs/backup-restauracao]]"
  - "[[specs/seguranca-transporte-externo]]"
  - "[[specs/seguranca-ai-ssrf]]"
  - "[[adr/0010-segredos-criptografados-sqlite]]"
  - "[[adr/0018-backup-completo-criptografado]]"
tags: [produto, "area/seguranca", "status/implementado"]
aliases: ["Segurança e transparência de dados", "Modelo de ameaças"]
---

# Segurança e transparência de dados

> [!info] Status
> **implementado** · versão: `1.3` · área: `seguranca` · atualizado em 2026-12-11 · relacionados: [[../SECURITY|Política de segurança]], [[requisitos|Requisitos]], [[arquitetura|Arquitetura]]

## Aviso importante

O Sistema Financeiro é fornecido gratuitamente e **sem garantia**, conforme a
licença e os limites descritos no repositório. O projeto **ainda não passou por
auditoria de segurança independente**. Esta página descreve o funcionamento
observado e as proteções implementadas; não é uma promessa de que o software
esteja livre de vulnerabilidades, nem substitui a avaliação do usuário ou do
operador responsável pela instalação.

O aplicativo não é uma instituição financeira, não movimenta dinheiro e não
substitui orientação contábil, jurídica ou de investimentos. Cotações e
respostas do Consultor são informações auxiliares e podem estar atrasadas,
incompletas ou incorretas.

## Problema

Quem usa um sistema financeiro precisa saber onde os dados ficam, quais
segredos recebem proteção adicional, quais informações podem sair pela rede e
como um backup pode ser criado e restaurado. O objetivo deste documento é
explicitar essas fronteiras e as limitações conhecidas, sem sugerir uma
privacidade ou uma criptografia que o produto não oferece.

## Usuário

Usuários finais, responsáveis por instalações compartilhadas em rede local e
mantenedores que precisam avaliar o risco antes de ativar integrações externas,
IA remota ou backups automáticos.

## Jornada

1. O usuário instala o aplicativo e mantém o banco e os arquivos de runtime em
   uma pasta local sob seu controle.
2. O usuário configura, se desejar, cotações, SMTP, Mais Retorno e IA. Essas
   integrações são opcionais e podem enviar requisições a terceiros.
3. O usuário escolhe entre inferência local no navegador, IA remota consentida
   ou um fallback determinístico, conforme a configuração do Consultor.
4. O usuário define um destino e uma senha para criar pacotes `.sfbackup`
   criptografados e pode validar o pacote antes de restaurá-lo.
5. O operador protege o computador, o diretório de dados, a rede local, a chave
   mestra e os backups de acordo com o nível de exposição escolhido.

## Onde os dados ficam

| Dado ou artefato | Local padrão | Proteção e observação |
|---|---|---|
| Banco financeiro principal | `data/finance.db` | SQLite local, com WAL. **Não é criptografado em repouso por padrão**; o acesso depende das permissões do sistema operacional e da proteção do computador. |
| Dados de runtime | `data/` e subdiretórios de runtime | Podem conter banco, cache de cotações, logs e arquivos temporários. O diretório inteiro deve permanecer fora de repositórios e pacotes públicos. |
| Dados em outra pasta | `SISTEMA_FINANCEIRO_DATA_DIR` | O operador pode definir uma raiz alternativa; a mesma responsabilidade de proteção se aplica. |
| Segredos de integrações | `secure_configs.payload_enc` no SQLite | SMTP, IA, Mais Retorno e senha lembrada de backup são persistidos em envelopes criptografados. Arquivos `.enc` antigos continuam compatíveis durante a migração. |
| Chave mestra dos segredos | `secure/config.key` por padrão, ou `SISTEMA_FINANCEIRO_CONFIG_KEY` / `SISTEMA_FINANCEIRO_CONFIG_KEY_PATH` | Fica fora de `data/` por padrão e recebe permissões restritas. A proteção do arquivo e do sistema operacional continua sendo responsabilidade do operador. |
| Backup | Diretório escolhido pelo usuário, em arquivo `.sfbackup` | O payload financeiro é protegido por AES-256-GCM com chave derivada por scrypt. O pacote não deve ser tratado como público. |
| Modelo local de IA | Cache privado do perfil do navegador | Os pesos do modelo não ficam no banco nem no instalador principal. O primeiro uso pode fazer download dos pesos; o prompt da análise local permanece no navegador. |

O aplicativo não faz sincronização automática do banco com uma nuvem própria.
Copiar `data/`, `secure/` ou backups para serviços de nuvem, pastas
compartilhadas ou dispositivos removíveis é uma decisão do usuário e passa a
seguir também a política de segurança desse destino.

## Modelo de ameaças e fronteiras de confiança

### Ativos protegidos

- histórico financeiro, saldos, lançamentos, contas, cartões, investimentos,
  dívidas, objetivos e tags;
- senhas, tokens de sessão, chaves de API, credenciais SMTP e chave mestra;
- backups e arquivos importados;
- integridade dos cálculos, do banco e dos pacotes distribuídos.

### Atores e entradas não confiáveis

- outro usuário da mesma instalação ou cliente conectado pela LAN;
- navegador, requisições HTTP, cabeçalhos `Host`/`Origin`, formulários e
  arquivos enviados;
- arquivos de backup ou importação adulterados;
- endpoint de IA configurado pelo usuário ou operador;
- respostas e disponibilidade de provedores externos;
- conteúdo e artefatos usados durante build, release e distribuição.

### Fronteiras e controles

| Fronteira | Risco principal | Controle esperado | Limitação residual |
|---|---|---|---|
| Navegador → servidor Python | Requisição sem autenticação ou mutação indevida | Sessão, autorização por usuário/instalação, validação de `Host`/`Origin` e cookies protegidos | Um computador ou perfil de navegador já comprometido pode observar a sessão. |
| Processo → sistema de arquivos | Leitura de banco, chaves ou escrita fora do diretório autorizado | Caminhos validados, diretórios de runtime separados e permissões restritas em arquivos sensíveis | O app não substitui as permissões, criptografia de disco ou antivírus do sistema operacional. |
| Cliente LAN → servidor | Exposição involuntária de credenciais e dados | LAN explícita, allowlists de host/origem e alerta quando a exposição usa HTTP | LAN não é uma fronteira de confiança contra todos os dispositivos da rede. Acesso remoto exige HTTPS. |
| Aplicativo → provedor externo | Vazamento de identificadores, contexto financeiro ou credenciais | HTTPS/TLS validado para endpoints públicos; STARTTLS quando habilitado no SMTP; bloqueio de redirecionamentos e validação anti-SSRF para IA | SMTP manual pode ser configurado sem STARTTLS, e IA privada pode usar HTTP somente com opt-in e allowlist explícitos. Essas exceções não protegem o tráfego contra escuta na rede. |
| Build → pacote → usuário | Artefato adulterado ou origem desconhecida | Checksums SHA-256, assinatura Sigstore/Cosign, SBOM e atestado de proveniência nas Releases | A assinatura comprova origem e integridade do artefato, não a ausência de defeitos no código. |

## O que é protegido e o que não é

### Proteções implementadas

- Senhas de usuários são armazenadas como hashes PBKDF2-HMAC-SHA256 com salt;
  tokens de sessão são armazenados apenas como hashes SHA-256.
- Configurações de SMTP, IA, Mais Retorno e senha lembrada de backup são
  armazenadas como payloads criptografados em `secure_configs`, com a chave
  mestra fora de `data/` por padrão.
- O backup `.sfbackup` usa AES-256-GCM, scrypt, salt e nonce aleatórios,
  manifesto com hashes e validação antes da restauração.
- A troca ou recuperação de senha revoga sessões do usuário.
- Endpoints configuráveis de IA são validados contra SSRF, redirecionamentos,
  DNS rebinding e acesso privado sem opt-in e allowlist.
- Os pacotes oficiais não incluem `data/`, `secure/`, bancos, credenciais ou
  dados pessoais.

### Limites que o usuário deve considerar

- O `finance.db` não é um banco criptografado por padrão. Uma pessoa com acesso
  suficiente ao computador ou ao disco pode ler seus dados diretamente.
- O modo Privacidade apenas oculta valores na interface; não protege o banco,
  as respostas JSON, o DevTools, logs, backups ou exportações.
- A chave mestra protege configurações criptografadas, mas não substitui a
  proteção do sistema operacional, do disco ou do diretório `secure/`.
- A senha do backup é necessária para abrir o pacote. Se ela for perdida, o
  pacote pode se tornar irrecuperável.

## O que pode sair pela rede

Nenhuma dessas integrações é necessária para o uso financeiro local básico.
Quando ativadas ou acionadas, o app mantém cache local quando aplicável, mas o
nível de proteção do transporte depende da integração e da configuração:

- APIs públicas de cotações, verificação de versão e provedores públicos de IA
  usam HTTPS com validação TLS.
- SMTP usa STARTTLS quando `use_tls=true`; em configuração manual,
  `use_tls=false` permite SMTP sem criptografia de transporte e deve ser usado
  somente em uma rede sob controle do operador.
- IA customizada/local aceita `http://` somente quando
  `AI_ALLOW_PRIVATE_ENDPOINTS=true` e uma allowlist explícita de hosts ou
  endpoints está configurada. Esse modo é apropriado apenas para um endpoint
  privado em rede confiável; não é uma garantia de confidencialidade em
  trânsito.

| Recurso | Quando ocorre | Dados enviados ou observáveis | Destino |
|---|---|---|---|
| Cotações de ações, ETFs, FIIs e calendário de eventos | Ao carregar ou atualizar posições/eventos elegíveis | Ticker/símbolo, moeda, janela de consulta e metadados técnicos da requisição | Yahoo Finance; eventos podem consultar B3, Nasdaq e Yahoo conforme o ativo |
| Criptoativos | Ao cotar cripto ou stablecoin | Identificador do ativo e moeda de referência | CoinGecko; Yahoo pode ser usado como fallback |
| PTAX e indexadores | Ao converter moeda ou calcular indexadores | Série do Banco Central, datas e quantidade de observações | APIs públicas do Banco Central/SGS |
| Cotas de fundos | Somente com Mais Retorno ativado, CNPJ e carteira BRL compatíveis | Identificador derivado do CNPJ, datas da cotação e chave no cabeçalho `X-Api-Key` | API Mais Retorno |
| IA remota / Consultor | Somente quando a IA remota está configurada, habilitada e escolhida ou usada como fallback consentido | Prompt do sistema e contexto financeiro minimizado da análise selecionada; a chave vai no mecanismo de autenticação do provedor, não no texto do prompt | Provedor configurado, como OpenAI, Anthropic, Google, DeepSeek ou endpoint customizado; HTTPS é obrigatório por padrão |
| IA privada/customizada | Somente com `AI_ALLOW_PRIVATE_ENDPOINTS=true` e allowlist explícita | Mesmo contexto minimizado da análise; o esquema pode ser HTTP para o endpoint privado autorizado | Serviço local ou de rede privada escolhido pelo operador; HTTP não cifra o tráfego |
| Pesquisa macro do Consultor | Quando o enriquecimento macro é solicitado | Pergunta macro genérica; não inclui o contexto financeiro do usuário | Provedor de IA configurado |
| IA local WebLLM | No primeiro preparo ou atualização do modelo | Pesos e arquivos do modelo para o cache privado do navegador; o contexto da análise é processado localmente | Origem de download dos pesos fixada pelo runtime WebLLM |
| SMTP e recuperação de senha | Quando o usuário configura e usa recuperação ou notificações | Endereço do destinatário, mensagem e metadados necessários ao envio | Servidor SMTP configurado pelo operador; STARTTLS depende de `use_tls` |
| Verificação de versão | Quando o fluxo de atualização consulta a versão disponível | Versão local e metadados da consulta, sem dados financeiros | Endpoint oficial de versão/release |

### Endereços e endpoints

O app não envia dados para todos os endereços abaixo em toda execução. Cada
linha depende do módulo usado, da configuração do operador ou de uma ação
explícita do usuário.

| Endereço | Quando o app acessa | Observação |
|---|---|---|
| `https://sistemafinanceiropage.vercel.app/api/latest-version` | Checagem automática de versão, quando não desabilitada | Consulta metadados da versão e usa cache de até 1 hora. |
| `https://sistemafinanceiropage.vercel.app/api/latest-version?force=1` | Botão **Verificar atualizações** na tela Sobre | Consulta manual, ignora o cache e continua disponível com o opt-out automático ativo. |
| `https://api.github.com/repos/sansquer77/Sistema-Financeiro/releases/latest` | Backend da Landing Page ao servir downloads e a API de versão | Chamada server-side; o app não envia o banco ou dados financeiros. |
| `https://query1.finance.yahoo.com/` e `https://query2.finance.yahoo.com/` | Cotações, eventos e dividendos compatíveis | Envia símbolos, períodos e parâmetros técnicos. |
| `https://fc.yahoo.com` | Obtenção do cookie temporário usado na consulta de eventos do Yahoo | Não envia dados financeiros; participa apenas da autenticação técnica da consulta. |
| `https://api.coingecko.com/api/v3/simple/price` | Cotações de criptoativos | Envia identificadores dos ativos e moeda de referência. |
| `https://api.bcb.gov.br/` e `https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/` | PTAX e séries de indexadores | Envia séries e datas; não envia lançamentos. |
| `https://www.anbima.com.br/feriados/arqs/feriados_nacionais.xls` | Atualização do calendário de dias úteis | Baixa o calendário público e persiste uma cópia local. |
| `https://sistemaswebb3-listados.b3.com.br/` | Eventos de ativos listados na B3 | Consulta pública conforme o ativo selecionado. |
| `https://api.nasdaq.com/` | Dividendos de ativos Nasdaq | Consulta pública conforme o ativo selecionado. |
| `https://data.maisretorno.com/` | Somente com Mais Retorno habilitado | Envia identificador derivado do CNPJ, datas e chave no cabeçalho. |
| `https://api.openai.com/`, `https://api.anthropic.com/`, `https://generativelanguage.googleapis.com/`, `https://api.deepseek.com/` | Somente quando o provedor de IA remoto correspondente é configurado e usado | O contexto minimizado da análise pode ser enviado; HTTPS é exigido por padrão. |
| URL customizada de IA | Somente quando o operador configura um endpoint customizado | HTTP só é aceito para endpoint privado com `AI_ALLOW_PRIVATE_ENDPOINTS=true` e allowlist explícita. |
| Host e porta SMTP configurados | Recuperação de senha ou notificações | `use_tls=true` usa STARTTLS; `use_tls=false` deixa o tráfego sem criptografia. |
| `https://huggingface.co/`, `https://*.hf.co/` e `https://raw.githubusercontent.com/` | Download/atualização de pesos WebLLM no navegador | O modelo e o prompt local permanecem no cache/origem do navegador. |

Para desligar somente a checagem automática de versão, defina
`SISTEMA_FINANCEIRO_DISABLE_UPDATE_CHECK=1` antes de iniciar o app. A opção não
desliga cotações, calendário, IA, SMTP ou outras integrações. O botão manual na
tela Sobre sempre permite uma consulta sob demanda.

O app não envia automaticamente o banco SQLite completo, lançamentos completos,
senhas, chave mestra ou histórico integral para um provedor de cotações ou IA.
Ainda assim, o contexto minimizado enviado à IA remota pode conter agregados
financeiros suficientes para uma análise; o usuário deve avaliar a política do
provedor antes de habilitar essa opção.

## IA local, IA remota e Consultor

- A política padrão prioriza a IA local quando o navegador suporta WebGPU e o
  modelo está disponível no cache.
- Na IA local, o servidor prepara um contexto mínimo e o navegador executa a
  inferência; o prompt e a resposta não precisam sair para um provedor remoto.
- O fallback remoto só deve ocorrer quando estiver incluído na ordem de
  execução e a integração estiver configurada pelo usuário.
- O Consultor não cria lançamentos, não movimenta contas, não envia ordens e
  não altera o portfólio. A resposta é informativa e deve ser revisada.
- A URL customizada de IA é submetida a validação de origem, esquema, IP,
  porta, redirecionamento e allowlist. Endpoints locais exigem opt-in explícito
  do operador.
- Para provedores públicos, IA remota exige HTTPS. O uso de HTTP fica restrito
  a endpoints privados explicitamente permitidos e não deve ser apresentado
  como transporte seguro.

## Backup e restauração

1. O aplicativo faz uma cópia online consistente do SQLite em área temporária.
2. O pacote interno inclui o banco, configurações criptografadas necessárias,
   a chave mestra local e um manifesto com versão, schema, tamanhos, hashes e
   resultado do `integrity_check`.
3. Esse conteúdo é cifrado em um payload com AES-256-GCM; a chave é derivada da
   senha informada pelo usuário com scrypt.
4. O arquivo externo `.sfbackup` contém apenas envelope, payload criptografado
   e instruções mínimas de restauração.
5. Na restauração, o pacote e a senha são validados em área temporária. A
   substituição do ambiente ativo só ocorre após confirmação e uma cópia de
   segurança do estado atual.

O backup automático é opcional. Se a senha for lembrada para permitir a
execução automática, ela permanece armazenada de forma criptografada no
`secure_configs`. Backups devem ficar em diretório com acesso restrito e ser
testados periodicamente por uma restauração validada.

## Boas práticas

- mantenha o sistema operacional, o navegador e o aplicativo atualizados;
- use criptografia de disco e uma conta do sistema operacional protegida;
- não exponha o modo LAN diretamente à internet; use reverse proxy com HTTPS
  para acesso remoto;
- proteja `data/`, `secure/`, a chave mestra e os diretórios de backup;
- habilite IA remota e Mais Retorno somente após revisar o provedor e sua
  política de retenção de dados;
- mantenha `use_tls=true` no SMTP, exceto quando houver uma razão operacional
  conhecida e uma rede confiável; não use SMTP sem STARTTLS na Internet;
- trate IA privada em HTTP como tráfego observável na rede e prefira HTTPS
  mesmo dentro da rede local quando o endpoint oferecer suporte;
- verifique os arquivos `.sha256` e os bundles Sigstore publicados nas Releases;
- não compartilhe bancos, backups, tokens, chaves ou dados financeiros reais em
  Issues, Discussions, e-mail ou pedidos de suporte.

## Critérios de aceite

- Dado um usuário que leia este documento, quando consultar a seção de dados,
  então identifica o caminho do SQLite e a ausência de criptografia em repouso
  do banco principal.
- Dado um usuário que configure uma integração, quando consultar a tabela de
  rede, então distingue os provedores, os dados enviados e o caráter opcional.
- Dado um usuário que use IA local, quando consultar a seção de IA, então sabe
  que o contexto é processado no navegador e que os pesos podem ser baixados.
- Dado um usuário que use IA remota, quando consultar a seção de IA, então sabe
  que o contexto minimizado da análise pode ser enviado ao provedor configurado.
- Dado um usuário que crie um backup, quando consultar o fluxo, então conhece
  a criptografia, a senha, o manifesto e a validação em duas fases.
- Dado um operador que exponha o app na LAN, quando consultar as fronteiras,
  então encontra a exigência de rede confiável e HTTPS para acesso remoto.
- Dado um usuário que configure SMTP manual com `use_tls=false`, quando leia a
  seção de transporte, então entende que as credenciais e mensagens podem
  trafegar sem criptografia.
- Dado um operador que habilite endpoint privado de IA por HTTP, quando leia a
  seção de transporte, então entende que o modo exige allowlist explícita e não
  oferece confidencialidade de trânsito.
- Dado um usuário que consulte o aviso legal, quando avaliar o projeto, então
  encontra explicitamente a ausência de garantia e de auditoria independente.
- Dado um operador que desabilite a checagem automática, quando o app iniciar,
  então não há requisição ao endpoint de versão e a tela Sobre informa como
  consultar manualmente.
- Dado um usuário que acione **Verificar atualizações**, quando a consulta for
  executada, então o app ignora o cache e exibe o resultado sem enviar dados
  financeiros.
- Dado um usuário que leia a tabela de endpoints, quando avaliar o tráfego,
  então encontra os destinos públicos, os destinos configuráveis e as
  condições de uso de cada integração.

## Fora de escopo

- Criptografia de disco ou banco SQLite transparente por padrão.
- Sincronização em nuvem, cofre de segredos gerenciado pelo projeto ou backup
  automático para terceiros.
- Auditoria independente, certificação de segurança ou garantia de ausência de
  vulnerabilidades.
- Controle sobre a política de retenção, segurança ou disponibilidade dos
  provedores externos escolhidos pelo usuário.

## Plano de implementação

- [x] Passo 1 — Mapear armazenamento local, segredos, backups e cache local de
  IA a partir da arquitetura e dos módulos de segurança. Fecha: critérios 1,
  3 e 5.
- [x] Passo 2 — Documentar provedores externos, payloads minimizados e opções
  local/remota do Consultor. Fecha: critérios 2, 3 e 4.
- [x] Passo 3 — Documentar fronteiras, limitações, boas práticas e o aviso de
  ausência de garantia/auditoria. Fecha: critérios 6 e 7.
- [x] Passo 4 — Enumerar endpoints externos, documentar o opt-out da checagem de
  versão e registrar a consulta manual na tela Sobre. Fecha: critérios 8, 9 e 10.

## Changelog

- `1.3` — 2026-12-11 — Corrigidos os wikilinks relativos do documento e incluído o endpoint técnico `fc.yahoo.com` no inventário de rede.
- `1.2` — 2026-12-11 — Endereços externos foram enumerados; a checagem automática de versão ganhou opt-out por `SISTEMA_FINANCEIRO_DISABLE_UPDATE_CHECK` e consulta manual na tela Sobre.
- `1.1` — 2026-12-11 — Qualificadas as garantias de transporte: SMTP sem STARTTLS e IA privada por HTTP são exceções explícitas, restritas e não consideradas tráfego protegido.
- `1.0` — 2026-12-11 — Criado o guia público de segurança e transparência de dados, com modelo de ameaças, fronteiras locais/remotas, cotações, IA, backups e aviso de ausência de garantia e auditoria independente.

## Relacionados

- [[../SECURITY|Política de segurança]]
- [[requisitos|Requisitos]]
- [[arquitetura|Arquitetura]]
- [[specs/backup-restauracao]]
- [[specs/seguranca-transporte-externo]]
- [[specs/seguranca-ai-ssrf]]
- [[adr/0010-segredos-criptografados-sqlite]]
- [[adr/0018-backup-completo-criptografado]]
