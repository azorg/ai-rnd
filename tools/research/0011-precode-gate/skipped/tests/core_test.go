package main

import "testing"

func TestRunSkipped(t *testing.T) {
	// spec: AC-SKP-1
	t.Skip("отложено")
}
