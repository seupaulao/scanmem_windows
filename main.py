import sys
from process import list_processes, open_process, close_process, get_process_name
from memory import TYPE_MAP
from scanner import Scanner


def print_help():
    print("""
Comandos:
  proc                    Listar processos
  set <pid>               Selecionar processo
  set type <tipo>         Definir tipo de dado (int8, int16, int32, int64,
                          uint8, uint16, uint32, uint64, float, double)
  scan <valor>            Scan inicial (primeira busca)
  scan >                  Next scan: maior que anterior
  scan <                  Next scan: menor que anterior
  scan =                  Next scan: igual ao anterior
  scan !=                 Next scan: diferente do anterior
  scan >=                 Next scan: maior ou igual
  scan <=                 Next scan: menor ou igual
  scan changed            Next scan: valor mudou
  scan unchanged          Next scan: valor não mudou
  filter <addr> <valor>   Filtrar resultado específico
  results [n]             Mostrar resultados (padrão: 20)
  write <addr> <valor>    Escrever em endereço
  write all <valor>       Escrever em todos os matches
  reset                   Limpar resultados e recomecer
  debug scan <valor>      Scan com diagnóstico detalhado
  help                    Mostrar esta ajuda
  quit                    Sair
""")


def parse_value(s, data_type):
    try:
        if data_type in ("float", "double"):
            return float(s)
        elif data_type.startswith("u"):
            return int(s)
        else:
            return int(s)
    except ValueError:
        print(f"Valor inválido: {s}")
        return None


def cmd_proc():
    processes = list_processes()
    print(f"\n{'PID':>8}  {'Nome'}")
    print("-" * 50)
    for pid, name in sorted(processes, key=lambda x: x[1].lower()):
        print(f"{pid:>8}  {name}")
    print(f"\nTotal: {len(processes)} processos")


def cmd_set_type(scanner, type_name):
    try:
        scanner.set_type(type_name)
        print(f"Tipo definido para: {type_name}")
    except ValueError as e:
        print(e)


def cmd_scan(scanner, args, debug=False):
    if not args:
        print("Uso: scan <valor> | scan > | scan < | scan = | scan != | scan changed | scan unchanged")
        print("     debug scan <valor>  (modo debug com diagnóstico)")
        return

    op = args[0]

    simple_ops = {">": ">", "<": "<", "=": "==", "!": "!=", ">=": ">=", "<=": "<="}

    if op in simple_ops:
        op = simple_ops[op]

    operators_no_value = {"changed", "unchanged"}
    operators_with_or_without_value = {">", "<", "==", "!=", ">=", "<="}

    if op in operators_no_value:
        if scanner.scan_count == 0:
            print("Faça um scan inicial primeiro.")
            return
        count = scanner.next_scan(op)
        print(f"Resultados: {count}")
        return

    if op in operators_with_or_without_value:
        if scanner.scan_count == 0:
            print("Faça um scan inicial primeiro.")
            return
        if len(args) >= 2:
            value = parse_value(args[1], scanner.data_type)
            if value is None:
                return
            count = scanner.next_scan(op, value)
        else:
            count = scanner.next_scan(op)
        print(f"Resultados: {count}")
        return

    if scanner.scan_count == 0:
        value = parse_value(op, scanner.data_type)
        if value is None:
            return
        count = scanner.initial_scan(value, debug=debug)
        print(f"Scan inicial: {count} resultados encontrados")
    else:
        value = parse_value(op, scanner.data_type)
        if value is None:
            return
        count = scanner.next_scan("==", value)
        print(f"Next scan: {count} resultados encontrados")


def cmd_results(scanner, args):
    limit = 20
    if args:
        try:
            limit = int(args[0])
        except ValueError:
            pass

    results = scanner.get_results(limit)
    if not results:
        print("Nenhum resultado encontrado.")
        return

    print(f"\n{'Endereço':>18}  {'Valor':>15}  {'(hex)'}")
    print("-" * 55)
    for addr, data in results:
        val = None
        from memory import unpack_value
        val = unpack_value(data, scanner.data_type)
        hex_str = data.hex() if data else "N/A"
        print(f"0x{addr:016X}  {val:>15}  0x{hex_str}")

    total = len(scanner.results)
    if total > limit:
        print(f"\n... e mais {total - limit} resultados (use 'results {total}' para ver todos)")


def cmd_write(scanner, args):
    if len(args) < 2:
        print("Uso: write <addr> <valor> | write all <valor>")
        return

    if args[0] == "all":
        value = parse_value(args[1], scanner.data_type)
        if value is None:
            return
        count = scanner.write_all(value)
        print(f"Escrito em {count} endereços")
    else:
        try:
            addr = int(args[0], 16) if args[0].startswith("0x") else int(args[0])
        except ValueError:
            print("Endereço inválido")
            return

        value = parse_value(args[1], scanner.data_type)
        if value is None:
            return

        if scanner.write_value(addr, value):
            print(f"Escrito {value} em 0x{addr:016X}")
        else:
            print("Falha ao escrever")


def cmd_filter(scanner, args):
    if len(args) < 2:
        print("Uso: filter <addr> <valor>")
        return

    try:
        addr = int(args[0], 16) if args[0].startswith("0x") else int(args[0])
    except ValueError:
        print("Endereço inválido")
        return

    value = parse_value(args[1], scanner.data_type)
    if value is None:
        return

    if addr in scanner.results:
        scanner.results = {addr: scanner.results[addr]}
        print(f"Filtrado para endereço 0x{addr:016X}")
    else:
        print("Endereço não encontrado nos resultados")


def main():
    print("=" * 50)
    print("  scanmem Windows - Memory Scanner")
    print("  Digite 'help' para ver os comandos")
    print("=" * 50)

    handle = None
    pid = None
    scanner = None

    while True:
        try:
            prompt = f"scanmem> "
            line = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not line:
            continue

        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd == "quit" or cmd == "exit":
            break

        elif cmd == "help":
            print_help()

        elif cmd == "proc":
            cmd_proc()

        elif cmd == "set":
            if not args:
                print("Uso: set <pid> | set type <tipo>")
                continue

            if args[0].lower() == "type":
                if len(args) < 2:
                    print(f"Tipos disponíveis: {', '.join(TYPE_MAP.keys())}")
                    continue
                if scanner:
                    cmd_set_type(scanner, args[1])
                else:
                    print("Selecione um processo primeiro.")
            else:
                try:
                    new_pid = int(args[0])
                except ValueError:
                    print("PID inválido")
                    continue

                if handle:
                    close_process(handle)

                try:
                    handle = open_process(new_pid)
                    pid = new_pid
                    scanner = Scanner(handle)
                    name = get_process_name(pid)
                    print(f"Processo selecionado: {name} (PID {pid})")
                except OSError as e:
                    print(e)
                    handle = None

        elif cmd == "scan":
            if not scanner:
                print("Selecione um processo primeiro.")
                continue
            cmd_scan(scanner, args)

        elif cmd == "debug":
            if not scanner:
                print("Selecione um processo primeiro.")
                continue
            if args and args[0].lower() == "scan":
                cmd_scan(scanner, args[1:], debug=True)
            else:
                print("Uso: debug scan <valor>")

        elif cmd == "results":
            if not scanner:
                print("Selecione um processo primeiro.")
                continue
            cmd_results(scanner, args)

        elif cmd == "write":
            if not scanner:
                print("Selecione um processo primeiro.")
                continue
            cmd_write(scanner, args)

        elif cmd == "filter":
            if not scanner:
                print("Selecione um processo primeiro.")
                continue
            cmd_filter(scanner, args)

        elif cmd == "reset":
            if scanner:
                scanner.reset()
                print("Resultados limpos.")
            else:
                print("Nenhum scanner ativo.")

        else:
            print(f"Comando desconhecido: {cmd}. Digite 'help' para ver os comandos.")

    if handle:
        close_process(handle)
    print("Saindo...")


if __name__ == "__main__":
    main()
