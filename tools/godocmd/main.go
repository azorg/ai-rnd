// File: "main.go"

// godocmd — генератор README.md для Go-пакета из doc-комментариев.
//
// Заменяет сторонний gomarkdoc и делает только то, что нужно нашим
// проектам:
//
//   - только стандартная библиотека (go/doc, go/ast, go/doc/comment) —
//     ни одного внешнего модуля, тулчейн проекта не расширяется;
//   - doc-комментарии рендерятся штатным разбором Go: заголовки `# ...`
//     становятся заголовками, списки — списками, код — ```-фенсом;
//     лишнего экранирования (`\-`, `\(`) в тексте нет;
//   - doc-ссылки [Foo] ведут на локальные якоря README, внешние — на
//     pkg.go.dev;
//   - режим ссылок на исходники (-links) выбирается: relative (по
//     умолчанию: путь от README, без хостинга и владельца, работает для
//     репозитория без remote), file (file:// абсолютный путь), remote
//     (https выбранного git-remote, -remote NAME), none (без ссылок);
//   - состав объявлений учитывает build-теги: файлы выбирает `go list`,
//     поэтому README не зависит от платформы, на которой его собрали;
//     пакет, видимый только под тегом (`-tags`), поддерживается флагом
//     -tags глобально или строкой `-tags=...` в godocmd.conf.
//
// Запуск (в каталоге пакета, как и gomarkdoc):
//
//	godocmd -o README.md                     # относительные ссылки
//	godocmd -o README.md -links file         # file:// (локальная копия)
//	godocmd -o README.md -links remote -remote origin
//	godocmd -o README.md -no-source          # без ссылок
//	godocmd -o README.md -tags p11_cgo       # пакет под build-тегом
//
// Параллельный режим (рядом с gomarkdoc, ничего не перезаписывая):
//
//	godocmd -all -outdir build/readme          # README всех пакетов проекта
//	godocmd -all -outdir build/readme -check   # гейт: вывод не устарел
//
// В Makefile пакета:
//
//	README.md: *.go
//		$(GODOCMD) -o README.md
package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"go/ast"
	"go/build"
	"go/doc"
	"go/parser"
	"go/token"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sort"
	"strings"
	"sync"
	"time"
)

func main() {
	cfg := config{Index: true}
	var dir, out, outdir, configPath, tags string
	var noSource, check, all, unexported, onlyExisting bool

	flag.StringVar(&dir, "dir", ".", "package directory")
	flag.StringVar(&out, "o", "", "output file (default: stdout)")
	flag.StringVar(&cfg.RepoURL, "repo", "", "repository URL for source links")
	flag.StringVar(&cfg.Rev, "rev", "", "branch or revision for source links")
	flag.StringVar(&cfg.Header, "header", "", "header comment (default: generated marker)")
	flag.BoolVar(&cfg.Index, "index", true, "include table of contents")
	flag.BoolVar(&noSource, "no-source", false, "do not link to source files (same as -links none)")
	flag.StringVar(&cfg.Links, "links", "relative", "source links: relative|file|remote|none")
	flag.StringVar(&cfg.Remote, "remote", "origin", "git remote name for -links remote")
	flag.BoolVar(&check, "check", false, "verify that the output is up to date")
	flag.BoolVar(&all, "all", false, "render README for every package under -dir")
	flag.BoolVar(&unexported, "u", false, "include unexported symbols and fields")
	flag.BoolVar(&onlyExisting, "only-existing", false, "with -all: skip packages without README")
	flag.StringVar(&outdir, "outdir", "build/readme", "output directory for -all")
	flag.StringVar(&configPath, "config", "", "per-package flags for -all (default: godocmd.conf)")
	flag.StringVar(&tags, "tags", "", "build tags for package selection (comma-separated)")
	flag.Parse()
	buildTags = splitTags(tags)
	if len(buildTags) > 0 {
		// go/build: состав файлов пакета с тегами (см. packageMeta).
		build.Default.BuildTags = buildTags
	}
	if noSource {
		cfg.Links = "none"
	}
	if cfg.Remote == "" {
		cfg.Remote = "origin"
	}

	if check && out == "" && !all {
		fmt.Fprintln(os.Stderr, "godocmd: -check requires -o or -all")
		os.Exit(2)
	}
	cfg.Unexported = unexported
	cfg.OnlyExisting = onlyExisting
	if all {
		opts, globals, err := loadConfig(dir, configPath)
		if err != nil {
			fmt.Fprintln(os.Stderr, "godocmd:", err)
			os.Exit(1)
		}
		set := map[string]bool{}
		flag.Visit(func(f *flag.Flag) { set[f.Name] = true })
		if !set["links"] && globals.Links != "" {
			cfg.Links = globals.Links
		}
		if !set["remote"] && globals.Remote != "" {
			cfg.Remote = globals.Remote
		}
		if !set["rev"] && globals.Rev != "" {
			cfg.Rev = globals.Rev
		}
		if err := runAll(dir, outdir, cfg, check, opts); err != nil {
			fmt.Fprintln(os.Stderr, "godocmd:", err)
			os.Exit(1)
		}
		return
	}
	if err := run(dir, out, cfg, check); err != nil {
		fmt.Fprintln(os.Stderr, "godocmd:", err)
		os.Exit(1)
	}
}

// runAll рендерит README для всех пакетов проекта: один `go list`, затем
// параллельная сборка по каталогам. Файлы пишутся в outdir с сохранением
// структуры каталогов пакета; в режиме -check сравниваются с записанными.
// Рабочая копия не меняется — это параллельный режим рядом с gomarkdoc.
func runAll(root, outdir string, cfg config, check bool, opts map[string]pkgOptions) error {
	start := time.Now()
	abs, err := filepath.Abs(root)
	if err != nil {
		return err
	}
	pkgs, err := listAllPackages(abs, opts)
	if err != nil {
		return err
	}
	if len(pkgs) == 0 {
		return fmt.Errorf("no Go packages under %s", root)
	}

	if err := resolveLinks(&cfg); err != nil {
		return err
	}
	// Git-параметры одинаковы для всех пакетов: определяем один раз.
	base := cfg
	if base.Links == "remote" {
		detectGit(abs, &base)
	}

	type result struct {
		importPath string
		out        string
		status     string // written | up-to-date | stale | error
		err        error
	}
	results := make([]result, len(pkgs))
	sem := make(chan struct{}, runtime.GOMAXPROCS(0))
	var wg sync.WaitGroup
	for i, p := range pkgs {
		wg.Add(1)
		go func(i int, p allPackage) {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()

			c := base
			c.ImportPath = p.ImportPath
			c.Name = p.Name
			c.BaseDir = p.Dir
			if o := pkgOption(opts, filepath.ToSlash(p.Rel)); o.Skip {
				results[i].status = "skipped"
				return
			} else if o.Unexported {
				c.Unexported = true
			}
			if c.Name == "main" && p.Rel != "." {
				c.Name = filepath.Base(p.Rel)
			}
			rel := p.Rel
			if rel == "" {
				rel = "."
			}
			out := filepath.Join(outdir, rel, "README.md")
			if rel == "." {
				out = filepath.Join(outdir, "README.md")
			}
			res := result{importPath: p.ImportPath, out: out}
			results[i] = res
			if c.OnlyExisting {
				if _, err := os.Stat(out); err != nil {
					results[i].status = "skipped"
					return
				}
			}

			meta := &pkgMeta{Dir: p.Dir, ImportPath: p.ImportPath, Name: p.Name,
				GoFiles: p.GoFiles, CgoFiles: p.CgoFiles,
				TestGoFiles: p.TestGoFiles, XTestGoFiles: p.XTestGoFiles}
			docPkg, fset, srcs, files, err := loadPackage(meta, c)
			if err != nil {
				results[i].status, results[i].err = "error", err
				return
			}
			data, err := render(docPkg, fset, srcs, files, c)
			if err != nil {
				results[i].status, results[i].err = "error", err
				return
			}
			old, readErr := os.ReadFile(out)
			if check {
				switch {
				case readErr != nil:
					results[i].status = "stale"
				case !bytes.Equal(old, data):
					results[i].status = "stale"
				default:
					results[i].status = "up-to-date"
				}
				return
			}
			if readErr == nil && bytes.Equal(old, data) {
				results[i].status = "up-to-date"
				return
			}
			if err := os.MkdirAll(filepath.Dir(out), 0o755); err != nil {
				results[i].status, results[i].err = "error", err
				return
			}
			if err := os.WriteFile(out, data, 0o644); err != nil {
				results[i].status, results[i].err = "error", err
				return
			}
			results[i].status = "written"
		}(i, p)
	}
	wg.Wait()

	var counts = map[string]int{}
	var failed []string
	for _, r := range results {
		counts[r.status]++
		if r.err != nil {
			failed = append(failed, fmt.Sprintf("%s: %v", r.importPath, r.err))
		}
	}
	fmt.Fprintf(os.Stderr, "godocmd: packages=%d written=%d up-to-date=%d stale=%d skipped=%d errors=%d in %s\n",
		len(results), counts["written"], counts["up-to-date"], counts["stale"], counts["skipped"],
		counts["error"], time.Since(start).Round(time.Millisecond))
	if check && (counts["stale"] > 0 || counts["error"] > 0) {
		for _, r := range results {
			if r.status == "stale" {
				fmt.Fprintf(os.Stderr, "godocmd: out of date: %s (%s)\n", r.importPath, r.out)
			}
		}
		return fmt.Errorf("%d package(s) out of date", counts["stale"])
	}
	if len(failed) > 0 {
		return fmt.Errorf("errors:\n%s", strings.Join(failed, "\n"))
	}
	return nil
}

// allPackage — пакет проекта для режима -all.
type allPackage struct {
	Dir, ImportPath, Name, Rel string
	GoFiles, CgoFiles          []string
	TestGoFiles, XTestGoFiles  []string
}

// pkgOptions — пакетные настройки генератора для режима -all.
type pkgOptions struct {
	Unexported bool     // документировать неэкспортируемые объявления
	Skip       bool     // не генерировать README для пакета
	Tags       []string // build-теги, под которыми виден пакет
}

// buildTags — теги сборки из флага -tags (общие для всех пакетов).
var buildTags []string

// splitTags разбирает список тегов вида "a,b".
func splitTags(s string) []string {
	var out []string
	for _, t := range strings.Split(s, ",") {
		if t = strings.TrimSpace(t); t != "" {
			out = append(out, t)
		}
	}
	return out
}

// pkgOption возвращает флаги пакета по его пути от корня. Кроме точного
// совпадения поддерживается шаблон `<каталог>/**` — он охватывает
// подкаталоги (форки, архив, примеры): «forked/** : skip».
func pkgOption(opts map[string]pkgOptions, rel string) pkgOptions {
	if o, ok := opts[rel]; ok {
		return o
	}
	for k, o := range opts {
		if prefix, ok := strings.CutSuffix(k, "**"); ok && strings.HasPrefix(rel, prefix) {
			return o
		}
	}
	return pkgOptions{}
}

// loadConfig читает файл пакетных флагов (по умолчанию godocmd.conf в
// корне проекта). Формат: «путь/пакета: -u» (путь «.» — корневой пакет,
// «каталог/**» — каталог с подкаталогами); флаг skip исключает пакет.
// Комментарии — «#».
func loadConfig(root, path string) (map[string]pkgOptions, config, error) {
	opts := make(map[string]pkgOptions)
	var globals config
	if path == "" {
		path = filepath.Join(root, "godocmd.conf")
		if _, err := os.Stat(path); err != nil {
			return opts, globals, nil
		}
	}
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, globals, err
	}
	for no, line := range strings.Split(string(data), "\n") {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		if strings.HasPrefix(line, "@") {
			key, val, ok := strings.Cut(strings.TrimPrefix(line, "@"), " ")
			if !ok {
				return nil, globals, fmt.Errorf("godocmd.conf:%d: want \"@key value\"", no+1)
			}
			val = strings.TrimSpace(val)
			switch key {
			case "links":
				globals.Links = val
			case "remote":
				globals.Remote = val
			case "rev":
				globals.Rev = val
			default:
				return nil, globals, fmt.Errorf("godocmd.conf:%d: unknown key @%s", no+1, key)
			}
			continue
		}
		rel, flags, ok := strings.Cut(line, ":")
		if !ok {
			return nil, globals, fmt.Errorf("godocmd.conf:%d: want \"path: flags\"", no+1)
		}
		rel = strings.TrimSpace(rel)
		if rel == "" {
			return nil, globals, fmt.Errorf("godocmd.conf:%d: empty package path", no+1)
		}
		var po pkgOptions
		for _, f := range strings.Fields(flags) {
			switch {
			case f == "-u":
				po.Unexported = true
			case f == "skip":
				po.Skip = true
			case strings.HasPrefix(f, "-tags="):
				po.Tags = splitTags(strings.TrimPrefix(f, "-tags="))
				if len(po.Tags) == 0 {
					return nil, globals, fmt.Errorf("godocmd.conf:%d: empty -tags", no+1)
				}
			default:
				return nil, globals, fmt.Errorf("godocmd.conf:%d: unknown flag %q", no+1, f)
			}
		}
		opts[rel] = po
	}
	return opts, globals, nil
}

// listAllPackages перечисляет пакеты проекта через `go list ./...` и
// доописывает состав файлов через go/build (там же build-теги).
// Пакеты, видимые только под build-тегами (все файлы под тегом), в
// `go list ./...` без тегов не попадают: для них godocmd.conf задаёт
// `-tags=...`, и они добираются отдельным `go list -tags`.
func listAllPackages(root string, opts map[string]pkgOptions) ([]allPackage, error) {
	pkgs, err := listPackagesIn(root, "./...", buildTags)
	if err != nil {
		return nil, err
	}
	seen := make(map[string]bool, len(pkgs))
	for _, p := range pkgs {
		seen[p.Rel] = true
	}
	var rels []string
	for rel, o := range opts {
		if len(o.Tags) > 0 && !o.Skip && !seen[filepath.ToSlash(rel)] {
			rels = append(rels, rel)
		}
	}
	sort.Strings(rels)
	for _, rel := range rels {
		more, err := listPackagesIn(root, "./"+filepath.ToSlash(rel), pkgOption(opts, filepath.ToSlash(rel)).Tags)
		if err != nil {
			return nil, err
		}
		for _, p := range more {
			if !seen[p.Rel] {
				seen[p.Rel] = true
				pkgs = append(pkgs, p)
			}
		}
	}
	return pkgs, nil
}

// listPackagesIn — `go list` по шаблону pattern в каталоге root; файлы
// пакета берёт go/build с заданными build-тегами.
func listPackagesIn(root, pattern string, tags []string) ([]allPackage, error) {
	args := []string{"list", "-e", "-f", "{{.Dir}}\t{{.ImportPath}}\t{{.Name}}"}
	if len(tags) > 0 {
		args = append(args, "-tags", strings.Join(tags, ","))
	}
	cmd := exec.Command("go", append(args, pattern)...)
	cmd.Dir = root
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	raw, err := cmd.Output()
	if err != nil {
		return nil, fmt.Errorf("go list: %v: %s", err, strings.TrimSpace(stderr.String()))
	}
	ctx := build.Default
	if len(tags) > 0 {
		ctx.BuildTags = tags
	}
	var pkgs []allPackage
	for _, line := range strings.Split(string(raw), "\n") {
		line = strings.TrimSpace(line)
		if line == "" {
			continue
		}
		parts := strings.Split(line, "\t")
		if len(parts) != 3 || parts[2] == "" {
			continue
		}
		dir := parts[0]
		rel, err := filepath.Rel(root, dir)
		if err != nil {
			continue
		}
		bp, err := ctx.ImportDir(dir, 0)
		if err != nil {
			continue
		}
		pkgs = append(pkgs, allPackage{
			Dir: dir, ImportPath: parts[1], Name: parts[2], Rel: filepath.ToSlash(rel),
			GoFiles: bp.GoFiles, CgoFiles: bp.CgoFiles,
			TestGoFiles: bp.TestGoFiles, XTestGoFiles: bp.XTestGoFiles,
		})
	}
	return pkgs, nil
}

// run — полный цикл: найти пакет, разобрать, отрендерить, записать.
func run(dir, out string, cfg config, check bool) error {
	meta, err := packageMeta(dir)
	if err != nil {
		return err
	}
	pkg, fset, srcs, files, err := loadPackage(meta, cfg)
	if err != nil {
		return err
	}
	cfg.ImportPath = meta.ImportPath
	if cfg.Name == "" {
		cfg.Name = meta.Name
		if meta.Name == "main" {
			// У пакета main нет осмысленного имени: заголовок README
			// берём из каталога (иначе в каждом cmd-README был бы «main»).
			cfg.Name = filepath.Base(meta.Dir)
		}
	}
	cfg.BaseDir = meta.Dir
	if err := resolveLinks(&cfg); err != nil {
		return err
	}
	if cfg.Links == "remote" {
		detectGit(meta.Dir, &cfg)
		if cfg.RepoURL == "" {
			return fmt.Errorf("no usable git remote %q for -links remote (use -repo or -links relative|file|none)", cfg.Remote)
		}
	}
	data, err := render(pkg, fset, srcs, files, cfg)
	if err != nil {
		return err
	}
	if out == "" || out == "-" {
		_, err = os.Stdout.Write(data)
		return err
	}
	if check {
		// Режим проверки для гейта: README.md должен совпадать с кодом.
		// Без него «сгенерированное» быстро расходится с doc-комментариями.
		old, err := os.ReadFile(out)
		if err != nil {
			return fmt.Errorf("check %s: %v", out, err)
		}
		if !bytes.Equal(old, data) {
			return fmt.Errorf("check %s: out of date (run with -o %s)", out, out)
		}
		return nil
	}
	return os.WriteFile(out, data, 0o644)
}

// pkgMeta — нужные поля `go list -json`.
type pkgMeta struct {
	Dir          string
	ImportPath   string
	Name         string
	GoFiles      []string
	CgoFiles     []string
	TestGoFiles  []string
	XTestGoFiles []string
	Error        *struct{ Err string }
}

// packageMeta описывает пакет. Основной путь — go/build: он применяет
// build-теги текущей платформы и не запускает внешних процессов
// (в отличие от `go list`, который тратит на каждый пакет ~0.1 с).
// `go list` остаётся запасным путём для случаев, которые go/build
// не разбирает (ошибки раскладки, пакет из нескольких каталогов).
func packageMeta(dir string) (*pkgMeta, error) {
	abs, err := filepath.Abs(dir)
	if err != nil {
		return nil, err
	}
	bp, err := build.Default.ImportDir(abs, 0)
	if err == nil && bp.Name != "" {
		meta := &pkgMeta{
			Dir:          bp.Dir,
			ImportPath:   moduleImportPath(bp.Dir),
			Name:         bp.Name,
			GoFiles:      bp.GoFiles,
			CgoFiles:     bp.CgoFiles,
			TestGoFiles:  bp.TestGoFiles,
			XTestGoFiles: bp.XTestGoFiles,
		}
		if meta.ImportPath == "" {
			meta.ImportPath = bp.ImportPath
		}
		if meta.ImportPath == "" || meta.ImportPath == "." {
			return nil, fmt.Errorf("cannot determine import path for %s", dir)
		}
		return meta, nil
	}
	return listPackage(dir)
}

// moduleImportPath вычисляет путь импорта по ближайшему go.mod:
// путь модуля + путь каталога относительно его корня.
func moduleImportPath(dir string) string {
	abs, err := filepath.Abs(dir)
	if err != nil {
		return ""
	}
	for cur := abs; ; cur = filepath.Dir(cur) {
		data, err := os.ReadFile(filepath.Join(cur, "go.mod"))
		if err == nil {
			module := ""
			for _, line := range strings.Split(string(data), "\n") {
				line = strings.TrimSpace(line)
				if strings.HasPrefix(line, "module ") {
					module = strings.TrimSpace(strings.TrimPrefix(line, "module "))
					break
				}
			}
			if module == "" {
				return ""
			}
			rel, err := filepath.Rel(cur, abs)
			if err != nil || rel == "." {
				return module
			}
			return module + "/" + filepath.ToSlash(rel)
		}
		if filepath.Dir(cur) == cur {
			return ""
		}
	}
}

// listPackage описывает пакет через `go list` (запасной путь).
func listPackage(dir string) (*pkgMeta, error) {
	args := []string{"list", "-e"}
	if len(buildTags) > 0 {
		args = append(args, "-tags", strings.Join(buildTags, ","))
	}
	cmd := exec.Command("go", append(args, "-json", ".")...)
	cmd.Dir = dir
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	raw, err := cmd.Output()
	if err != nil {
		return nil, fmt.Errorf("go list: %v: %s", err, strings.TrimSpace(stderr.String()))
	}
	var meta pkgMeta
	if err := json.NewDecoder(bytes.NewReader(raw)).Decode(&meta); err != nil {
		return nil, fmt.Errorf("go list output: %v", err)
	}
	if meta.Name == "" {
		if meta.Error != nil && meta.Error.Err != "" {
			return nil, fmt.Errorf("no package in %s: %s", dir, meta.Error.Err)
		}
		return nil, fmt.Errorf("no Go package in %s", dir)
	}
	return &meta, nil
}

// loadPackage разбирает файлы пакета и собирает документацию go/doc.
func loadPackage(meta *pkgMeta, cfg config) (*doc.Package, *token.FileSet, map[string][]byte, map[string]*ast.File, error) {
	fset := token.NewFileSet()
	srcs := make(map[string][]byte)
	byName := make(map[string]*ast.File)
	var files []*ast.File

	// Тестовые файлы нужны только для примеров (doc.Examples):
	// go/doc берёт из _test.go только Example*-функции.
	names := append([]string{}, meta.GoFiles...)
	names = append(names, meta.CgoFiles...)
	names = append(names, meta.TestGoFiles...)
	names = append(names, meta.XTestGoFiles...)
	for _, name := range names {
		path := filepath.Join(meta.Dir, name)
		src, err := os.ReadFile(path)
		if err != nil {
			return nil, nil, nil, nil, err
		}
		file, err := parser.ParseFile(fset, path, src, parser.ParseComments|parser.SkipObjectResolution)
		if err != nil {
			return nil, nil, nil, nil, err
		}
		srcs[path] = src
		byName[path] = file
		files = append(files, file)
	}
	mode := doc.PreserveAST
	if cfg.Unexported {
		mode |= doc.AllDecls
	}
	pkg, err := doc.NewFromFiles(fset, files, meta.ImportPath, mode)
	if err != nil {
		return nil, nil, nil, nil, err
	}
	return pkg, fset, srcs, byName, nil
}

// resolveLinks проверяет режим ссылок: по умолчанию relative (обезличенно,
// без хостинга); remote требует репозиторий, остальным git не нужен.
func resolveLinks(cfg *config) error {
	if cfg.Links == "" {
		if cfg.RepoURL != "" {
			cfg.Links = "remote"
		} else {
			cfg.Links = "relative"
		}
	}
	switch cfg.Links {
	case "relative", "file", "remote", "none":
		return nil
	}
	return fmt.Errorf("unknown -links %q (want relative|file|remote|none)", cfg.Links)
}

// detectGit дополняет конфиг данными репозитория для режима remote:
// адрес берётся из выбранного git-remote (по умолчанию origin).
func detectGit(dir string, cfg *config) {
	root, err := gitOutput(dir, "rev-parse", "--show-toplevel")
	if err != nil {
		return
	}
	cfg.RepoRoot = strings.TrimSpace(root)
	if cfg.RepoURL == "" {
		remote := cfg.Remote
		if remote == "" {
			remote = "origin"
		}
		if u, err := gitOutput(cfg.RepoRoot, "remote", "get-url", remote); err == nil {
			cfg.RepoURL = normalizeRemote(strings.TrimSpace(u))
		}
	}
	if cfg.Rev == "" {
		if rev, err := gitOutput(cfg.RepoRoot, "rev-parse", "--abbrev-ref", "HEAD"); err == nil {
			cfg.Rev = strings.TrimSpace(rev)
		}
	}
	if cfg.Rev == "" || cfg.Rev == "HEAD" {
		cfg.Rev = "main"
	}
}

// gitOutput выполняет git в каталоге и возвращает stdout.
func gitOutput(dir string, args ...string) (string, error) {
	cmd := exec.Command("git", append([]string{"-C", dir}, args...)...)
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	raw, err := cmd.Output()
	if err != nil {
		return "", fmt.Errorf("git %s: %v: %s", strings.Join(args, " "), err,
			strings.TrimSpace(stderr.String()))
	}
	return string(raw), nil
}

// normalizeRemote приводит git-remote к виду https://host/owner/repo
// без суффикса .git: поддерживаются ssh и https формы.
func normalizeRemote(remote string) string {
	remote = strings.TrimSuffix(strings.TrimSpace(remote), ".git")
	switch {
	case strings.HasPrefix(remote, "git@"):
		// git@github.com:owner/repo → https://github.com/owner/repo
		rest := strings.TrimPrefix(remote, "git@")
		host, path, ok := strings.Cut(rest, ":")
		if !ok {
			return ""
		}
		return "https://" + host + "/" + path
	case strings.HasPrefix(remote, "ssh://"):
		// ssh://git@host/owner/repo → https://host/owner/repo
		rest := strings.TrimPrefix(remote, "ssh://")
		rest = strings.TrimPrefix(rest, "git@")
		host, path, ok := strings.Cut(rest, "/")
		if !ok {
			return ""
		}
		return "https://" + host + "/" + path
	case strings.HasPrefix(remote, "http://"), strings.HasPrefix(remote, "https://"):
		return remote
	}
	return ""
}

// EOF: "main.go"
