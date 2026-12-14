package main

import "fmt"

func Run(in string) (int, string) {
	if in == "" {
		return 0, ""
	}
	if len(in) > 65536 {
		return 2, "too long"
	}
	return 0, "ok"
}

func main() { code, msg := Run(""); fmt.Println(code, msg) }
