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
//   - ссылки на исходники строятся по git (remote origin + ветка),
//     отключаются флагом -no-source; без git вывод всё равно корректен;
//   - состав объявлений учитывает build-теги: файлы выбирает `go list`,
//     поэтому README не зависит от платформы, на которой его собрали.
//
// Запуск (в каталоге пакета, как и gomarkdoc):
//
//	godocmd -o README.md
//	godocmd -dir ./pkg/flow -repo https://github.com/example/projB -rev main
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
	"strings"
	"sync"
	"time"
)

func main() {
	cfg := config{Index: true}
	var dir, out, outdir string
	var noSource, check, all bool

	flag.StringVar(&dir, "dir", ".", "package directory")
	flag.StringVar(&out, "o", "", "output file (default: stdout)")
	flag.StringVar(&cfg.RepoURL, "repo", "", "repository URL for source links")
	flag.StringVar(&cfg.Rev, "rev", "", "branch or revision for source links")
	flag.StringVar(&cfg.Header, "header", "", "header comment (default: generated marker)")
	flag.BoolVar(&cfg.Index, "index", true, "include table of contents")
	flag.BoolVar(&noSource, "no-source", false, "do not link to source files")
	flag.BoolVar(&check, "check", false, "verify that the output is up to date")
	flag.BoolVar(&all, "all", false, "render README for every package under -dir")
	flag.StringVar(&outdir, "outdir", "build/readme", "output directory for -all")
	flag.Parse()
	cfg.SourceLinks = !noSource

	if check && out == "" && !all {
		fmt.Fprintln(os.Stderr, "godocmd: -check requires -o or -all")
		os.Exit(2)
	}
	if all {
		if err := runAll(dir, outdir, cfg, check); err != nil {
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
func runAll(root, outdir string, cfg config, check bool) error {
	start := time.Now()
	abs, err := filepath.Abs(root)
	if err != nil {
		return err
	}
	pkgs, err := listAllPackages(abs)
	if err != nil {
		return err
	}
	if len(pkgs) == 0 {
		return fmt.Errorf("no Go packages under %s", root)
	}

	// git-параметры одинаковы для всех пакетов: определяем один раз.
	base := cfg
	if base.SourceLinks {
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

			meta := &pkgMeta{Dir: p.Dir, ImportPath: p.ImportPath, Name: p.Name,
				GoFiles: p.GoFiles, CgoFiles: p.CgoFiles,
				TestGoFiles: p.TestGoFiles, XTestGoFiles: p.XTestGoFiles}
			docPkg, fset, srcs, files, err := loadPackage(meta)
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
	fmt.Fprintf(os.Stderr, "godocmd: packages=%d written=%d up-to-date=%d stale=%d errors=%d in %s\n",
		len(results), counts["written"], counts["up-to-date"], counts["stale"], counts["error"],
		time.Since(start).Round(time.Millisecond))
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

// listAllPackages перечисляет пакеты проекта через `go list ./...` и
// доописывает состав файлов через go/build (там же build-теги).
func listAllPackages(root string) ([]allPackage, error) {
	cmd := exec.Command("go", "list", "-e", "-f", "{{.Dir}}\t{{.ImportPath}}\t{{.Name}}", "./...")
	cmd.Dir = root
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	raw, err := cmd.Output()
	if err != nil {
		return nil, fmt.Errorf("go list: %v: %s", err, strings.TrimSpace(stderr.String()))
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
		bp, err := build.Default.ImportDir(dir, 0)
		if err != nil {
			continue
		}
		pkgs = append(pkgs, allPackage{
			Dir: dir, ImportPath: parts[1], Name: parts[2], Rel: rel,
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
	pkg, fset, srcs, files, err := loadPackage(meta)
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
	if cfg.SourceLinks {
		detectGit(meta.Dir, &cfg)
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
	cmd := exec.Command("go", "list", "-e", "-json", ".")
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
func loadPackage(meta *pkgMeta) (*doc.Package, *token.FileSet, map[string][]byte, map[string]*ast.File, error) {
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
	pkg, err := doc.NewFromFiles(fset, files, meta.ImportPath, doc.PreserveAST)
	if err != nil {
		return nil, nil, nil, nil, err
	}
	return pkg, fset, srcs, byName, nil
}

// detectGit дополняет конфиг данными репозитория, если их не задали
// флагами. Без git ссылки на источники просто отключаются.
func detectGit(dir string, cfg *config) {
	root, err := gitOutput(dir, "rev-parse", "--show-toplevel")
	if err != nil {
		cfg.SourceLinks = false
		return
	}
	cfg.RepoRoot = strings.TrimSpace(root)
	if cfg.RepoURL == "" {
		if remote, err := gitOutput(cfg.RepoRoot, "remote", "get-url", "origin"); err == nil {
			cfg.RepoURL = normalizeRemote(strings.TrimSpace(remote))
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
	if cfg.RepoURL == "" {
		cfg.SourceLinks = false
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
