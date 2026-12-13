# СПРАВКА CLI (шаблон)

| Поле | Значение |
|---|---|
| Файл | `templates/CLI-HELP.md` |
| Дата | ГГГГ-ММ-ДД |

Полная справка (`--help`/`help`) для CLI/TUI на Go. Текст — English; один
источник с `flag.FlagSet`/`usage()`; без секретов и TUI.

```
<PURPOSE: 1-3 строки, что делает и чего не делает>

Usage:
  <app> [options] <command> [args]
  <app> <widget> <args>            # если TUI/dialog-совместимый

Commands:
  <cmd>    <кратко>

Options:
  -h, --h          short help
  -help, --help    this help (examples, env, exit codes)
  --version        print version and exit
  <option> <...>   <смысл; default: ...; env: ...>

Widgets/Arguments:
  --<widget> <text> <height> <width> ...

Examples:
  <app> <command> --config ./app.yaml
  <app> --widget "text" 0 0

Environment:
  <VAR>   <смысл> (default: ...)

Exit codes:
  0  ok
  1  error/cancel
  2  usage error
  <...>

Version:
  <app> <version> (<git hash/build>)

See also:
  man <app>(1), README, SPEC.
```

Правила:

- `-h/--h` коротко; `-help/--help/help` полно;
- stdout, код 0, без TTY/файлов/сети;
- English; без ANSI при pipe; стабильный порядок;
- примеры копируемые; ENV/коды/версия обязательны.
