---
name: lang-cpp
description: 'Практики C++: Core Guidelines, RAII, clang-tidy, sanitizers, CMake; при правке C++.'
---

# C++: лучшие практики

## Когда

Любая правка `.cpp/.cc/.hpp/.h`, изменение публичного API, владения
ресурсами, шаблонов, CMake-целей; разбор ревью и CI.

## Предусловия

- Прочитаны SPEC/AGENTS проекта; стандарт языка (C++17/20/23) и
  ABI/платформы зафиксированы в SPEC/CODING-STANDARD.
- Инструменты: компилятор (`clang++`/`g++`/MSVC), `clang-format`,
  `clang-tidy`, CMake/Ninja (или система проекта), `compile_commands.json`,
  тест-фреймворк (GoogleTest/Catch2/doctest), санитайзеры.

## Порядок

1. Зафиксировать цель и контракт в SPEC/тесте; дифф минимальный.
2. Предупреждения: `-Wall -Wextra -Wpedantic` (плюс проектные
   `-Wconversion -Wshadow`), в CI — `-Werror` для своих целей;
   MSVC — `/W4 /permissive-`; предупреждения не подавлять молча.
3. Формат: `clang-format --dry-run --Werror <файлы>` (версия и
   `.clang-format` в репозитории), отдельно от смысловой правки.
4. Статика: `clang-tidy <файлы> -p build` (bugprone, clang-analyzer,
   cppcoreguidelines, modernize, performance, проектные категории);
   новые находки — храповик, без `// NOLINT` без причины/ID/срока.
5. Тесты и санитайзеры: unit + негативы/краевые случаи; debug-сборка
   с `-fsanitize=address,undefined -fno-omit-frame-pointer`; для
   многопоточного кода — `-fsanitize=thread`; парсеры — фаззинг
   (libFuzzer) в ночном гейте.
6. Сборка: современные CMake-цели (`target_link_libraries`,
   `target_compile_options`, `target_include_directories` с
   `PUBLIC`/`PRIVATE`), debug/release раздельно, воспроизводимо; `ctest`
   или единая цель `make test`.
7. Записать команды, версии компилятора/инструментов и результат в
   отчёт `doc/ai`.

## Правила

- Владение и RAII: без «голых» `new/delete`; `std::unique_ptr`/
  `std::make_unique`, `std::shared_ptr` только для разделяемого
  владения; Rule of Zero/Five; некопируемые типы помечаются явно
  (`= delete`); RAII для файлов/блокировок/сокетов.
- Значения и ссылки: value semantics по умолчанию; `const` повсюду;
  `std::string_view`/`std::span` — только невладеющие параметры без
  выхода за время жизни; `nullptr`; `enum class`; `constexpr` вместо
  макросов.
- Ошибки: исключения не покидают `noexcept`/деструкторы, не
  пересекают C-ABI; для ожидаемых ошибок — `std::optional`,
  `std::variant`, `std::expected` (C++23) или явный результат;
  исключения оборачивают контекст.
- Безопасность памяти и UB: инициализация `{}`; нет C-массивов без
  нужды (`std::array`/`std::vector`); индексация с проверкой границ
  там, где индекс не доказан; `reinterpret_cast` — только на границе
  ABI; нет знакового переполнения и strict-aliasing-хаков; санитайзеры
  в тестах.
- Конкурентность: `std::jthread`/`stop_token`, RAII-блокировки
  (`lock_guard`/`unique_lock`, не голый `lock/unlock`),
  `std::atomic` с явной моделью памяти, нет detached-потоков без
  владельца; TSan.
- API и заголовки: заголовки самодостаточны (include what you use);
  в заголовках минимум включений и нет `using namespace`; публичный
  API стабилен, изменения — SemVer; внутреннее — `namespace detail`/
  анонимный namespace; макросы запрещены, где есть `constexpr`/`inline`.
- Безопасность: границы профиля Core Guidelines Bounds/Type; нет
  секретов в коде/логах; очистка ключевого материала (`std::fill`
  через volatile/`explicit_bzero`) при необходимости; никаких
  `system`/`popen` с внешним вводом.

## Нештатные случаи

- FAIL санитайзера/статики: исправить причину; ложное срабатывание —
  точечное сужение с ID/причиной/сроком; новый дефект — `bugs/NNNN`
  и регресс-тест.
- SKIP: только при обязательном прогоне в CI; записать версию
  инструмента, причину и срок.

## Запреты

- Подавление предупреждений/правил без причины/ID/срока; `-Wno-*`
  глобально; отключение `-Werror` для своих целей ради «зелёного».
- Ручное управление памятью там, где есть RAII; `new`/`delete` в
  новом коде; «голые» указатели-владельцы и висячие представления.
- Исключения из деструкторов; `catch (...)` без перевыброса/логики;
  игнорирование `std::error_code`/результата.
- Переформат всего файла в смысловой правке; ручной PASS вместо
  прогона команд.

## DoD

- [ ] Сборка без новых предупреждений; `clang-format` — чисто.
- [ ] `clang-tidy` — без новых находок; конфиг в репозитории.
- [ ] Unit/негативы зелёные; ASan+UBSan; TSan для потоков; fuzz для
  парсеров.
- [ ] Владение/время жизни/границы проверены; API и SemVer учтены.
- [ ] Подавления — с причиной/ID/сроком; CMake-цели без глобальных
  флагов.
- [ ] Команды и результаты — в `doc/ai`-отчёте.

## Ссылки

- `../../REGULATION.md` §6.2, §6.4, §6.13.
- `../../templates/CODING-STANDARD.md`,
  `../../checklists/testing.md`.
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines).
- [Google C++ Style Guide](https://google.github.io/styleguide/cppguide.html).
- [clang-tidy](https://clang.llvm.org/extra/clang-tidy/),
  [clang-format](https://clang.llvm.org/docs/ClangFormat.html).
- [AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html),
  [CMake](https://cmake.org/cmake/help/latest/).
