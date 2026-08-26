# scanmem Windows

Scanner de memória para Windows em Python, inspirado no scanmem para Linux.

## Prompt Inicial

> "quero um plano de implementação para criar um scanmem simples para windows em python."
> "coloque no plano que deve ser criado um 'readme.md' que contemple a arquitetura e as evoluções do software, caso posteriormente eu deseje implementar. coloque também um 'tasks.md' contemplando as etapas de implementação, no readme.md coloque uma seção prompt inicial, e vc coloque nele o prompt que deu origem ao plano de implementação completo. No tasks, coloque em formato de checklist."

## Visão Geral

O scanmem Windows é uma ferramenta de escaneamento e modificação de memória de processos em execução. Permite localizar valores na memória de um processo alvo e modificá-los, sendo útil para debug, engenharia reversa e testes.

## Arquitetura

```
┌─────────────────────────────────────────┐
│              main.py (CLI)              │
│    Interface interativa de linha de     │
│              comando                    │
└────────────────┬────────────────────────┘
                 │
    ┌────────────┴────────────┐
    │                         │
┌───▼────────────┐   ┌───────▼────────┐
│  scanner.py    │   │  process.py    │
│ Motor de scan  │   │ Enumeração de  │
│ comparações    │   │ processos      │
└───┬────────────┘   └────────────────┘
    │
┌───▼────────────┐
│  memory.py     │
│ Leitura/escrita│
│ de memória     │
│ (Windows API)  │
└────────────────┘
```

### Camadas

1. **main.py** — CLI interativo, orquestra chamadas
2. **scanner.py** — Motor de scan, mantém estado (resultados, tipo, scan_count)
3. **memory.py** — Operações de baixo nível via ctypes (ReadProcessMemory, WriteProcessMemory, VirtualQueryEx, VirtualProtectEx)
4. **process.py** — Enumeração e abertura de processos (CreateToolhelp32Snapshot, OpenProcess)

## Módulos

### process.py

- `list_processes()` → lista de `(pid, nome)`
- `open_process(pid)` → handle do processo
- `close_process(handle)` → libera handle
- `get_process_name(pid)` → nome do processo

### memory.py

- `get_memory_regions(handle)` → lista de regiões de memória commitadas e legíveis
- `read_memory(handle, address, size)` → bytes lidos
- `write_memory(handle, address, data)` → sucesso/falha (usa VirtualProtectEx para liberar escrita)
- `pack_value(value, type)` → bytes empacotados
- `unpack_value(data, type)` → valor desempacotado
- Tipos suportados: int8, int16, int32, int64, uint8, uint16, uint32, uint64, float, double

### scanner.py

- `Scanner` — classe principal
  - `initial_scan(value)` → escaneia todas as regiões em blocos de 64KB, retorna matches
  - `next_scan(operator, value)` → filtra resultados com comparação (suporta comparação sem valor contra valor anterior)
  - `write_value(addr, value)` → escreve em endereço específico
  - `write_all(value)` → escreve em todos os matches
  - `get_results(limit)` → retorna resultados formatados
  - `reset()` → limpa estado

### main.py

CLI interativo com comandos: proc, set, scan, results, write, filter, reset, help, quit, debug

## Comandos do CLI

| Comando | Descrição |
|---|---|
| `proc` | Lista processos em execução |
| `set <pid>` | Seleciona processo alvo |
| `set type <tipo>` | Define tipo de dado |
| `scan <valor>` | Scan inicial |
| `scan >` | Next scan: valor aumentou |
| `scan <` | Next scan: valor diminuiu |
| `scan =` | Next scan: valor manteve igual |
| `scan !=` | Next scan: valor mudou |
| `scan >=` | Next scan: valor aumentou ou manteve |
| `scan <=` | Next scan: valor diminuiu ou manteve |
| `scan > <valor>` | Next scan: maior que valor específico |
| `scan changed` | Next scan: valor mudou |
| `scan unchanged` | Next scan: valor não mudou |
| `results [n]` | Mostra resultados |
| `write <addr> <valor>` | Escreve em endereço |
| `write all <valor>` | Escreve em todos os matches |
| `filter <addr> <valor>` | Filtra resultado |
| `debug scan <valor>` | Scan com diagnóstico detalhado |
| `reset` | Limpa resultados |

## Changelog

### v0.1.1 — Correções

- **Fix: VirtualQueryEx com BaseAddress 0** — `ctypes.c_void_p` retorna `None` para valor `0`, causava loop prematuro. Corrigido tratando `None` como `0`.
- **Fix: Performance do initial scan** — Leitura de 4 bytes por chamada de API causava congelamento com milhares de regiões. Otimizado para ler blocos de 64KB e escanear em Python.
- **Fix: WriteProcessMemory falhando** — Páginas sem proteção de escrita bloqueavam a operação. Adicionado `VirtualProtectEx` para liberar escrita temporariamente e restaurar proteção original.
- **Fix: Operadores de comparação** — `scan >`, `scan <`, `scan =`, etc. causavam erro de entrada inválida. Lógica de roteamento corrigida para chamar `next_scan` corretamente.
- **Fix: Next scan sem valor** — Operadores como `>` e `<` agora suportam comparação contra o valor anterior armazenado (sem precisar de valor explícito).
- **Adicionado: Comando `debug scan`** — Diagnóstico detalhado para identificar problemas de scan (struct size, regiões, leituras OK/falha).
- **Melhoria: Proteção contra loop infinito** — `get_memory_regions` verifica se o endereço avança entre iterações.

### v0.1.0 — Versão inicial

- Estrutura base do projeto
- Enumeração de processos via `CreateToolhelp32Snapshot`
- Leitura/escrita de memória via `ReadProcessMemory`/`WriteProcessMemory`
- Scan inicial e next scan com comparações
- CLI interativo com comandos básicos
- Suporte a 10 tipos de dados (int8 a double)

## Evoluções Futuras

### v0.2 — Tipos Avançados
- [ ] Suporte a string (scan por texto)
- [ ] Suporte a array de bytes
- [ ] Scan por range de endereços

### v0.3 — UX
- [ ] GUI com tkinter
- [ ] Salvamento/carregamento de sessões (JSON)
- [ ] Histórico de scans (undo)

### v0.4 — Performance
- [ ] Fast scan (endereços alinhados a 4 bytes)
- [ ] Scan paralelo com threading
- [ ] Filtro por protection flags

### v0.5 — Avançado
- [ ] Multi-processo simultâneo
- [ ] Scan por referência (pointer scan)
- [ ] Monitor de memória em tempo real
- [ ] Anti-deteção (elevação de privilégios)

## Dependências

- Python 3.6+
- `ctypes` (stdlib)
- `struct` (stdlib)
- Windows API (kernel32.dll)

Nenhuma dependência externa necessária.

## Como Usar

```bash
python main.py
```

**Exemplo de sessão:**

```
scanmem> proc
    1234  game.exe
    5678  notepad.exe

scanmem> set 1234
Processo selecionado: game.exe (PID 1234)

scanmem> set type int32
Tipo definido para: int32

scanmem> scan 1000
Scan inicial: 247 resultados encontrados

scanmem> scan >
Scan inicial: 47 resultados encontrados

scanmem> scan >
Scan inicial: 17 resultados encontrados

scanmem> scan >
Scan inicial: 3 resultados encontrados

scanmem> scan =
Resultados: 3

scanmem> results
       Endereço          Valor            (hex)
-------------------------------------------------------
0x000000001A2B3C40           1000  0xe8030000
0x000000001A2B3C80           1000  0xe8030000
0x000000001A2B3D00           1000  0xe8030000

scanmem> write 0x000000001A2B3C40 99999
Escrito 99999 em 0x000000001A2B3C40
```
