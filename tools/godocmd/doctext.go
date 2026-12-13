// File: "doctext.go"

// Рендеринг doc-комментариев (go/doc/comment) в Markdown.
//
// Стандартный comment.Printer.Markdown не подходит как есть: код он
// выводит отступом (а не ```-фенсом), заголовкам добавляет `{#id}`,
// а ссылки на символы пакета ведёт на pkg.go.dev. Здесь свой принтер
// с теми же разобранными блоками (comment.Doc), но с нужным нам
// форматом: фенсы, ссылки на локальные якоря, минимум экранирования.

package main

import (
	"strings"
	"unicode/utf8"

	"go/doc"
	"go/doc/comment"
)

// markdownDoc превращает doc-текст в Markdown.
//
// level — начальный уровень заголовков внутри текста (пакетный
// комментарий начинается с уровня 2, комментарии объявлений — глубже).
// pkg нужен для разбора doc-ссылок [Foo] и [pkg.Name]: его Parser
// уже умеет отличать символы пакета от внешних.
func markdownDoc(pkg *doc.Package, text string, level int) string {
	if strings.TrimSpace(text) == "" {
		return ""
	}
	d := pkg.Parser().Parse(text)
	p := &mdPrinter{importPath: pkg.ImportPath, level: level, lineStart: true}
	p.blocks(d.Content)
	return strings.TrimRight(p.out.String(), "\n")
}

// mdPrinter — принтер разобранного doc-комментария в Markdown.
type mdPrinter struct {
	out        strings.Builder
	importPath string // путь текущего пакета (для локальных doc-ссылок)
	level      int    // уровень заголовка для Heading
	lineStart  bool   // курсор стоит в начале строки
}

// blocks печатает последовательность блоков с пустой строкой между ними.
func (p *mdPrinter) blocks(blocks []comment.Block) {
	for _, b := range blocks {
		p.block(b, "")
	}
}

// block печатает один блок. indent — отступ продолжения (внутри списков).
func (p *mdPrinter) block(b comment.Block, indent string) {
	switch b := b.(type) {
	case *comment.Paragraph:
		p.out.WriteString(indent)
		p.lineStart = true
		p.text(b.Text)
		p.out.WriteString("\n\n")
	case *comment.Heading:
		if p.level < 1 {
			p.level = 1
		}
		p.out.WriteString(indent + strings.Repeat("#", p.level) + " ")
		p.lineStart = false
		p.text(b.Text)
		p.out.WriteString("\n\n")
	case *comment.Code:
		code := strings.TrimRight(b.Text, "\n")
		p.out.WriteString(indent + "```\n")
		for _, line := range strings.Split(code, "\n") {
			p.out.WriteString(indent + line + "\n")
		}
		p.out.WriteString(indent + "```\n\n")
		p.lineStart = true
	case *comment.List:
		p.list(b, indent)
	}
}

// list печатает список. Пункты могут содержать несколько блоков:
// абзацы продолжаются с отступом (иначе строка-продолжение
// выпадает из пункта), код — в фенсе с отступом.
func (p *mdPrinter) list(l *comment.List, indent string) {
	loose := l.BlankBetween()
	for i, item := range l.Items {
		if i > 0 && loose {
			p.out.WriteString("\n")
		}
		marker := "- "
		if item.Number != "" {
			marker = item.Number + ". "
		}
		p.out.WriteString(indent + marker)
		if len(item.Content) == 0 {
			p.out.WriteString("\n")
			continue
		}
		cont := indent + strings.Repeat(" ", len(marker))
		if para, ok := item.Content[0].(*comment.Paragraph); ok {
			p.inlineIndented(para.Text, cont)
			p.out.WriteString("\n")
		} else {
			p.out.WriteString("\n")
			p.block(item.Content[0], indent+"    ")
		}
		for _, b := range item.Content[1:] {
			if para, ok := b.(*comment.Paragraph); ok {
				p.out.WriteString("\n" + cont)
				p.inlineIndented(para.Text, cont)
				p.out.WriteString("\n")
				continue
			}
			p.block(b, indent+"    ")
		}
	}
	p.out.WriteString("\n")
}

// inlineIndented печатает inline-текст, добавляя cont к каждой
// перенесённой строке (продолжение пункта списка).
func (p *mdPrinter) inlineIndented(seq []comment.Text, cont string) {
	sub := &mdPrinter{importPath: p.importPath, level: p.level}
	sub.text(seq)
	p.out.WriteString(strings.ReplaceAll(sub.out.String(), "\n", "\n"+cont))
}

// text печатает inline-последовательность.
func (p *mdPrinter) text(seq []comment.Text) {
	for _, t := range seq {
		switch t := t.(type) {
		case comment.Plain:
			p.plain(string(t))
		case comment.Italic:
			p.out.WriteString("*")
			p.plain(string(t))
			p.out.WriteString("*")
		case *comment.Link:
			// Markdown-ссылка [текст](url) в doc-комментарии: Go-разбор
			// видит в ней автолинк URL. Рамку `](` уже дал текст, поэтому
			// адрес печатается как есть — иначе получится ссылка в ссылке.
			if isAutolink(t) && strings.HasSuffix(p.out.String(), "](") {
				p.out.WriteString(t.URL)
				p.lineStart = false
				continue
			}
			p.link(t.Text, t.URL)
		case *comment.DocLink:
			p.link(t.Text, docLinkURL(p.importPath, t))
		}
	}
}

// isAutolink сообщает, что текст ссылки — это её адрес (автолинк).
func isAutolink(l *comment.Link) bool {
	return len(l.Text) == 1 && string(l.Text[0].(comment.Plain)) == l.URL
}

// link печатает ссылку. Адрес — в угловых скобках: так не ломаются
// адреса со скобками и пробелами (в т.ч. якоря с типом приёмника).
func (p *mdPrinter) link(text []comment.Text, url string) {
	p.out.WriteString("[")
	p.text(text)
	p.out.WriteString("](<" + url + ">)")
}

// plain печатает простой текст, экранируя только то, что иначе стало
// бы разметкой в начале строки (список, заголовок, цитата). Экранирование
// «на всякий случай» (как `\-` в gomarkdoc) не нужно и портит текст.
func (p *mdPrinter) plain(s string) {
	for i := 0; i < len(s); {
		r, size := utf8.DecodeRuneInString(s[i:])
		if p.lineStart {
			switch r {
			case '#', '-', '+', '*', '>':
				p.out.WriteByte('\\')
			}
			if r >= '0' && r <= '9' {
				j := i
				for j < len(s) && s[j] >= '0' && s[j] <= '9' {
					j++
				}
				if j < len(s) && (s[j] == '.' || s[j] == ')') {
					// «1. текст» в начале строки стало бы нумерованным
					// списком; экранируем точку/скобку.
					p.out.WriteString(s[i:j])
					p.out.WriteByte('\\')
					p.out.WriteByte(s[j])
					i = j + 1
					p.lineStart = false
					continue
				}
			}
		}
		p.out.WriteString(s[i : i+size])
		p.lineStart = r == '\n'
		i += size
	}
}

// docLinkURL строит адрес doc-ссылки. Символы текущего пакета ведут
// на локальные якоря этого README, внешние — на pkg.go.dev.
func docLinkURL(cur string, l *comment.DocLink) string {
	path := l.ImportPath
	if path == "" {
		path = cur
	}
	if path == cur {
		if l.Name == "" {
			return "#"
		}
		if l.Recv != "" {
			return "#" + l.Recv + "." + l.Name
		}
		return "#" + l.Name
	}
	url := "https://pkg.go.dev/" + path
	if l.Name != "" {
		url += "#"
		if l.Recv != "" {
			url += l.Recv + "."
		}
		url += l.Name
	}
	return url
}

// EOF: "doctext.go"
