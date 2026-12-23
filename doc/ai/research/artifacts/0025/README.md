# Артефакты исследования 0025 — внешний security-audit-skill

| Поле | Значение |
|---|---|
| Файл | `README.md` |
| Дата | 2026-12-23 |
| Статус | ВЫПОЛНЕНО (исследование) |
| Основание | research 0025 |

## 1. Назначение

Фиксация проверенных характеристик внешнего репозитория
`cloudflare/security-audit-skill` и вариантов его раздельного
подключения к подконтрольным проектам без обязательного Node.js в
ядре `ai-rnd`.

## 2. Состав

| Файл | Что содержит |
|---|---|
| `upstream-summary.tsv` | источник, коммит, лицензия, размер, режимы, стоимость, ограничения |
| `option-tracks.tsv` | три контура: ядро, проектная опция, передача знаний |

## 3. Методика

1. Репозиторий клонирован во временный каталог вне рабочего дерева
   `ai-rnd`; зафиксированы HEAD, дата коммита, лицензия.
2. Подсчитаны файлы, размер `skills/security-audit`, число тестов,
   строки и байты `SKILL.md`.
3. Изучены `README.md`, `SKILL.md`, `UNIT-REVIEW.md`, `DIFF-REVIEW.md`,
   `THREAT-MODEL.md`, `containers/README.md`, `LICENSE`, `SECURITY.md`
   и места сетевых обращений в скриптах.
4. Сопоставление с `REGULATION.md` §7.11, §7.13, §6.9, §7.7 и с
   текущими скилами `security-audit`, `security-review` выполнено по
   текстам; реализация не запускалась.

## 4. Воспроизведение

```bash
git clone --depth 1 https://github.com/cloudflare/security-audit-skill.git /tmp/security-audit-skill
cd /tmp/security-audit-skill
git rev-parse HEAD
git log -1 --format='%cI %s'
find skills/security-audit -type f | wc -l
du -sh skills/security-audit
wc -l -c skills/security-audit/SKILL.md
find skills/security-audit -name '*.test.cjs' | wc -l
```

## 5. Ограничения

1. Node.js 18+ в текущей среде отсутствует: 19 тестовых файлов
   upstream не запускались; выводы сделаны по исходникам и README.
2. Характеристики upstream зафиксированы на коммите
   `ff8913ca900023b4b50b7d0db54fb9c321d7d29f` (2026-12-17); при
   обновлении upstream их нужно перепроверить.
3. Это исследование и план; установка в проекты, изменение общих
   скилов и гейтов не выполнялись.
