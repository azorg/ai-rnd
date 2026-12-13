// File: "example_test.go"

// Пример для регрессионного теста: проверяется, что пример из _test.go
// попадает в README с вспомогательными объявлениями и ожидаемым выводом.

package sample_test

import (
	"fmt"

	"example.com/sample"
)

// item готовит элемент для примера.
func item(n int) *sample.Thing {
	t := sample.New()
	t.Name = fmt.Sprint(n)
	return t
}

// ExampleThing_Add показывает накопление значения.
func ExampleThing_Add() {
	t := item(1)
	t.Add(2)
	fmt.Println(t.Name)

	// Output: 1
}

// ExampleThing — пример уровня типа.
func ExampleThing() {
	t := item(7)
	fmt.Println(t.Name)

	// Output: 7
}

// EOF: "example_test.go"
