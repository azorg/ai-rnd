godocmd — генератор README.md для Go-пакета из doc-комментариев.

Заменяет сторонний gomarkdoc и делает только то, что нужно нашим проектам:

  - только стандартная библиотека (go/doc, go/ast, go/doc/comment) — ни одного
    внешнего модуля, тулчейн проекта не расширяется;
  - doc-комментарии рендерятся штатным разбором Go: заголовки `# ...` становятся
    заголовками, списки — списками, код — ```-фенсом; лишнего экранирования
    (`\-`, `\(`) в тексте нет;
  - doc-ссылки [Foo] ведут на локальные якоря README, внешние — на pkg.go.dev;
  - режим ссылок на исходники (-links) выбирается: relative (по умолчанию: путь
    от README, без хостинга и владельца, работает для репозитория без remote),
    file (file:// абсолютный путь), remote (https выбранного git-remote, -remote
    NAME), none (без ссылок);
  - состав объявлений учитывает build-теги: файлы выбирает `go list`,
    поэтому README не зависит от платформы, на которой его собрали; пакет,
    видимый только под тегом (`-tags`), поддерживается флагом -tags глобально
    или строкой `-tags=...` в godocmd.conf.

Запуск (в каталоге пакета, как и gomarkdoc):

    godocmd -o README.md                     # относительные ссылки
    godocmd -o README.md -links file         # file:// (локальная копия)
    godocmd -o README.md -links remote -remote origin
    godocmd -o README.md -no-source          # без ссылок
    godocmd -o README.md -tags p11_cgo       # пакет под build-тегом

Параллельный режим (рядом с gomarkdoc, ничего не перезаписывая):

    godocmd -all -outdir build/readme          # README всех пакетов проекта
    godocmd -all -outdir build/readme -check   # гейт: вывод не устарел

В Makefile пакета:

    README.md: *.go
    	$(GODOCMD) -o README.md
