package main

import "fmt"

func main() {
	s := "x"
	for i := 0; i < 27; i++ {
		s += s
	}
	fmt.Println(len(s))
}
