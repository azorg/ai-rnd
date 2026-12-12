# Паттерн: встроенная справка CLI (Go)

## 1. Зачем

Справка — часть контракта CLI, а не «текст в README». Пользователь и
агент должны получить назначение, примеры, переменные окружения, коды
возврата и версию без чтения исходников.

## 2. Обязательные формы

| Вызов | Что печатает | Куда | Код |
|---|---|---|---|
| `-h`, `--h` | короткая справка (флаги/использование) | stdout | 0 |
| `-help`, `--help` | полная usage: назначение, примеры, ENV, коды, версия | stdout | 0 |
| `help` (подкоманда/аргумент) | то же, что `--help` | stdout | 0 |
| `--version`, `-version` | версия (и git-хеш, если есть) | stdout | 0 |
| без аргументов (если требуется команда) | краткая подсказка + usage | stderr | 2 |

Правила:

1. `-h/--h` — короткая (флаги), `-help/--help`/`help` — полная; не
   смешивать.
2. Справка не запускает TUI/сеть/файлы и не требует TTY; работает в
   pipe/CI.
3. Текст — **English** (runtime/CLI), комментарии/документы — русский.
4. Один источник: `flag.FlagSet` + функция `usage(w io.Writer)`;
   примеры/ENV/коды — в ней же, без дублей в README.
5. `--help`/`--version` — код 0; ошибка разбора — 2; никаких паник.
6. Секреты/токены в справке и примерах не печатаются.
7. Ширина — по терминалу/80; без ANSI при pipe; стабильный порядок.

## 3. Что должно быть в полной справке

- назначение (1–3 строки) и границы;
- usage/synopsis;
- команды/виджеты/аргументы;
- опции и значения по умолчанию;
- примеры (2–5, копируемые);
- переменные окружения (имя, смысл, умолчание);
- коды возврата;
- версия/сборка (или ссылка на `--version`);
- «см. также» (man/README/SPEC) — если есть.

## 4. Go-каркас

```go
func newFlagSet() (*flag.FlagSet, *options) {
    fs := flag.NewFlagSet("app", flag.ContinueOnError)
    opt := &options{}
    fs.StringVar(&opt.Config, "config", "", "path to config (env APP_CONFIG)")
    fs.BoolVar(&opt.Verbose, "v", false, "verbose output")
    fs.Usage = func() { usage(fs, os.Stdout) }
    return fs, opt
}

func usage(fs *flag.FlagSet, w io.Writer) {
    fmt.Fprintf(w, "app %s - short purpose\n\n", version)
    fmt.Fprintf(w, "Usage:\n  app [options] <command> [args]\n\n")
    fmt.Fprintln(w, "Commands:")
    fmt.Fprintln(w, "  run   start ...")
    fmt.Fprintln(w, "\nOptions:")
    fs.SetOutput(w); fs.PrintDefaults()
    fmt.Fprintln(w, "\nExamples:")
    fmt.Fprintln(w, "  app run --config ./app.yaml")
    fmt.Fprintln(w, "\nEnvironment:")
    fmt.Fprintln(w, "  APP_CONFIG  config path (default ./app.yaml)")
    fmt.Fprintln(w, "\nExit codes:")
    fmt.Fprintln(w, "  0 ok, 1 error, 2 usage")
}

func main() {
    if len(os.Args) == 2 && (os.Args[1] == "help" || os.Args[1] == "--help" || os.Args[1] == "-help" || os.Args[1] == "--h" || os.Args[1] == "-h") {
        fs, _ := newFlagSet(); usage(fs, os.Stdout); return
    }
    if len(os.Args) == 2 && (os.Args[1] == "--version" || os.Args[1] == "-version") {
        fmt.Println("app " + version); return
    }
    // flag.Parse; TUI/команда...
}
```

`flag` уже обрабатывает `-h`/`-help` как ErrHelp; но для `--h`, `help`
и полной справки нужен явный разбор до запуска TUI.

## 5. Тесты

- golden/`strings.Contains` для `-h`, `--h`, `-help`, `--help`, `help`;
- код 0 и вывод в stdout; без TTY;
- `--version` содержит версию;
- ошибка разбора — код 2, подсказка;
- примеры/ENV/коды присутствуют;
- нет секретов/ANSI при pipe;
- справка не создаёт файлов/не запускает TUI.

## 6. Антипаттерны

- Справка только в README/`--help` без примеров/ENV/кодов.
- `-h` запускает TUI или требует TTY.
- Разные тексты для `help` и `--help`.
- Версия дублируется в коде и справке.
- Секреты/реальные пути в примерах.
- Русский текст в runtime-справке.

## 7. Шаблон

[`templates/CLI-HELP.txt`](../templates/CLI-HELP.txt) — структура полной
справки; [`skills/cli-help`](../skills/cli-help/SKILL.md) — процедура.
