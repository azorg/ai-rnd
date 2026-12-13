// File: "main_test.go"

// Регрессионные тесты godocmd: вывод на фикстуре (golden) и разбор
// адресов репозитория. Тест не зависит от git и сети.

package main

import (
	"bytes"
	"flag"
	"go/ast"
	"go/doc"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

var update = flag.Bool("update", false, "update golden files")

// renderSample разбирает testdata/sample и рендерит его README.
func renderSample(t *testing.T) []byte {
	t.Helper()
	dir := filepath.Join("testdata", "sample")
	ents, err := os.ReadDir(dir)
	if err != nil {
		t.Fatalf("read testdata: %v", err)
	}

	fset := token.NewFileSet()
	srcs := make(map[string][]byte)
	byName := make(map[string]*ast.File)
	var files []*ast.File
	for _, e := range ents {
		if !strings.HasSuffix(e.Name(), ".go") {
			continue
		}
		path := filepath.Join(dir, e.Name())
		src, err := os.ReadFile(path)
		if err != nil {
			t.Fatalf("read %s: %v", path, err)
		}
		file, err := parser.ParseFile(fset, path, src, parser.ParseComments)
		if err != nil {
			t.Fatalf("parse %s: %v", path, err)
		}
		srcs[path] = src
		byName[path] = file
		files = append(files, file)
	}

	pkg, err := doc.NewFromFiles(fset, files, "example.com/sample", doc.PreserveAST)
	if err != nil {
		t.Fatalf("doc: %v", err)
	}
	out, err := render(pkg, fset, srcs, byName, config{ImportPath: pkg.ImportPath, Index: true})
	if err != nil {
		t.Fatalf("render: %v", err)
	}
	return out
}

// TestGolden фиксирует формат README: заголовки, якоря, фенсы.
func TestGolden(t *testing.T) {
	got := renderSample(t)
	golden := filepath.Join("testdata", "sample.md")
	if *update {
		if err := os.WriteFile(golden, got, 0o644); err != nil {
			t.Fatalf("write golden: %v", err)
		}
		return
	}
	want, err := os.ReadFile(golden)
	if err != nil {
		t.Fatalf("read golden: %v (run with -update)", err)
	}
	if !bytes.Equal(got, want) {
		t.Fatalf("README mismatch\n--- want ---\n%s\n--- got ---\n%s", want, got)
	}
}

// TestDocTextRendering проверяет, что doc-комментарий не портится:
// заголовок становится заголовком, список — списком, код — фенсом,
// а экранирование добавляется только там, где без него была бы разметка.
func TestDocTextRendering(t *testing.T) {
	md := renderSampleText(t)
	checks := []struct{ name, want string }{
		{"heading rendered", "## Раздел комментария"},
		{"list item", "- первый пункт;"},
		{"list continuation indented", "  на следующей строке."},
		{"code fence", "```\nm := New()\nm.Add(1)\n```"},
		{"local doc link", "(<#Thing>)"},
		{"external doc link", "(<https://pkg.go.dev/strings#Builder>)"},
		{"no stray escapes", `\- `},
	}
	for _, c := range checks {
		ok := strings.Contains(md, c.want)
		if c.name == "no stray escapes" {
			ok = !ok
		}
		if !ok {
			t.Errorf("%s: %q not found in\n%s", c.name, c.want, md)
		}
	}
}

// renderSampleText возвращает Markdown пакетного doc-комментария фикстуры.
func renderSampleText(t *testing.T) string {
	t.Helper()
	fset := token.NewFileSet()
	var files []*ast.File
	src, err := os.ReadFile(filepath.Join("testdata", "sample", "sample.go"))
	if err != nil {
		t.Fatalf("read sample: %v", err)
	}
	file, err := parser.ParseFile(fset, filepath.Join("testdata", "sample", "sample.go"), src, parser.ParseComments)
	if err != nil {
		t.Fatalf("parse: %v", err)
	}
	files = append(files, file)
	pkg, err := doc.NewFromFiles(fset, files, "example.com/sample")
	if err != nil {
		t.Fatalf("doc: %v", err)
	}
	return markdownDoc(pkg, pkg.Doc, 2)
}

// TestTrailingComment проверяет, что концевой комментарий объявления
// не теряется: он стоит за концом AST-узла и легко выпадает при
// вырезании текста объявления по позициям.
func TestTrailingComment(t *testing.T) {
	got := string(renderSample(t))
	want := `var ErrEmpty = strings.NewReader("") // конкретное значение — чужая пустота`
	if !strings.Contains(got, want) {
		t.Fatalf("trailing comment lost, want %q in\n%s", want, got)
	}
}

// TestRunAll проверяет параллельный режим: обход пакетов проекта,
// запись в отдельный каталог, повторный прогон без изменений и -check.
func TestRunAll(t *testing.T) {
	dir := t.TempDir()
	write := func(name, text string) {
		path := filepath.Join(dir, name)
		if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(path, []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	write("go.mod", "module example.com/proj\n\ngo 1.21\n")
	write("a/a.go", "// Package a — тестовый пакет.\npackage a\n\n// X — значение.\nconst X = 1\n")
	write("cmd/x/main.go", "// Пакет x — команда.\npackage main\n\nfunc main() {}\n")

	out := filepath.Join(dir, "build", "readme")
	if err := runAll(dir, out, config{Index: true}, false); err != nil {
		t.Fatalf("runAll: %v", err)
	}
	for _, rel := range []string{"a", "cmd/x"} {
		data, err := os.ReadFile(filepath.Join(out, rel, "README.md"))
		if err != nil {
			t.Fatalf("missing README for %s: %v", rel, err)
		}
		if !strings.Contains(string(data), "import \"example.com/proj/") {
			t.Fatalf("%s: import path missing:\n%s", rel, data)
		}
	}
	// Повторный прогон в режиме -check: расхождений быть не должно.
	if err := runAll(dir, out, config{Index: true}, true); err != nil {
		t.Fatalf("check after write: %v", err)
	}
	// Порча файла должна ловиться гейтом.
	if err := os.WriteFile(filepath.Join(out, "a", "README.md"), []byte("broken"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := runAll(dir, out, config{Index: true}, true); err == nil {
		t.Fatal("check must fail on stale README")
	}
}

// TestNormalizeRemote проверяет приведение git-remote к https-адресу.
func TestNormalizeRemote(t *testing.T) {
	cases := []struct{ in, want string }{
		{"git@github.com:example/projB.git", "https://github.com/example/projB"},
		{"https://github.com/example/projB.git", "https://github.com/example/projB"},
		{"https://github.com/example/projB", "https://github.com/example/projB"},
		{"ssh://git@gitea.local:22/grp/repo.git", "https://gitea.local:22/grp/repo"},
		{"file:///tmp/repo", ""},
		{"", ""},
	}
	for _, c := range cases {
		if got := normalizeRemote(c.in); got != c.want {
			t.Errorf("normalizeRemote(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

// TestSourceURL проверяет сборку ссылки на исходник (без git).
func TestSourceURL(t *testing.T) {
	fset := token.NewFileSet()
	var files []*ast.File
	path := filepath.Join("testdata", "sample", "sample.go")
	file, err := parser.ParseFile(fset, path, nil, parser.ParseComments)
	if err != nil {
		t.Fatalf("parse: %v", err)
	}
	files = append(files, file)
	pkg, err := doc.NewFromFiles(fset, files, "example.com/sample", doc.PreserveAST)
	if err != nil {
		t.Fatalf("doc: %v", err)
	}
	r := &renderer{
		pkg:  pkg,
		fset: fset,
		cfg: config{
			SourceLinks: true,
			RepoURL:     "https://github.com/example/projB",
			Rev:         "main",
			RepoRoot:    filepath.Join("testdata", "sample"),
		},
	}
	var thing *doc.Type
	for _, tp := range pkg.Types {
		if tp.Name == "Thing" {
			thing = tp
		}
	}
	if thing == nil {
		t.Fatal("type Thing not found")
	}
	url := r.sourceURL(thing.Decl)
	if !strings.HasPrefix(url, "https://github.com/example/projB/blob/main/sample.go#L") {
		t.Fatalf("unexpected url: %q", url)
	}
	if !strings.Contains(url, "-L") {
		t.Fatalf("range end missing: %q", url)
	}
}

// EOF: "main_test.go"
