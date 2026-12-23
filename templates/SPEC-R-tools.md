# СПЕЦИФИКАЦИЯ: ИНСТРУМЕНТЫ

| Поле | Значение |
|---|---|
| Файл | `doc/SPEC/R.tools.md` |
| Дата | ГГГГ-ММ-ДД |
| Автор | <...> |
| Статус | действует |
| Область | все внешние утилиты сборки, проверки, упаковки, выпуска, документации и стендов |

## 1. Правила

1.1. Любая внешняя утилита, от которой зависит результат, указывается
здесь. Скрытая зависимость — дефект сборки.
1.2. Для каждой: назначение, минимальная версия, обязательность
(required/optional), команда проверки, поведение при отсутствии
(FAIL/SKIP), альтернатива, лицензия.
1.3. Версии фиксируются датой снимка; при обновлении — новая строка/дата,
старое не удаляется.
1.4. Скрипты проверяют наличие утилит и печатают понятный SKIP/FAIL;
молчаливый обход запрещён.
1.5. Текущая среда разработки — Linux; Windows допускается как будущая
инструментальная среда. Скрипты не должны делать Linux единственным
путём: для Windows указать WSL/Git Bash/аналог и ограничения (`flock`,
GNU date, soffice, пути).

## 2. Базовая среда (всегда доступна)

| Утилита | Мин. версия | Обяз. | Проверка | При отсутствии | Лицензия |
|---|---|---|---|---|---|
| bash | 4.4 | да | `bash --version` | FAIL | GPL |
| git | 2.30 | да | `git --version` | FAIL | GPL |
| make | 4.3 | да | `make --version` | FAIL | GPL |
| gcc/g++ | 10 | да | `gcc --version` | FAIL (если C/C++) | GPL |
| python3 | 3.9 | да | `python3 --version` | FAIL | PSF |
| go | <версия> | да | `go version` | FAIL (если Go) | BSD |

## 3. Сборка и проверки

| Утилита | Назначение | Обяз. | Проверка | При отсутствии |
|---|---|---|---|---|
| golangci-lint | линт Go (агрегатор); обязателен для Go | да (Go) | `golangci-lint --version` | FAIL (CI) / SKIP локально, если CI гоняет |
| goimports | импорты Go | optional | `goimports --help` | SKIP |
| gomarkdoc | генерация README из go-doc | да (Go) | `gomarkdoc --help` | FAIL (Go) / fallback `go doc -all` |
| staticcheck | статика Go | optional | `staticcheck -version` | SKIP |
| clang-tidy | статика C/C++ | optional | `clang-tidy --version` | SKIP |
| cargo | сборка Rust | по проекту | `cargo --version` | FAIL |
| cmake | сборка C/C++ | по проекту | `cmake --version` | FAIL |
| pytest | тесты Python | по проекту | `pytest --version` | FAIL |
| shellcheck | статика bash | optional | `shellcheck --version` | SKIP |
| qemu-* | кросс-исполнение | optional | `qemu-arm --version` | SKIP |
| iverilog/verilator | HDL-симуляция | по проекту | `iverilog -V` | FAIL |
| kicad-cli | DRC/ERC, герберы | по проекту | `kicad-cli version` | FAIL |

## 4. Документация (TXT/ODT/PDF)

| Утилита | Назначение | Обяз. | Проверка | При отсутствии |
|---|---|---|---|---|
| pandoc | Markdown → TXT/ODT | optional | `pandoc --version` | TXT: fallback python; ODT/PDF: FAIL (strict) / SKIP |
| libreoffice/soffice | ODT → PDF | optional | `soffice --version` | PDF: FAIL (strict) / SKIP |
| weasyprint | HTML → PDF (fallback) | optional | `weasyprint --version` | SKIP |
| chromium | HTML → PDF (качественный) | optional | `chromium --version` | SKIP |
| xelatex | PDF напрямую (fallback) | optional | `xelatex --version` | SKIP |
| pdftotext | отпечаток PDF IDEA | optional | `pdftotext -v` | SKIP (CI обязан) |
| sha256sum | контрольные суммы | да | `sha256sum --version` | FAIL |

Правило: TXT собирается всегда (pandoc или встроенный python-конвертер).
ODT/PDF требуют pandoc+soffice; при отсутствии — явный SKIP/FAIL по режиму
strict, а не «пустой файл». Плейсхолдеры версии обязательны к подстановке.
TXT здесь — **артефакт сборки**; источник — Markdown (`REGULATION.md`
§4.10).

## 5. Упаковка и поставка

| Утилита | Назначение | Обяз. | Проверка | При отсутствии |
|---|---|---|---|---|
| dpkg-deb | DEB | по проекту | `dpkg-deb --version` | FAIL |
| rpmbuild | RPM | по проекту | `rpmbuild --version` | FAIL |
| abuild/apk | Alpine/OpenWrt | по проекту | `apk --version` | FAIL |
| zip | архивы | optional | `zip -v` | SKIP |
| git | теги/архив | да | `git --version` | FAIL |

## 6. Стенды и железо

| Стенд | Доступ | Что проверяет | Владелец | Дата |
|---|---|---|---|---|
| <...> | ssh/ключ | L5 приёмка | <...> | <...> |

## 7. Обновление приложения

7.1. Новая утилита → строка здесь + проверка в скрипте.
7.2. Мажорное обновление → проверка совместимости, запись в прил. R и в
`AGENT-LOG.md`.
7.3. Удаление утилиты → статус DEPRECATED, дата, замена.

## 8. Инструментальный реестр ИИ (если применяется)

Для каждой позиции зафиксируйте ID, тип, название, поставщика и ссылку
на источник. Добавьте версию или ревизию, назначение и обязательность,
лицензию или ссылку на условия использования.

Проверь источник и условия до допуска; неизвестный источник или
условия — стоп. Не подставляй предполагаемую версию вместо скрытой
поставщиком ревизии. Указывай ID в записи по `AGENT-REVIEW`.
Повторно не переписывай сведения из других таблиц R, Go `pkg/EXTERNAL.md`
или SBOM: ссылайся на существующую запись и добавляй только недостающие
сведения. R не заменяет реестры зависимостей и состава поставки.
Секреты в реестр не вносятся. Если ИИ не используется — `N/A`.
