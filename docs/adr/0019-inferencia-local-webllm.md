---
tipo: adr
area: ia-local
status: em-implementacao
versao: 1.8
atualizado: 2026-11-27
relacionados:
  - "[[0002-modularizacao-frontend]]"
  - "[[0006-classificacao-assistida-local]]"
  - "[[0010-segredos-criptografados-sqlite]]"
  - "[[../specs/consultor]]"
  - "[[../distribuição]]"
tags: [adr, "area/ia-local", "status/em-implementacao"]
aliases: ["ADR-0019", "Inferência local WebLLM"]
---

# ADR-0019 — Inferência local compartilhada com WebLLM

> [!info] Status
> **em-implementacao** · área: `ia-local` · atualizado em 2026-11-27 · relacionados: [[0002-modularizacao-frontend]], [[0006-classificacao-assistida-local]], [[0010-segredos-criptografados-sqlite]], [[../specs/consultor]], [[../specs/tendencias-saude-financeira]], [[../distribuição]]

## Contexto

O Consultor e Tendências precisam de sínteses de IA com o mesmo requisito de privacidade e disponibilidade. Duplicar a seleção de IA local, remota e resumo determinístico em cada módulo faria consentimento, fallback e experiência divergirem. A aplicação é offline-first, já preserva o backend Python como fronteira das regras financeiras e não possui build step no frontend.

## Decisão

Adotar WebLLM como opção de inferência local no navegador, com `Qwen2.5-1.5B-Instruct-q4f16_1-MLC` como modelo padrão. Uma política central `ai_execution_settings` define `local_primeiro` e o `local_model_id` por usuário, e é consumida por todos os recursos: local → remota consentida → determinística. A IA remota continua disponível como fallback somente quando já configurada e autorizada pelo usuário.

Se a geração perder o dispositivo GPU por memória insuficiente, o cliente descarrega o engine e tenta temporariamente `Qwen3-0.6B-q4f16_1-MLC`, sem regravar a preferência do usuário. A troca temporária é informada na interface; o usuário continua podendo escolher outro modelo nas Preferências. O Gemma permanece disponível no catálogo, mas não é mais o fallback automático.

Como alguns navegadores expõem WebGPU à página mas falham ao inicializar o Dedicated Worker, o cliente tenta primeiro criar o engine diretamente na página. Em navegadores que não sejam Safari/WebKit, usa o protocolo oficial do WebLLM no Worker como fallback; no Safari, evita essa segunda tentativa automática para não repetir travamentos conhecidos do WebGPU em Worker. Falhas são registradas no Console somente com etapa, tipo e mensagem truncada, sem prompt, resposta ou dados financeiros.

A inicialização é single-flight: chamadas concorrentes para o mesmo modelo compartilham a Promise pendente, enquanto a troca de modelo descarta o preparo anterior. O cliente instancia `MLCEngine` ou `WebWorkerMLCEngine` diretamente e chama `reload()`, preservando uma referência à instância pendente para que `unload()` possa abortar o carregamento antes da terminação do Worker. Eventos `error`/`messageerror` do Worker e um limite de 20 segundos para o handshake encerram falhas que não retornariam pela API do WebLLM. A tela de Preferências acompanha por polling curto uma preparação iniciada por Tendências ou Consultor, interrompe esse polling quando o usuário sai da tela e força nova leitura ao retornar. Quando o Safari perde o `GPUDevice`, `BindingError` e `GPUDeviceLostInfo` são tratados como perda de GPU; o descarte não tenta executar `unload()` sobre um binding já inválido e a interface orienta recarregar a página.

Além da inicialização single-flight, toda geração local passa por uma fila única compartilhada por Tendências e Consultor. Uma análise só adquire o engine depois que a anterior conclui ou falha; cancelamentos enquanto aguardam na fila não inicializam nem descarregam o engine de outra análise. Assim, uma perda de GPU ou limpeza de engine em uma tentativa não pode ocorrer simultaneamente à geração de outro módulo.

As Preferências exibem um catálogo fechado de modelos WebLLM já presentes no runtime vendorizado, com estimativa de memória e indicação de uso. O catálogo inclui duas opções ultracompactas adicionais: `Qwen2.5-0.5B-Instruct-q4f16_1-MLC`, para preservar melhor a aderência a instruções com menor consumo, e `SmolLM2-135M-Instruct-q0f16-MLC`, para priorizar compatibilidade e economia de memória, aceitando menor capacidade em análises extensas. A troca de seleção não apaga o cache anterior; cada modelo é identificado separadamente pelo cache privado do navegador. O botão de atualização permite remover e reconstruir o cache do modelo selecionado quando houver falha ou atualização dos pesos.

O runtime JavaScript e seu worker serão vendorizados com versão, hash e licença auditáveis. A implementação atual usa WebLLM `0.2.89`; a CSP libera somente `wasm-unsafe-eval` para a compilação do runtime WebAssembly, sem liberar `unsafe-eval` para JavaScript. Os pesos do modelo não entram no instalador principal: serão baixados no primeiro uso a partir de origem fixada e mantidos no cache privado do navegador. Um pacote offline opcional poderá ser avaliado separadamente.

As Preferências oferecem controle explícito para baixar, verificar e remover o modelo. Esse cache pertence ao perfil e à origem do navegador, portanto não fica na pasta do aplicativo e não pode ser compartilhado por um servidor entre usuários ou máquinas. Instalações via servidor exigem download uma vez por perfil cliente compatível.

Arquivos presentes no cache não significam engine pronto: o cliente verifica `navigator.gpu`, solicita um adaptador WebGPU e só apresenta o modelo como pronto depois que o engine é criado com sucesso. O preparo e a inferência têm timeout e cancelamento explícitos; o descarte do engine impede que uma promessa antiga reative um runtime depois de uma falha ou cancelamento.

O backend continua montando o contexto minimizado, validando propriedade, aplicando quota/cooldown e pós-processando a saída. A inferência local recebe o prompt fechado e o contexto do card por uma rota autenticada; a resposta volta ao backend para a validação e persistência usuais. Nenhuma chave de provedor é exposta ao navegador.

## Consequências

- Usuários compatíveis usam Consultor e Tendências sem conta nem API key e sem enviar o contexto para um provedor externo.
- Consentimento e ordem de execução têm uma única origem; um recurso não pode usar IA remota se a política central não o permitir.
- O primeiro uso requer download e WebGPU; a interface deve indicar progresso, capacidade e erros recuperáveis.
- O modelo ocupa espaço no cache do navegador e pode ser removido por políticas do próprio navegador.
- A dependência adiciona worker, política de Content Security Policy e cabeçalhos de isolamento; todos precisam ser compatíveis com a distribuição local e LAN. A inicialização preferencial na página reduz a dependência operacional do Worker, mantendo-o para navegadores em que o engine direto não seja viável.
- A qualidade local é inferior à de alguns provedores remotos. A escolha explícita de prioridade permite equilibrar privacidade, velocidade e qualidade.

## Alternativas consideradas

| Alternativa | Decisão |
|---|---|
| Manter somente IA remota | Rejeitada: mantém custo, conta e envio de dados como requisito. |
| Embutir pesos do modelo no instalador principal | Adiada: torna cada instalador e atualização substancialmente maior. |
| Executar modelo local no backend Python | Rejeitada: introduziria runtime/modelos nativos e requisitos de distribuição incompatíveis com a arquitetura atual. |
| Mover contexto financeiro e regras ao JavaScript | Rejeitada: viola a fronteira do núcleo Python e aumenta o risco de inconsistência. |

## Changelog

- `1.8` — 2026-11-27 — Torna o descarte do engine idempotente, ignorando chamadas repetidas de `unload()` após a destruição do `GPUDevice`.
- `1.7` — 2026-11-27 — Protege a troca/remoção de modelos contra conclusões tardias de uma inicialização invalidada, evitando que ela descarregue ou limpe o engine da nova tentativa.
- `1.6` — 2026-11-27 — Adiciona Qwen 2.5 0.5B e SmolLM2 135M ao catálogo fechado de modelos locais, com indicação explícita do compromisso entre memória e capacidade.
- `1.5` — 2026-11-27 — Adiciona fila única de gerações locais entre Tendências e Consultor, com cancelamento seguro antes do início para evitar concorrência no mesmo dispositivo WebGPU.
- `1.4` — 2026-11-27 — Trata `BindingError`/`GPUDeviceLostInfo` como perda do dispositivo WebGPU, evita warning de limpeza incompatível e orienta recarga da página.
- `1.3` — 2026-11-27 — Sincroniza o ciclo de vida da tela de Preferências com preparos em segundo plano e inclui o source map do runtime WebLLM para remover o 404 do Console.
- `1.2` — 2026-11-27 — Atualiza o runtime para WebLLM 0.2.89, torna o preparo single-flight e cancelável, captura falhas/timeout do Worker, evita fallback automático pelo Worker no Safari e usa Qwen3 0.6B como fallback de memória.
- `1.1` — 2026-11-26 — Prioriza o engine direto na página diante de falhas recorrentes no Worker do Edge, mantém fallback para Worker e adiciona diagnóstico técnico seguro no Console.
- `1.0` — 2026-11-26 — Diferencia pesos baixados de engine pronto, verifica o adaptador WebGPU e adiciona timeout/cancelamento seguro para impedir carregamento infinito e fallback remoto após cancelamento explícito.
- `0.9` — 2026-11-18 — Documenta o retry do modelo local ultraleve no contexto principal quando o Worker Safari devolve a perda da GPU como `string_error`.
- `0.8` — 2026-11-18 — Registra a necessidade de invalidar o cache dos módulos cliente e worker quando o fallback local é alterado, evitando que navegadores executem o cliente WebLLM anterior.
- `0.7` — 2026-11-18 — Adiciona fallback local temporário para o Gemma 3 1B quando o modelo selecionado perde o dispositivo GPU por memória insuficiente durante a geração.
- `0.6` — 2026-11-18 — Substitui o modelo padrão pelo Qwen 2.5 1.5B, adiciona catálogo fechado selecionável por usuário, cache separado por modelo e atualização forçada do cache selecionado.
- `0.5` — 2026-10-10 — Registra a exceção CSP mínima `wasm-unsafe-eval`, necessária para o runtime WebAssembly local do WebLLM e distinta de `unsafe-eval` JavaScript.
- `0.4` — 2026-10-10 — Adiciona controles explícitos do cache privado do navegador; confirma que pesos não pertencem ao diretório da aplicação nem ao host do servidor.
- `0.3` — 2026-10-10 — Escopo ampliado para política central compartilhada por Consultor e Tendências, com fallback determinístico e consentimento remoto único.
- `0.2` — 2026-10-10 — Runtime WebLLM 0.2.85 vendorizado em `web/vendor/webllm/0.2.85/`, com licença Apache-2.0 e SHA-256 registrado; worker passa a importar somente o artefato local.
- `0.1` — 2026-10-10 — Decisão inicial de adotar WebLLM local-first no Consultor, com Qwen 2.5 3B, download no primeiro uso e fallback remoto consentido.

## Relacionados

- [[0002-modularizacao-frontend]]
- [[0006-classificacao-assistida-local]]
- [[0010-segredos-criptografados-sqlite]]
- [[../specs/consultor]]
- [[../distribuição]]
