# Детерминированные проверки задач eval

Каталог `eval/checks/<ID>/` — исполняемые проверки для задач
(закрывают хвост N-T001-10: скрытые проверки не должны зависеть
от LLM-генерации). Проверка работает на КОПИИ workspace, оригинал
не изменяет; вывод — строки `F-XX PASS|FAIL <факт>` и итог.

## T000-logscale

`eval/checks/T000-logscale/check.py <workspace>` — Go-модуль
`logscale`, API `Encode(int) uint8`, `Decode(uint8) int`.
Автоматизированы: F-01 (сборка/vet/test/API), F-09 (FP в телах
Encode/Decode), F-10 (зависимости/импорты), F-02..F-08
(исчерпывающие инварианты), F-14/F-15 (пороги точности).
Не автоматизированы (в LLM-eval): F-11..F-13, F-16.

```sh
python3 eval/checks/T000-logscale/check.py <workspace>
python3 eval/checks/T000-logscale/check.py <workspace> --json
```

Валидено: эталон (`eval/etalons/T000-logscale`) — PASS;
решение deepseek one-prompt — PASS; решение qwen3:1.7b — FAIL.

## Интеграция с eval_pilot

Если для задачи есть `eval/checks/<ID>/check.py`, харнесс
запускает его перед этапами `impl`/`fix` и после них, пишет
вывод в `logs/check-<n>.txt` и `workspace/CHECK.txt` (доступен
модели в fix-профилях).
