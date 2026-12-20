---
name: lang-rust
description: 'Практики Rust: rustfmt, clippy, API guidelines, audit/deny, miri; при правке .rs.'
---

# Rust: лучшие практики

## Когда

Любая правка `.rs`, изменение публичного API, `unsafe`/FFI, зависимостей
или feature-флагов; разбор ревью и CI; подготовка выпуска крейта.

## Предусловия

- Прочитаны SPEC/AGENTS проекта; версия toolchain (`rust-toolchain.toml`),
  редакция (`edition`) и MSRV зафиксированы в репозитории.
- Инструменты: `rustfmt`, `clippy`, `cargo` (с lockfile), `cargo audit`,
  `cargo deny`, опционально `cargo miri`/`cargo fuzz`; доступ к
  крейтам/офлайн-кэш — по `TOOLS.md`.

## Порядок

1. Зафиксировать цель и контракт в SPEC/тесте; дифф минимальный, без
   попутного реформата и обновления зависимостей.
2. Формат: `cargo fmt --all -- --check` (конфиг `rustfmt.toml` в
   репозитории), отдельно от смысловой правки.
3. Линт: `cargo clippy --all-targets --all-features -- -D warnings`;
   предупреждения компилятора не подавлять; `allow` — только точечно с
   причиной/ID/сроком. Для нового кода допустимы `pedantic`/`nursery`
   по решению проекта, без роста по всему дереву.
4. Тесты: `cargo test --all-targets` и doctests; негативы/границы;
   для парсеров/протоколов — `proptest`/`cargo fuzz` в ночном гейте;
   feature-матрица (`--no-default-features`, `--all-features`) — в CI.
5. Безопасность и зависимости: `cargo audit` (RustSec) и
   `cargo deny check` (advisories/bans/licenses/sources); lockfile
   приложения коммитится; новая находка — диспозиция, не `SKIP`.
6. `unsafe`/FFI: без `unsafe` по умолчанию (`#![forbid(unsafe_code)]`
   где возможно); каждый блок — комментарий `// SAFETY:` с
   инвариантами; тесты + `cargo miri test` для неопределённого
   поведения; FFI-границы с явными типами и `catch_unwind` при
   необходимости.
7. Сборка/выпуск: `cargo build --locked --release`; SemVer и публичный
   API проверяются по API Guidelines; `cargo doc --no-deps` без
   предупреждений; записать команды/версии/результат в отчёт `doc/ai`.

## Правила

- Владение и заимствование: параметры — `&str`/`&[T]`/`&T`, возврат —
  owned при необходимости; `Cow` только при реальной выгоде; `clone()`
  обосновать (не «чтобы компилятор принял»); `Rc`/`Arc` и
  `Mutex`/`RwLock` — осознанно, без вложенных блокировок; в async не
  держать `MutexGuard` через `.await`.
- Ошибки: `Result<T, E>`, в библиотеке без `panic!`/`unwrap()`/`expect()`
  (кроме инвариантов, доказанных типом/конструкцией и с комментарием);
  `?` и преобразования `From`/`TryFrom`; библиотека — `thiserror` или
  свой тип с `std::error::Error`, приложение — `anyhow`/контекст;
  сообщения ошибок информативны, без секретов.
- Типы и API: newtype для ID/единиц, `NonZero*`, enum вместо
  bool-флагов, исчерпывающий `match`; `Default`/`FromStr`/`Display`
  там, где ожидаемо; публичные типы — `#[non_exhaustive]` при
  расширении; документирующие комментарии `///` с примерами, которые
  компилируются как doctests; `#[must_use]` на значимых результатах.
- Идиомы: итераторы и комбинаторы вместо ручных индексов, где это
  яснее; `if let`/`let ... else`; `pub(crate)` вместо лишнего `pub`;
  минимальные модули и зависимости; `const`/`const fn` вместо
  магии; форматирование `format!("{x}")`.
- Память и производительность: избегать лишних аллокаций и копий;
  `with_capacity`, срезы, `bytes::Bytes`/`SmallVec` только по профилю
  замера; бенчмарки (`criterion`) для горячих путей; `#[inline]`
  только по замеру.
- Конкурентность: каналы/`Arc`+`Mutex` по задаче, `Send + Sync`
  осознанно, нет `spawn` без владельца/отмены, `tokio::select!` с
  отменой, тесты под нагрузкой; `std::thread::scope` где уместно.
- Безопасность: `cargo audit`/`cargo deny`; секреты не логируются,
  для ключевого материала — `zeroize` и осторожные сравнения;
  зависимости минимизированы, лицензии проверены.

## Нештатные случаи

- FAIL clippy/test/audit: исправить код; ложное срабатывание — точечный
  `#[allow(...)]` с причиной/ID/сроком; новый дефект — `bugs/NNNN` +
  регресс-тест.
- SKIP: допустим только при обязательном прогоне в CI; записать
  причину, версию инструмента и срок; `unsafe` без miri/теста —
  BLOCKED до проверки.

## Запреты

- `unwrap()`/`expect()`/`panic!` в библиотечном коде без доказанного
  инварианта; `unsafe` без `// SAFETY:` и теста.
- Подавление lint/предупреждений без причины/ID/срока; `-A warnings`
  и аналоги; `#[allow(clippy::all)]`.
- Обновление зависимостей внутри смысловой правки; секреты в
  `Debug`-выводе/логах; массовый рефакторинг «заодно».
- Ручной PASS вместо прогона команд.

## DoD

- [ ] `cargo fmt --check` и `cargo clippy ... -D warnings` — чисто.
- [ ] `cargo test --all-targets` + doctests зелёные; негативы покрыты.
- [ ] `cargo audit` и `cargo deny check` — чисто или с диспозицией.
- [ ] `unsafe` отсутствует или обоснован `SAFETY` + miri/тест.
- [ ] Публичный API документирован; SemVer/feature-матрица учтены.
- [ ] Команды, версии и результаты — в `doc/ai`-отчёте.

## Ссылки

- `../test-automation/SKILL.md`, `../security-review/SKILL.md`.
- `../../REGULATION.md` §6.2, §6.4, §6.13.
- [The Rust Book](https://doc.rust-lang.org/book/),
  [API Guidelines](https://rust-lang.github.io/api-guidelines/).
- [Clippy](https://doc.rust-lang.org/clippy/),
  [rustfmt](https://doc.rust-lang.org/rustfmt/).
- [RustSec](https://github.com/rustsec/rustsec),
  [Miri](https://github.com/rust-lang/miri),
  [cargo-deny](https://github.com/EmbarkStudios/cargo-deny).
