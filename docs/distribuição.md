---
tipo: spec
area: distribuicao
status: implementado
versao: 2.21
atualizado: 2026-12-11
relacionados:
  - "[[sdd]]"
  - "[[templates/spec-template|Template de spec]]"
  - "[[arquitetura]]"
  - "[[requisitos]]"
tags: [spec, "area/distribuicao"]
aliases: ["Distribuicao", "Pacotes de Distribuicao", "Instalador macOS", "Instalador Windows"]
---

# Distribuicao

> [!info] Status
> **implementado** · versão: `2.21` · área: `distribuicao` · atualizado em 2026-12-11 · relacionados: [[sdd]], [[arquitetura]], [[requisitos]], [[specs/backup-restauracao]], [[specs/instrucoes-app]], [[specs/seguranca-autenticacao]]

## Problema

O Sistema Financeiro precisa ser entregue a novos usuarios de macOS e Windows como pacotes limpos, instalaveis e sem dados pessoais ou arquivos de desenvolvimento da maquina original.

## Usuario

Usuario final que vai instalar o Sistema Financeiro em outro computador e mantenedor responsavel por gerar novas versoes dos pacotes de distribuicao por plataforma.

## Jornada

1. O mantenedor mantém em `Sistema Financeiro - Distribuicao/` apenas templates, launchers, instaladores, ícones e instruções necessários para montar os pacotes.
2. O workflow do GitHub Actions da plataforma gera o runtime PyInstaller no sistema operacional alvo e monta o pacote em staging limpo.
3. O pacote exclui dados locais, testes, documentacao tecnica, caches, zips antigos, runtimes antigos e metadados desnecessarios.
4. O workflow gera o zip final a partir da subpasta da plataforma, nomeado com o sistema operacional e a versão corrente do app.
5. Os workflows oficiais publicam cada zip como artifact do GitHub Actions e como asset de GitHub Release para consumo pela Landing Page.
6. Antes da publicação, o workflow gera um checksum SHA-256, assina o zip com Cosign/Sigstore, gera um SBOM SPDX e registra um atestado de proveniência no GitHub.
7. A GitHub Release publica o zip e seus arquivos laterais `.sha256`, `.sigstore.json` e `.spdx.json`; a proveniência fica verificável na aba Actions/Attestations.
8. No macOS, o novo usuario descompacta o zip, executa `Instalar Sistema Financeiro.command` e abre `Sistema Financeiro` pela pasta Aplicativos em modo local.
9. No macOS, quando quiser acesso pela LAN, o usuario executa `~/Documents/Sistema Financeiro/Abrir Sistema Financeiro na Rede.command`.
10. No Windows, o novo usuario descompacta o zip, executa `Instalar Sistema Financeiro.bat` e abre o app pelo atalho `Sistema Financeiro` em modo local.
11. No Windows, quando quiser acesso pela LAN, o usuario abre o atalho `Sistema Financeiro Rede`.
12. No primeiro uso, o app cria um banco SQLite vazio na pasta local de dados definida pelo instalador da plataforma.

## Dados

| Artefato | Tipo | Regra |
|---|---|---|
| `Sistema Financeiro - Distribuicao/` | diretorio | Raiz versionada dos templates de distribuição por plataforma. Nao deve guardar runtimes PyInstaller, zips finais ou dados locais. |
| `Sistema Financeiro - Distribuicao/MacOS/` | diretorio | Template do pacote macOS. Deve conter somente instalador, README, script de hosts, launcher de rede e bundle `.app` portatil. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/` | diretorio | Template macOS versionado; o workflow adiciona aqui o runtime `SistemaFinanceiro/` durante a geração do pacote. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/Sistema Financeiro.app` | bundle macOS | Template do app instalado em `/Applications`. Deve usar launcher portatil para `~/Documents/Sistema Financeiro`. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/Sistema Financeiro.app/Contents/Info.plist` | metadado-fonte versionado | Identifica o executável `launcher` e o tipo do bundle `APPL`; deve permanecer no template mesmo quando os binários do bundle forem gerados no CI. |
| `requirements.txt` | dependencias runtime | Versoes fixadas para executar o código-fonte, incluindo `certifi` e `cryptography`. |
| `requirements-build.txt` | dependencias de CI | Conjunto fixado usado para gerar os runtimes PyInstaller nas três plataformas. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/SistemaFinanceiro/` | diretorio gerado | Saida one-folder do PyInstaller para macOS. Deve existir no zip final, mas nao deve ser versionada no repositório. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/Abrir Sistema Financeiro na Rede.command` | script executavel | Launcher macOS para expor o app na rede local com `APP_HOST=0.0.0.0`. |
| `Sistema Financeiro - Distribuicao/MacOS/Instalar Sistema Financeiro.command` | script executavel | Copia os arquivos para `~/Documents/Sistema Financeiro` e instala o `.app` em `/Applications`. |
| `Sistema Financeiro - Distribuicao/MacOS/README-INSTALACAO.md` | documento | Instrui instalacao, primeiro uso, dados nao incluidos, URL local e atualizacao no macOS. |
| `Sistema Financeiro - Distribuicao/MacOS/configurar_mac.sh` | script | Configura `/etc/hosts` em clientes macOS/Linux para acessar `DOMINIO_DO_SERVIDOR`. |
| `Sistema Financeiro - Distribuicao/MacOS/MacOS - X.Y.Z.zip` | arquivo zip | Zip final do macOS, gerado a partir de `Sistema Financeiro - Distribuicao/MacOS/`, onde `X.Y.Z` vem de `financeiro/app_metadata.py`. |
| `Sistema Financeiro - Distribuicao/Windows/` | diretorio | Template do pacote Windows. Deve conter somente instalador, README, script de hosts, launchers e ícone usado pelo build. |
| `Sistema Financeiro - Distribuicao/Windows/Aplicativo/` | diretorio | Template Windows versionado com launchers e assets mínimos; o workflow adiciona aqui o runtime `SistemaFinanceiro/` em staging limpo. |
| `Sistema Financeiro - Distribuicao/Windows/Aplicativo/Abrir Sistema Financeiro.bat` | script | Launcher Windows local. |
| `Sistema Financeiro - Distribuicao/Windows/Aplicativo/Abrir Sistema Financeiro na Rede.bat` | script | Launcher Windows para expor o app na rede local via `EXPOSE_LAN=1`. |
| `Sistema Financeiro - Distribuicao/Windows/Instalar Sistema Financeiro.bat` | script | Instalador Windows. |
| `Sistema Financeiro - Distribuicao/Windows/README-INSTALACAO-WINDOWS.md` | documento | Instrui instalacao, primeiro uso, dados nao incluidos, URL local e atualizacao no Windows. |
| `Sistema Financeiro - Distribuicao/Windows/configurar_windows.ps1` | script | Configura o arquivo `hosts` em clientes Windows para acessar `DOMINIO_DO_SERVIDOR`. |
| `Sistema Financeiro - Distribuicao/Windows/Aplicativo/web/assets/app-icon.ico` | icone | Ícone mínimo usado pelo workflow Windows no PyInstaller. Não representa uma árvore `web/` distribuível versionada. |
| `Sistema Financeiro - Distribuicao/Windows/Windows - X.Y.Z.zip` | arquivo zip | Zip final do Windows, gerado a partir de `Sistema Financeiro - Distribuicao/Windows/`, onde `X.Y.Z` vem de `financeiro/app_metadata.py`. |
| `Sistema Financeiro - Distribuicao/Linux/` | diretorio gerado | Staging Linux criado pelo workflow. Não precisa ser versionado porque README e launchers Linux são gerados no próprio workflow. |
| `Sistema Financeiro - Distribuicao/Linux/Linux Ubuntu - X.Y.Z.zip` | arquivo zip gerado | Zip final do Linux Ubuntu, gerado pelo workflow, onde `X.Y.Z` vem de `financeiro/app_metadata.py`. |
| `SO - X.Y.Z.zip.sha256` | checksum | SHA-256 do zip correspondente, publicado como asset da GitHub Release. |
| `SO - X.Y.Z.zip.sigstore.json` | bundle Sigstore | Assinatura keyless do zip, emitida pelo Cosign com identidade OIDC do workflow. |
| `SO - X.Y.Z.zip.spdx.json` | SBOM SPDX | Inventário de componentes identificado no zip final, publicado como asset da GitHub Release. |
| Atestado de proveniência | attestation GitHub | Registro assinado pelo GitHub/Sigstore que vincula o zip ao workflow, commit e evento que o geraram. |
| `Sistema Financeiro - Distribuicao/INSTRUCOES-SERVIDOR.md` | arquivo | Fonte canônica do guia genérico de servidor Linux copiado para a raiz dos três pacotes. |

## Regras

- O pacote nao deve conter nenhum arquivo ou subdiretorio de `data/`.
- O pacote nao deve conter nenhum arquivo ou subdiretorio de `secure/`.
- O pacote nao deve conter nenhum arquivo ou subdiretorio de `tests/`.
- Dependências browser aprovadas da v2 devem ser incluídas como assets vendorizados locais, nunca buscadas por CDN durante a execução.
- Cada asset de terceiro incluído deve ter versão exata, origem, hash SHA-256 e licença registrados em inventário distribuível; o texto de licença exigido acompanha o pacote.
- `web/vendor/SHA256SUMS` deve registrar o SHA-256 dos bytes efetivamente versionados; `web/vendor/THIRD_PARTY.md` deve registrar separadamente o artefato upstream e qualquer transformação aplicada.
- `scripts/verify-vendor.sh` deve ser executado nos workflows Linux, macOS e Windows antes do empacotamento; qualquer divergência de hash deve interromper o build.
- Arquivos em `web/vendor/` não devem sofrer normalização automática de fim de linha pelo Git (`web/vendor/** -text` em `.gitattributes`).
- `node_modules`, lockfiles e ferramentas de build não entram no pacote final; somente os artefatos browser aprovados e seus avisos de licença.
- O pacote final nao deve conter a pasta `docs/`; a documentacao tecnica fica apenas no repositorio de desenvolvimento.
- `docs/server.md` é documentação operacional privada e fica fora do repositório público; o `.gitignore` preserva uma cópia local do operador sem incluí-la no checkout publicado.
- O pacote final nao deve conter arquivos, assets, dependencias ou configuracoes da Landing Page institucional; ela vive em um repositório separado e nao faz parte do app instalavel.
- O pacote final nao deve conter zips antigos de distribuicao embutidos dentro da propria pasta da plataforma.
- O pacote nao deve conter `__pycache__/`, `.DS_Store`, `_CodeSignature` ou arquivos AppleDouble `._*`.
- O pacote nao deve conter banco SQLite, logs, configuracoes SMTP/IA/integrações criptografadas, chaves locais, usuarios, contas, cartoes, lancamentos, categorias, tags ou posicoes pessoais.
- A pasta `Sistema Financeiro - Distribuicao/` deve permanecer no repositório apenas como template enxuto de empacotamento, não como armazenamento de pacotes gerados.
- Runtimes PyInstaller (`Aplicativo/SistemaFinanceiro/`), zips finais e staging Linux sao saídas de build e não devem ser versionados.
- A pasta Windows versionada não deve conter árvore fonte antiga (`app.py`, `financeiro/` ou `web/` completo); apenas launchers, instalador, README, script de hosts e o ícone `.ico` usado pelo workflow.
- O pacote macOS deve usar o runtime one-folder gerado por PyInstaller em `MacOS/Aplicativo/SistemaFinanceiro/`, sem expor `app.py`, `financeiro/` ou `web/` como arvore fonte de runtime.
- O pacote Windows gerado por GitHub Actions deve usar runtime PyInstaller em `Windows/Aplicativo/SistemaFinanceiro/`, sem expor `app.py`, `financeiro/` ou `web/` como arvore fonte de runtime.
- Os atalhos Windows devem executar `SistemaFinanceiro/SistemaFinanceiro.exe`, nunca `python app.py`, para evitar uso acidental de arquivos fonte antigos.
- Cada pacote deve conter um unico README de usuario final na raiz da plataforma, com instrucoes separadas em modulos de execucao local e execucao em rede.
- Os pacotes nao devem incluir `Aplicativo/README.md` de desenvolvimento, pois ele menciona `python app.py`, `docs/` e estrutura fonte que nao pertencem ao runtime distribuido.
- Os pacotes das três plataformas devem incluir `INSTRUCOES-SERVIDOR.md` na raiz, sem IP, domínio, volume ou alias pessoal do mantenedor.
- O pacote macOS tambem deve conter `Sistema Financeiro.app` dentro de `MacOS/Aplicativo/`.
- O bundle `Sistema Financeiro.app` dentro da distribuicao macOS deve usar launcher portatil baseado em `$HOME/Documents/Sistema Financeiro`, chamando `SistemaFinanceiro/SistemaFinanceiro` e nao caminhos absolutos da maquina de desenvolvimento.
- A fonte canônica do launcher macOS é `launcher.c`; os binários dentro de `Sistema Financeiro.app/Contents/MacOS/` são gerados no CI e não devem ser versionados.
- O `Contents/Info.plist` é metadado-fonte do template e deve ser versionado; a geração do launcher no CI não pode deixar o bundle sem a identificação de `CFBundleExecutable`.
- O workflow macOS deve compilar o launcher como binário universal `arm64` + `x86_64`, validando as duas arquiteturas com `lipo` antes de compactar o pacote.
- Scripts e documentos operacionais do mantenedor não devem ser distribuídos nem versionados quando contiverem caminhos, IPs, volumes, usuários SSH ou aliases privados.
- O launcher do app e `MacOS/Instalar Sistema Financeiro.command` devem ter permissao de execucao.
- Se o binario do launcher dentro do `.app` for substituido, assinaturas antigas em `Contents/_CodeSignature` devem ser removidas para evitar assinatura inconsistente.
- O instalador macOS deve copiar a aplicacao para `~/Documents/Sistema Financeiro`, excluindo `data/`, `secure/`, `tests/`, `docs/`, `__pycache__/`, `.DS_Store` e `Sistema Financeiro.app/`.
- O instalador macOS deve instalar `Sistema Financeiro.app` em `/Applications` e pedir permissao administrativa via macOS quando necessario.
- O fallback administrativo do instalador macOS deve receber `APP_SOURCE` como argumento separado do AppleScript e montar o comando com `quoted form of`; nenhum caminho deve ser interpolado na string de shell privilegiada.
- O instalador Windows deve manter os dados locais fora do pacote e nao deve copiar dados de desenvolvimento.
- Builds PyInstaller devem ser gerados no sistema operacional alvo; o build Windows deve ser feito em Windows, nao em macOS.
- A URL padrao do app distribuido deve ser `http://sistema-financeiro.localhost:8010` quando suportada pela plataforma.
- O backend deve aceitar o modo local por padrao e hosts/origens nao locais somente quando definidos explicitamente em `APP_URL`, `APP_ALLOWED_HOSTS` e `APP_ALLOWED_ORIGINS`.
- A configuracao do servidor Linux deve definir uma `APP_URL` publica do operador, backend interno em `127.0.0.1:8010` e nginx com HTTPS.
- Nenhum IP, dominio, volume, usuario SSH ou alias da instalacao do mantenedor pode ficar em defaults do backend, launchers ou scripts de cliente distribuiveis.
- A porta padrao deve ser `8010`; conflito de porta deve ser tratado como orientacao operacional no README de instalacao de cada plataforma.
- O modo local deve manter `APP_HOST=127.0.0.1`.
- O modo rede deve usar `APP_HOST=0.0.0.0`, detectar o IP local da maquina e preencher `APP_URL`, `APP_ALLOWED_HOSTS` e `APP_ALLOWED_ORIGINS`.
- O launcher Windows deve usar a variavel detectada depois da execucao do comando de descoberta (sem expansao antecipada do `cmd.exe`), preferir uma interface IPv4 ativa com gateway padrao e falhar com mensagem clara quando nao houver IP elegivel.
- Os scripts `configurar_windows.ps1` e `configurar_mac.sh` devem receber ou solicitar IP, dominio e porta do servidor do operador; nao podem conter valores de uma instalacao especifica.
- `APP_ALLOWED_HOSTS` aceita lista CSV; entradas sem porta tambem aceitam a porta configurada em `APP_PORT`.
- `APP_ALLOWED_ORIGINS` aceita lista CSV; entradas sem esquema assumem `http://` e entradas sem porta assumem `APP_PORT`.
- O modo rede deve ser documentado como apropriado apenas para redes confiaveis; acesso remoto deve usar reverse-proxy com HTTPS.
- A geracao do zip macOS deve ser feita a partir da pasta `Sistema Financeiro - Distribuicao/MacOS`, mantendo `MacOS/` como raiz do arquivo compactado.
- A geracao do zip Windows deve ser feita a partir da pasta `Sistema Financeiro - Distribuicao/Windows`, mantendo `Windows/` como raiz do arquivo compactado.
- Os workflows oficiais devem extrair a versão do app de `financeiro/app_metadata.py` e nomear os zips como `MacOS - X.Y.Z.zip`, `Windows - X.Y.Z.zip` e `Linux Ubuntu - X.Y.Z.zip`.
- Os artifacts do GitHub Actions devem usar o mesmo nome do zip final para facilitar rastreabilidade.
- Antes de publicar uma release, os workflows devem extrair e validar a seção correspondente do CHANGELOG.md; cada versão precisa conter as seções Segurança e Migração de dados.
- A geração manual de notas pelo GitHub pode usar .github/release.yml, mas a publicação oficial usa o trecho validado do CHANGELOG.md como fonte autoritativa para manter contexto de migração e segurança.
- Os workflows oficiais devem publicar os zips como assets em GitHub Releases, usando a tag do push quando o evento for tag ou `vX.Y.Z` quando executados manualmente.
- A publicação em GitHub Releases deve permitir sobrescrever o asset da mesma plataforma e versão para corrigir uma geração defeituosa sem alterar a URL final de consumo.
- Cada workflow oficial deve publicar, junto do zip, um arquivo `.sha256` com o hash do próprio zip, um bundle `.sigstore.json` criado por assinatura keyless do Cosign e um SBOM `.spdx.json` gerado a partir do zip final.
- Cada workflow oficial deve gerar um atestado de proveniência com `actions/attest@v4`, usando o zip como subject e as permissões OIDC, `attestations` e `artifact-metadata` somente no job de build.
- A verificação local do checksum deve usar `sha256sum -c` no Linux ou `shasum -a 256 -c` no macOS; a assinatura deve ser verificada com `cosign verify-blob --bundle` e a proveniência com `gh attestation verify` no repositório oficial.
- O workflow Windows deve forçar `PYTHONIOENCODING=utf-8` ao extrair as notas, antes de o texto passar pelo PowerShell, para preservar acentos e caracteres não ASCII.
- Depois de garantir que a tag possui uma Release, cada workflow deve aplicar novamente o arquivo de notas validado com `gh release edit --notes-file`, inclusive quando a Release já existir e apenas os assets forem reconstruídos.
- Cada workflow deve validar que o runtime PyInstaller inclui as dependências browser vendorizadas (`web/vendor/imask/`, `web/vendor/apexcharts/`) antes de publicar o pacote; a ausência de qualquer dependência aprovada falha o build.
- Os workflows macOS, Windows e Linux devem instalar a versão fixada de `cryptography` antes do PyInstaller para incluir AES-256-GCM/scrypt usados pelos pacotes `.sfbackup`; o smoke test da release deve criar, validar e restaurar um pacote no sistema alvo.
- Os workflows macOS, Windows e Linux devem instalar exclusivamente `requirements-build.txt`, com versões fixadas de pip, PyInstaller, certifi, cryptography e dependências de empacotamento.
- As dependências transitivas específicas de uma plataforma, como `pefile` exigida pelo PyInstaller no Windows, também devem ser declaradas com versão exata e hashes SHA-256 no arquivo de build.
- Os workflows de auditoria e de empacotamento devem executar `pypa/gh-action-pip-audit` com a referência imutável do commit, auditando `requirements.txt` e `requirements-build.txt` com `require-hashes: true`; uma vulnerabilidade encontrada interrompe o job.
- O código-fonte deve declarar suas dependências runtime em `requirements.txt`; os pacotes prontos não devem exigir uma instalação separada dessas bibliotecas.

## API e dados

Nao ha rotas de API nem tabelas novas para distribuicao.

## Plano de implementação

- [x] Remover defaults de hosts/origens específicos da instalação e manter somente o modo local no backend.
- [x] Corrigir o launcher Windows para detectar e propagar o IP local sem expansão antecipada, incluindo erro explícito sem interface elegível.
- [x] Parametrizar os scripts de configuração de `hosts` para Windows e macOS/Linux.
- [x] Atualizar a documentação de distribuição, servidor e ajuda interna para separar LAN local de servidor central.
- [x] Adicionar testes estáticos e de configuração para impedir regressões de IP fixo e URL LAN inválida.
- [x] Tornar `launcher.c` portátil e compilá-lo como binário universal no workflow macOS.
- [x] Remover do repositório o binário pré-compilado, scripts administrativos privados e documentação operacional local; manter somente o guia público genérico.
- [x] Adicionar gate CI para impedir caminhos, IPs e volumes da instalação privada em arquivos públicos de distribuição.
- [x] Corrigir a passagem do caminho do bundle no fallback administrativo do instalador macOS e adicionar teste estático contra interpolação de shell privilegiada.

Arquivos e diretorios afetados:

| Caminho | Papel |
|---|---|
| `Sistema Financeiro - Distribuicao/` | Raiz versionada dos templates de empacotamento por plataforma. |
| `Sistema Financeiro - Distribuicao/MacOS/` | Template do pacote instalavel macOS. |
| `Sistema Financeiro - Distribuicao/MacOS/MacOS - X.Y.Z.zip` | Zip final macOS para artifact e GitHub Release. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/SistemaFinanceiro/SistemaFinanceiro` | Executavel macOS gerado por PyInstaller durante o workflow; não versionado. |
| `Sistema Financeiro - Distribuicao/Windows/` | Template do pacote instalavel Windows. |
| `Sistema Financeiro - Distribuicao/Windows/Windows - X.Y.Z.zip` | Zip final Windows para artifact e GitHub Release. |
| `Sistema Financeiro - Distribuicao/Linux/Linux Ubuntu - X.Y.Z.zip` | Zip final Linux Ubuntu para artifact e GitHub Release. |
| `launcher.c` | Fonte canônica do launcher local macOS; não contém caminhos da máquina do mantenedor. |
| `Sistema Financeiro - Distribuicao/MacOS/Aplicativo/Sistema Financeiro.app/Contents/MacOS/launcher` | Binário universal gerado pelo workflow macOS; não versionado. |

## Critérios de aceite

- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existe nenhum caminho contendo `/data/` ou `/tests/`.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao `INSTRUCOES-SERVIDOR.md` existe na raiz da plataforma.
- Dado o guia genérico de servidor, quando seu conteúdo for inspecionado, entao não contém IP, domínio, volume ou alias específicos da instalação pessoal.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existe nenhum caminho contendo `/secure/`.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existe nenhum caminho contendo `/docs/`.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existem arquivos, assets, dependencias ou configuracoes da Landing Page institucional.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existe zip antigo de distribuicao embutido dentro da propria pasta compactada.
- Dado qualquer pacote gerado, quando o zip for inspecionado, entao nao existem `__pycache__`, `.DS_Store`, `_CodeSignature` ou arquivos `._*`.
- Dado o repositório de desenvolvimento, quando a pasta `Sistema Financeiro - Distribuicao/` for inspecionada, entao ela nao contem zips finais, runtimes PyInstaller, staging Linux ou árvore fonte antiga do app.
- Dado o bundle `Sistema Financeiro.app` da distribuicao macOS, quando o binario `launcher` for inspecionado, entao ele referencia `$HOME/Documents/Sistema Financeiro` ou formato equivalente portatil, sem caminho absoluto da maquina do mantenedor.
- Dado o build macOS, quando o launcher gerado for inspecionado com `lipo -info`, entao ele contém as arquiteturas `arm64` e `x86_64`.
- Dado o pacote macOS gerado, quando inspecionado, entao o runtime principal e `Aplicativo/SistemaFinanceiro/SistemaFinanceiro` e nao `Aplicativo/app.py`.
- Dado o pacote Windows gerado por GitHub Actions, quando inspecionado, entao o runtime principal e `Aplicativo/SistemaFinanceiro/SistemaFinanceiro.exe` e nao `Aplicativo/app.py`.
- Dado o launcher Windows local, quando inspecionado, entao ele executa `SistemaFinanceiro.exe` e nao `python app.py`.
- Dado qualquer pacote gerado, quando o usuario abrir o README de instalacao na raiz da plataforma, entao encontra secoes separadas para execucao local e execucao em rede.
- Dado qualquer pacote gerado, quando inspecionado, entao nao existe `Aplicativo/README.md` de desenvolvimento.
- Dado o pacote macOS instalado, quando o usuario executa `Abrir Sistema Financeiro na Rede.command`, entao o app sobe em `0.0.0.0`, mostra uma URL com o IP local detectado e permite acesso de outros dispositivos da mesma rede.
- Dado o template do bundle macOS, quando o workflow compila o launcher, então `Contents/Info.plist` permanece presente e declara `CFBundleExecutable` como `launcher`.
- Dado um caminho de origem do bundle que contenha apóstrofo ou aspas, quando a cópia administrativa do instalador macOS for executada, então o caminho será tratado como um único argumento e nenhum trecho dele será interpretado como comando.
- Dado o pacote Windows instalado, quando o usuario executa o atalho `Sistema Financeiro Rede`, entao o launcher seleciona um IPv4 ativo, propaga a mesma URL para `APP_URL`, `APP_ALLOWED_HOSTS` e `APP_ALLOWED_ORIGINS`, sobe em `0.0.0.0` e permite acesso de outros dispositivos da mesma rede.
- Dado um Windows sem IPv4 elegivel para LAN, quando o usuario executa o atalho `Sistema Financeiro Rede`, entao o launcher informa o problema e nao inicia silenciosamente um servidor local com URL de rede invalida.
- Dado um cliente macOS/Linux, quando `configurar_mac.sh` e executado com IP, dominio e porta fornecidos pelo operador, entao essa combinacao fica presente em `/etc/hosts`.
- Dado um cliente Windows, quando `configurar_windows.ps1` e executado como Administrador com IP, dominio e porta fornecidos pelo operador, entao essa combinacao fica presente no arquivo `hosts` do Windows.
- Dado o backend sem `APP_URL`, `APP_ALLOWED_HOSTS` ou `APP_ALLOWED_ORIGINS`, quando ele inicia, entao somente hosts/origens locais padrao sao aceitos.
- Dado o servidor Linux configurado com `APP_URL`, `APP_ALLOWED_HOSTS` e `APP_ALLOWED_ORIGINS` do operador, quando acessado pela URL publica configurada, entao as validacoes de Host e Origin aceitam a requisicao.
- Dado o zip final de cada plataforma, quando `zip -T` for executado, entao a integridade do arquivo e confirmada.
- Dado um pacote gerado por workflow oficial, quando o artifact e o asset da Release forem publicados, entao ambos usam o nome `SO - X.Y.Z.zip`, com `X.Y.Z` igual a `APP_VERSION`.
- Dado um asset de Release, quando seu arquivo `.sha256` for verificado contra o zip correspondente, entao o digest publicado coincide com o digest calculado localmente.
- Dado um asset de Release, quando seu bundle `.sigstore.json` for verificado com o Cosign e a identidade OIDC do repositório, entao a assinatura e o certificado correspondem ao workflow oficial.
- Dado um zip de Release, quando `gh attestation verify` for executado contra `sansquer77/Sistema-Financeiro`, entao existe um atestado de proveniência para o digest do zip.
- Dado um asset de Release, quando o SBOM `.spdx.json` for lido, entao ele e um documento SPDX valido e descreve o conteúdo do zip final.
- Dado um checkout do repositório, quando `scripts/verify-vendor.sh` for executado, entao os hashes de todos os arquivos browser vendorizados registrados em `web/vendor/SHA256SUMS` coincidem com os bytes locais.
- Dado um workflow de distribuição, quando as dependências forem instaladas, então o comando usa somente as versões declaradas em `requirements-build.txt`.
- Dado um workflow de build de qualquer plataforma, quando a verificação dos vendors falhar, entao o empacotamento não começa nem publica um artefato.
- Dado um rebuild de pacote para uma tag que já possui Release, quando o workflow concluir, entao o corpo da Release corresponde à seção validada do `CHANGELOG.md`.
- Dado um workflow Windows que extraia notas com acentos, quando o arquivo for consumido pelo PowerShell, entao os caracteres UTF-8 permanecem íntegros.
- Dado a Landing Page consumindo os downloads oficiais, quando consulta a GitHub Release da versao atual, entao encontra assets separados para macOS, Windows e Linux Ubuntu.
- Dado o zip final macOS, quando os metadados forem inspecionados, entao `Instalar Sistema Financeiro.command` e `Contents/MacOS/launcher` estao executaveis.
- Dado a pasta `Aplicativo/`, quando os arquivos Python forem compilados com `py_compile`, entao nao ha erro de sintaxe.
- Dado um computador de destino sem dados anteriores, quando o usuario executar o instalador e abrir o app, entao um banco vazio e criado na pasta local de dados da plataforma.
- Dado um computador de destino com banco anterior, quando o usuario reinstalar, entao o instalador atualiza arquivos do app sem copiar dados do pacote para `data/`.
- Dado um computador de destino com segredos já configurados, quando o usuario reinstalar, entao o instalador preserva `data/` e `secure/`; no primeiro uso da nova versão, arquivos `.enc` legados podem ser migrados para `secure_configs` sem recadastro.

## Fora de escopo

- Notarizacao Apple e assinatura Developer ID.
- Empacotamento como `.pkg`, `.dmg` ou instalador MSI/EXE.
- Instalacao de Python ou de dependencias externas.
- Migracao automatica de bancos entre maquinas.
- Inclusao de dados demonstrativos ou dados reais de usuario.
- Inclusao de documentacao tecnica, specs, ADRs ou referencias internas nos pacotes finais.
- Inclusao da Landing Page institucional ou de dependencias Next/React/Tailwind nos pacotes finais.

## Changelog

- `2.21` — 2026-12-11 — Preserva `Contents/Info.plist` como metadado-fonte versionado do bundle macOS; os binários continuam sendo gerados no CI e o ajuste não altera `APP_VERSION`.
- `2.20` — 2026-12-11 — A dependência transitiva `pefile`, usada pelo PyInstaller no Windows, passa a ser explicitamente fixada e hash-pinnada para que o `pip-audit` com `require-hashes` funcione em todos os runners; ajuste exclusivo de empacotamento, sem alteração de `APP_VERSION`.
- `2.19` — 2026-12-11 — O fallback administrativo do instalador macOS deixa de interpolar `APP_SOURCE` no shell privilegiado; o caminho passa como argumento ao AppleScript e é protegido com `quoted form of`, com teste de regressão contra injeção de comando. A correção integra a versão de produto `2.2.2`.
- `2.18` — 2026-12-11 — `cryptography` é atualizado para `51.0.1` com hashes regenerados; a auditoria obrigatória de `requirements.txt` e `requirements-build.txt` passa a rodar em PRs, pushes, agenda semanal e antes dos três builds de release.
- `2.17` — 2026-12-11 — Dependências runtime e de build foram declaradas em arquivos separados com versões fixadas; a documentação de operação passa a apontar para o inventário de endpoints e para a verificação manual de atualização.
- `2.16` — 2026-12-11 — O launcher macOS passa a ser fonte C portátil, compilado como binário universal no CI; o binário pré-compilado e os documentos/scripts operacionais privados deixam de ser publicados, e os exemplos públicos passam a usar placeholders.
- `2.15` — 2026-12-11 — O inventário de vendors passa a separar hashes do arquivo versionado e do upstream, `scripts/verify-vendor.sh` entra nos três workflows, `web/vendor/` deixa de sofrer normalização de texto e bytecode Python rastreado é removido do índice.
- `2.14` — 2026-12-11 — Workflows passam a forçar UTF-8 no Windows e atualizar as notas de Releases existentes antes de substituir assets; a spec de distribuição registra esses gates.
- `2.13` — 2026-12-11 — Releases passam a publicar checksum SHA-256, bundle de assinatura keyless Sigstore, SBOM SPDX e atestado de proveniência GitHub para cada zip de plataforma.
- `2.12` — 2026-12-11 — Release notes passam a ser extraídas e validadas a partir do CHANGELOG.md, exigindo as seções de Segurança e Migração de dados antes da publicação dos assets.
- `2.11` — 2026-12-10 — Remove IP/domínio específicos dos defaults e scripts distribuíveis; corrige o launcher Windows com detecção de IPv4 ativo, propagação das allowlists e erro explícito sem rede; atualiza a documentação e adiciona testes de configuração.
- `2.10` — 2026-11-17 — Templates Windows restaurados no repositório após remoção acidental da pasta versionada; diagnósticos do workflow confirmam staging do runtime já criado pela etapa de empacotamento.
- `2.9` — 2026-11-17 — Templates macOS restaurados no repositório e workflow garante a criação da pasta de staging `MacOS/Aplicativo` antes de copiar o runtime PyInstaller.
- `2.8` — 2026-09-06 — Criado guia genérico de servidor Linux, compartilhado pelos pacotes macOS, Windows e Linux, com instalação e atualização administráveis a partir dos três sistemas sem expor a infraestrutura pessoal.
- `2.7` — 2026-09-05 — Builds das três plataformas passam a incluir `cryptography 50.0.1`; smoke test de backup/restauração autenticados entra no gate operacional da release.
- `2.6` — 2026-09-04 — Revisada a consistência documental após a validação sintática dos workflows das três plataformas; consolidado o histórico duplicado da versão 2.4.
- `2.5` — 2026-09-04 — Workflows GitHub Actions de macOS, Windows e Linux passam a validar a presença das dependências browser vendorizadas (`web/vendor/imask/` e `web/vendor/apexcharts/`) no runtime PyInstaller antes da publicação.
- `2.4` — 2026-08-30 — Pacotes oficiais passam a ser gerados exclusivamente pelos workflows do GitHub Actions; templates locais não armazenam runtimes ou zips finais e os pacotes da v2 exigem dependências browser locais com inventário de versão, origem, SHA-256 e licença. Ver [[adr/0013-dependencias-frontend-v2]].
- `2.3` — 2026-08-09 — Pacotes e instaladores passam a tratar `secure/` como runtime local sensível, fora dos zips, preservado em atualizações junto com `data/`; documentada migração compatível de segredos para `secure_configs`.
- `2.2` — 2026-08-04 — Pasta `Sistema Financeiro - Distribuicao/` passa a ser tratada como template enxuto versionado, removendo runtimes PyInstaller, zips, staging Linux, `.DS_Store` e árvore fonte antiga dos pacotes.
- `2.1` — 2026-08-04 — Workflows de pacotes passam a nomear zips e artifacts como `SO - versão do app` e publicar os assets em GitHub Releases para consumo pela Landing Page.
- `2.0` — 2026-08-03 — Atualizada a regra de distribuição para refletir que a Landing Page foi movida para repositório próprio e o diretório legado `landing-page/` foi removido do app principal.
- `1.9` — 2026-08-02 — Registrado que `landing-page/` e sua stack institucional ficam fora dos pacotes distribuíveis do app principal.
- `1.8` — 2026-08-02 — Pacotes passam a manter apenas README de instalacao na raiz da plataforma, separado por execucao local e execucao em rede, removendo README de desenvolvimento de `Aplicativo/`.
- `1.7` — 2026-07-27 — Pacote Windows gerado por GitHub Actions passa a ser montado em staging limpo com runtime PyInstaller, sem arvore fonte e com launchers apontando para `SistemaFinanceiro.exe`.
- `1.6` — 2026-07-06 — Inclusao de servidor Linux em `DOMINIO_DO_SERVIDOR:8030`, scripts de hosts para clientes e regras padrao de Host/Origin.
- `1.5` — 2026-07-04 — Normalizacao de hosts/origens permitidos documentada para modo rede e launchers LAN.
- `1.4` — 2026-07-04 — Pacotes passam a documentar e entregar launchers separados para modo local e modo rede/LAN.
- `1.3` — 2026-07-02 — Pacote macOS passa a usar runtime PyInstaller; build Windows PyInstaller documentado como dependente de ambiente Windows.
- `1.2` — 2026-07-02 — Pacotes finais passam a excluir `docs/` para reduzir superficie de engenharia reversa e entregar somente runtime e instrucoes de instalacao.
- `1.1` — 2026-07-01 — Spec atualizada para refletir pacotes por plataforma em `MacOS/` e `Windows/`.
- `1.0` — 2026-06-30 — Spec criada para documentar regras de geracao, limpeza, validacao e instalacao do pacote macOS.

## Relacionados

- [[sdd]]
- [[templates/spec-template|Template de spec]]
- [[arquitetura]]
- [[requisitos]]
- [[specs/instrucoes-app]]
- [[specs/seguranca-autenticacao]]
