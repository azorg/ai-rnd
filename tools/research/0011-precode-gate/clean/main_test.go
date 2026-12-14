package main

import "testing"

func TestEmpty(t *testing.T) {
	// spec: AC-CORE-1
	if c, m := Run(""); c != 0 || m != "" {
		t.Fatalf("got %d %q", c, m)
	}
}

func TestOneByte(t *testing.T) {
	// spec: AC-CORE-2
	if c, _ := Run("x"); c != 0 {
		t.Fatalf("got %d", c)
	}
}

func TestForbidden(t *testing.T) {
	// spec: AC-CORE-3
	if c, m := Run("!"); c != 0 || m == "" {
		t.Fatalf("got %d %q", c, m)
	}
}
