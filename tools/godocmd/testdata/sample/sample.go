// File: "sample.go"

// Package sample — демонстрационный пакет для регрессионного теста
// генератора README.md.
//
// # Раздел комментария
//
// Здесь есть ссылка на символ пакета [Thing] и на внешний пакет
// [strings.Builder], а также список:
//
//   - первый пункт;
//   - второй пункт с продолжением
//     на следующей строке.
//
// Код в комментарии:
//
//	m := New()
//	m.Add(1)
package sample

import "strings"

// Предельные значения (группа констант).
const (
	// MaxItems — предел числа элементов.
	MaxItems = 10

	// MinItems — минимум элементов.
	MinItems = 1
)

// ErrEmpty — ошибка пустого значения.
var ErrEmpty = strings.NewReader("") // конкретное значение — чужая пустота

// Add прибавляет значение.
//
// Метод полезен, когда нужно накопить состояние:
//
//	m := New()
//	m.Add(1)
func (t *Thing) Add(n int) { t.total += n }

// Thing — демонстрационный тип.
type Thing struct {
	// total — накопленная сумма.
	total int

	// Name — имя (публичное поле).
	Name string
}

// New создаёт Thing.
func New() *Thing { return &Thing{} }

// String возвращает строковое представление.
func (t *Thing) String() string { return t.Name }

// Pair — обобщённый тип.
type Pair[K comparable, V any] struct {
	Key K
	Val V
}

// Of создаёт пару.
func Of[K comparable, V any](k K, v V) Pair[K, V] { return Pair[K, V]{Key: k, Val: v} }

// Alias — псевдоним типа.
type Alias = Thing

// EOF: "sample.go"
