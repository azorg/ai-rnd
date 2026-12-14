package main

import "testing"

func TestEmpty(t *testing.T) {
	// spec: AC-CORE-1
	if c := Run(""); c != 0 {
		t.Fatalf("got %d", c)
	}
}
