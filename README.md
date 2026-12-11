# Sistema Financeiro — aplicativo de finanças pessoais local-first

O **Sistema Financeiro** é um aplicativo gratuito e open source para controle financeiro pessoal: contas correntes, cartões de crédito, faturas, investimentos, orçamento, importação de extratos e Saúde Financeira em um só lugar.

Ele roda no seu próprio computador, com os dados armazenados localmente em SQLite e sem dependência obrigatória de nuvem para o uso diário. É uma alternativa privada para quem procura um aplicativo de finanças pessoais, controle de gastos e organização do orçamento doméstico.

Página oficial: [sistemafinanceiro.app.br](https://sistemafinanceiro.app.br) · [Baixar o aplicativo para Windows, macOS e Linux](https://sistemafinanceiro.app.br/download)

## Recursos principais

- Contas correntes multi-moeda (`BRL`, `USD`, `EUR`, `GBP`)
- Lançamentos, categorias, subcategorias, tags e recorrências
- Cartões de crédito com faturas, parcelas e limites
- Portfólio de investimentos e renda fixa
- Limites de gastos por categoria e objetivos financeiros
- Importação de extratos e planilhas modelo
- Score de Saúde Financeira e análise de tendências
- Classificação assistida baseada nos hábitos locais
- Modo Privacidade para ocultar valores em tela
- Uso local ou acesso controlado em uma rede doméstica confiável

## Privacidade e arquitetura

O aplicativo foi projetado para ser **local-first**: o banco de dados principal fica no computador do usuário, os valores monetários são armazenados com precisão em centavos e o acesso externo é opcional. O backend usa Python sem framework web; o frontend usa HTML, CSS e JavaScript nativo, sem etapa de build.

**Aviso de segurança:** o software é fornecido sem garantia e ainda não passou por auditoria de segurança independente. O banco SQLite principal não é criptografado em repouso por padrão; consulte o [guia de segurança e transparência de dados](docs/seguranca.md) antes de ativar integrações externas, IA remota, modo LAN ou backups.

## Baixe uma versão pronta

Os pacotes oficiais gratuitos para [Windows, macOS e Linux estão disponíveis na página de download](https://sistemafinanceiro.app.br/download). Também é possível consultar o [histórico de versões e as notas das Releases no GitHub](../../releases).

## Como rodar a partir do código

Pré-requisito: Python 3 instalado. Para executar a partir do código-fonte,
instale as dependências fixadas:

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

`cryptography` é usada para segredos e backups criptografados; `certifi`
fornece um bundle de certificados para conexões HTTPS externas quando o
ambiente Python não oferece um bundle adequado. Os pacotes prontos já incluem
essas bibliotecas.

Na primeira execução, o aplicativo cria automaticamente um banco SQLite vazio e fica disponível no navegador em modo local.

## Documentação, instalação e contribuição

- [Documentação técnica e especificações do produto](docs/README.md)
- [Instruções de deploy em rede local ou servidor](README-deploy.md)
- [Como obter ajuda e participar das Discussions](.github/SUPPORT.md)
- [Política de segurança e reporte privado de vulnerabilidades](SECURITY.md)
- [Guia de segurança e transparência de dados](docs/seguranca.md)
- [Licença Apache 2.0](LICENSE)

A documentação técnica cobre arquitetura, módulos, regras de negócio, segurança, distribuição e o processo de Spec Driven Development (SDD) usado neste repositório.

## Licença

Distribuído gratuitamente como projeto open source sob a **Apache License 2.0**.
