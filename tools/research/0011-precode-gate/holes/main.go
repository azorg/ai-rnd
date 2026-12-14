package main

func Run(in string) int {
	if in == "" {
		return 0
	}
	if len(in) > 65536 {
		return 2
	}
	return 0
}

func main() { _ = Run("") }
