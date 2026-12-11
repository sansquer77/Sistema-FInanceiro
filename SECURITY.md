---
tipo: produto
area: seguranca
status: implementado
versao: 1.2
atualizado: 2026-12-11
relacionados:
  - "[[docs/seguranca|Segurança e transparência de dados]]"
  - "[[docs/README|Documentação do projeto]]"
  - "[[docs/requisitos|Requisitos]]"
tags: [produto, "area/seguranca", "status/implementado"]
aliases: ["Política de Segurança", "Security Policy"]
---

# Política de Segurança

> [!info] Status
> **implementado** · versão: `1.2` · área: `seguranca` · atualizado em 2026-12-11 · relacionados: [[docs/seguranca|Segurança e transparência de dados]], [[docs/README|Documentação do projeto]], [[docs/requisitos|Requisitos]]

## Sistema e limites da política

O Sistema Financeiro é um aplicativo open source de finanças pessoais, local-first, com backend Python, frontend web nativo e banco SQLite. Ele pode ser executado localmente no computador do usuário ou, quando configurado explicitamente, em uma rede local confiável ou em um servidor protegido por proxy reverso e HTTPS.

Esta política cobre o código e os artefatos deste repositório, especialmente:

- `app.py`, `financeiro/` e `web/`;
- autenticação, sessões, recuperação de senha e autorização por usuário/instalação;
- banco SQLite, migrações, importação de arquivos e operações financeiras;
- backups, restauração, configurações e segredos criptografados;
- endpoints configuráveis de IA e integrações que possam receber dados do usuário;
- workflows, scripts de distribuição, pacotes e processos de deploy mantidos neste repositório.

Para uma explicação orientada a usuários sobre localização dos dados,
criptografia, tráfego externo, IA e backups, consulte o
[guia de segurança e transparência de dados](docs/seguranca.md).

A landing page institucional vive em um repositório separado. Problemas exclusivos do site, sem impacto no aplicativo, nos downloads ou na integridade dos pacotes deste repositório, devem ser reportados aos responsáveis por aquele projeto.

## Versões suportadas

Correções de segurança são priorizadas para a versão mais recente publicada. No momento, a versão corrigida do aplicativo é `2.2.2`.

| Versão | Suporte de segurança |
|---|---|
| `2.2.x` | Sim, com prioridade para o último patch publicado |
| `main` | Código em desenvolvimento; correções podem chegar primeiro aqui, sem garantia de estabilidade de release |
| `< 2.2` | Não há suporte de segurança garantido |

Uma vulnerabilidade ainda pode ser reportada quando afeta uma versão antiga. A ausência de suporte para a versão antiga significa que a correção poderá ser feita somente na linha atual.

## Como reportar uma vulnerabilidade

Não abra uma Issue ou Discussion pública para uma vulnerabilidade não corrigida.

Prefira o recurso privado **Report a vulnerability** na aba Security do repositório:

[Abrir um GitHub Security Advisory privado](https://github.com/sansquer77/Sistema-Financeiro/security/advisories/new)

Se o recurso não estiver disponível para a sua conta ou falhar, envie o relatório para [darksansquer@gmail.com](mailto:darksansquer@gmail.com), preferencialmente com o assunto `Vulnerabilidade de segurança — Sistema Financeiro`.

Inclua, se possível:

- descrição do problema, impacto e condições necessárias;
- passos mínimos para reproduzir;
- versão afetada, sistema operacional e modo de execução (local, LAN ou servidor);
- endpoint, arquivo ou módulo afetado;
- prova de conceito mínima, sem dados financeiros reais ou dados de terceiros;
- indicação sobre se o problema exige autenticação, acesso à rede local ou acesso prévio ao computador.

Não envie senhas, tokens, chaves, bancos SQLite, backups, configurações criptografadas ou informações financeiras reais. Se for necessário compartilhar um artefato para reproduzir o problema, solicite primeiro um canal apropriado.

## Prazos de resposta

O projeto é mantido como software gratuito e open source, sem suporte comercial ou SLA. Os prazos abaixo são objetivos de triagem, não garantias contratuais:

- confirmação de recebimento: objetivo de até 3 dias úteis;
- avaliação inicial e classificação de severidade: objetivo de até 10 dias úteis;
- correção ou plano de mitigação: objetivo de até 90 dias, conforme gravidade, complexidade e disponibilidade de manutenção;
- divulgação coordenada: após a correção ou mitigação, em data combinada quando possível, com crédito ao relator se ele desejar.

Se o relatório não puder ser confirmado, a resposta poderá solicitar mais informações ou explicar a decisão de não tratar o caso como vulnerabilidade.

## Modelo de ameaça e fronteiras de confiança

Os ativos mais sensíveis são os dados financeiros, credenciais e tokens de sessão, chaves de configuração, backups, arquivos importados e artefatos de distribuição.

São considerados entradas potencialmente não confiáveis:

- requisições HTTP e cabeçalhos `Host`/`Origin`;
- formulários, parâmetros de API e arquivos de importação;
- pacotes de backup e arquivos restaurados;
- endpoints de IA configurados pelo operador;
- clientes conectados pela rede local;
- conteúdo e dependências usados pelos workflows de build e distribuição.

As principais fronteiras são o navegador contra o servidor Python, o usuário autenticado contra os dados de outros usuários, o processo contra o sistema de arquivos, a instalação contra clientes da LAN, e o aplicativo contra serviços externos configuráveis.

## Propriedades de segurança esperadas

Uma falha é especialmente relevante quando viola uma destas propriedades:

- rotas privadas e mutações exigem autenticação e autorização adequadas;
- dados de um usuário ou instalação não podem ser acessados ou alterados por outro usuário sem permissão;
- tokens de sessão não são armazenados em claro, cookies usam `HttpOnly` e `SameSite=Lax`, e troca ou recuperação de senha revoga sessões existentes;
- requisições mutáveis validam `Host` e `Origin` contra a configuração permitida;
- senhas, tokens, chaves, payloads de e-mail e configurações de IA não aparecem em logs, pacotes ou persistência em texto puro;
- endpoints configuráveis de IA não permitem SSRF, redirecionamentos inseguros, DNS rebinding ou acesso privado sem opt-in e allowlist explícita;
- importações e restaurações não permitem leitura/escrita arbitrária, execução de código ou substituição insegura do ambiente ativo;
- backups preservam confidencialidade, integridade e consistência do SQLite;
- pacotes distribuídos não incluem dados locais, chaves ou credenciais e os workflows não devem permitir adulteração silenciosa dos artefatos;
- cabeçalhos de segurança e políticas de navegador não são enfraquecidos de modo a permitir execução ou carregamento arbitrário;
- o tratamento de valores monetários preserva integridade financeira e não usa arredondamentos ou tipos inadequados que permitam alteração silenciosa de saldos.

## Vulnerabilidades reportáveis

São reportáveis, desde que demonstráveis e realisticamente alcançáveis no escopo suportado:

- bypass de autenticação, autorização ou isolamento entre usuários;
- roubo, fixação, reutilização indevida ou vazamento de sessão;
- acesso ou alteração não autorizada de dados financeiros, configurações, backups ou chaves;
- execução remota ou local de código a partir de requisições, arquivos importados, backups, configurações ou artefatos;
- leitura ou escrita arbitrária no sistema de arquivos, traversal ou sobrescrita insegura;
- SSRF contra serviços internos, metadados, loopback ou redes privadas;
- CSRF ou falhas de validação de origem que permitam mutações financeiras;
- XSS com impacto real sobre sessão, dados financeiros ou ações do usuário;
- exposição de segredos em logs, respostas, pacotes, workflows ou arquivos versionados;
- adulteração da cadeia de build, release ou distribuição que permita entregar um pacote diferente do esperado;
- negação de serviço com impacto plausível em uma instalação exposta em LAN/servidor, especialmente quando contorna limites de tamanho, tempo ou concorrência.

A severidade considera principalmente autenticação necessária, alcance da exposição, confidencialidade e integridade dos dados, possibilidade de persistência e facilidade de exploração. Execução de código, comprometimento de pacotes, bypass de autenticação e acesso não autorizado a dados financeiros tendem a ser críticos ou altos; vazamentos limitados, XSS condicionado e negação de serviço tendem a ser médios, dependendo do cenário.

## Fora do escopo e exclusões

Não são, por si só, vulnerabilidades reportáveis:

- ataques que exigem acesso físico já privilegiado ou controle administrativo do sistema operacional;
- engenharia social, phishing, roubo de credenciais fora do aplicativo ou abuso de serviços de terceiros;
- problemas exclusivos da landing page institucional separada;
- falhas em versões antigas sem suporte quando não reproduzidas na linha atual, embora elas possam ser usadas como evidência para corrigir a versão suportada;
- ausência de uma defesa que não seja alcançável no modo de exposição documentado e não produza impacto de segurança demonstrável;
- alertas genéricos de dependência sem caminho de execução ou impacto demonstrável;
- self-XSS, mensagens de erro sem exposição sensível e problemas puramente cosméticos;
- disponibilidade de dados ou arquivos que o próprio usuário escolheu expor conscientemente.

O fato de uma instalação local ou LAN exigir proteção do sistema operacional e da rede não autoriza ignorar uma falha que atravesse as fronteiras de autenticação, autorização ou integridade descritas acima.

## Limitações conhecidas e controles compensatórios

- O modo local pressupõe que o computador e o perfil do usuário estejam protegidos pelo sistema operacional.
- O modo LAN é destinado a redes confiáveis. A exposição pública ou remota deve usar proxy reverso, HTTPS e configuração explícita de hosts e origens permitidos.
- O aplicativo não oferece sincronização em nuvem nem backup automático para terceiros; o usuário deve proteger diretórios, chaves e pacotes de backup.
- O uso de provedores externos de IA ou outras integrações é opcional e depende da configuração do operador. O operador deve revisar o provedor, a política de dados e a rede antes de ativá-lo.
- HTTPS/TLS é o padrão para provedores públicos. SMTP manual pode ser configurado com `use_tls=false`, e endpoints privados de IA podem aceitar HTTP somente com `AI_ALLOW_PRIVATE_ENDPOINTS=true` e allowlist explícita; esses modos não oferecem confidencialidade de transporte.
- O projeto não passou por auditoria de segurança independente. A política descreve propriedades esperadas, mas não constitui garantia de ausência de vulnerabilidades.

## Boas práticas para usuários e operadores

- mantenha o aplicativo na versão mais recente e baixe pacotes somente da [página oficial de downloads](https://sistemafinanceiro.app.br/download) ou das Releases do repositório;
- verifique hashes ou checksums quando forem publicados junto dos artefatos;
- não exponha o modo LAN diretamente à internet;
- use HTTPS em instalações acessíveis por rede não local;
- faça backups regulares, proteja a senha do pacote e armazene os backups com acesso restrito;
- mantenha a chave mestra e os diretórios `data/` e `secure/` fora de repositórios, uploads e pacotes públicos;
- nunca compartilhe em Issues ou Discussions senhas, tokens, chaves, bancos, backups ou dados financeiros reais.

## Changelog

- `1.2` — 2026-12-11 — Registrada a versão corrigida `2.2.2`, que inclui a correção do GHSA-qpv9-v244-pjr7 no instalador macOS.
- `1.1` — 2026-12-11 — Adicionados frontmatter, status, versionamento, Changelog e Relacionados conforme o template documental do repositório.
- `1.0` — 2026-12-11 — Política inicial com escopo, modelo de ameaça, propriedades de segurança, canal privado de reporte, exclusões e limitações conhecidas.

## Relacionados

- [[docs/seguranca|Segurança e transparência de dados]]
- [[docs/README|Documentação do projeto]]
- [[docs/requisitos|Requisitos]]

