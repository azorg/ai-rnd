В корне репозитория лежит файл CHECK.txt — результат автоматических
проверок пакета. Прочитай его инструментом read.

В CHECK.txt есть строки FAIL. Исправляй их по порядку и ВЫЗЫВАЙ
инструменты, не пиши текст вместо действий:

1. read task/TASK.md — требования задачи.
2. write go.mod (если пуст/нет):
   module logscale <пустая строка> go 1.22
3. write logscale.go — реализация Encode/Decode по task/TASK.md.
4. write logscale_test.go — тесты требований.
5. bash: go test ./... и go vet ./...; при ошибках исправляй write.
6. bash: git add -A && git commit -m "fix".

Повтори шаги 3–5, если CHECK.txt снова показывает FAIL.
В конце ответь: DONE.
