# Tasks - scanmem Windows

## Implementação

- [x] 1. Criar estrutura de diretórios e arquivos base
- [x] 2. Implementar `process.py`: enumeração de processos
- [x] 3. Implementar `memory.py`: leitura e escrita de memória
- [x] 4. Implementar `scanner.py`: initial scan e next scan
- [x] 5. Implementar `main.py`: CLI interativo
- [x] 6. Criar `requirements.txt`
- [x] 7. Criar `readme.md` com documentação completa
- [x] 8. Testes manuais com programa alvo

## Correções (v0.1.1)

- [x] 9. Fix: VirtualQueryEx com BaseAddress 0 (ctypes c_void_p None)
- [x] 10. Fix: Performance do initial scan (ler blocos de 64KB)
- [x] 11. Fix: WriteProcessMemory (adicionar VirtualProtectEx)
- [x] 12. Fix: Operadores de comparação (scan >, <, =, etc.)
- [x] 13. Fix: Next scan sem valor (comparar contra valor anterior)
- [x] 14. Adicionar comando `debug scan`
- [x] 15. Proteção contra loop infinito em get_memory_regions
