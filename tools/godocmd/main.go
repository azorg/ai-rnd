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
	"strings"
)

func main() {
	cfg := config{Index: true}
	var dir, out string
	var noSource, check bool

	flag.StringVar(&dir, "dir", ".", "package directory")
	flag.StringVar(&out, "o", "", "output file (default: stdout)")
	flag.StringVar(&cfg.RepoURL, "repo", "", "repository URL for source links")
	flag.StringVar(&cfg.Rev, "rev", "", "branch or revision for source links")
	flag.StringVar(&cfg.Header, "header", "", "header comment (default: generated marker)")
	flag.BoolVar(&cfg.Index, "index", true, "include table of contents")
	flag.BoolVar(&noSource, "no-source", false, "do not link to source files")
	flag.BoolVar(&check, "check", false, "verify that the output file is up to date")
	flag.Parse()
	cfg.SourceLinks = !noSource

	if check && out == "" {
		fmt.Fprintln(os.Stderr, "godocmd: -check requires -o")
		os.Exit(2)
	}
	if err := run(dir, out, cfg, check); err != nil {
		fmt.Fprintln(os.Stderr, "godocmd:", err)
		os.Exit(1)
	}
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
