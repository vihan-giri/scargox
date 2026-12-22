package main

import "fmt"

func fib(n int64) int64 {
	if n < 2 {
		return n
	}
	return fib(n-1) + fib(n-2)
}

func main() {
	fmt.Println(fib(38))
	x := int64(88172645463325252)
	acc := int64(0)
	for i := int64(0); i < 300000000; i++ {
		x ^= x << 13
		x ^= x >> 17
		x ^= x << 5
		acc += x & 1023
	}
	fmt.Println(acc)
	fmt.Println(x)
}
