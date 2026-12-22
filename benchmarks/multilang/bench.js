// JS numbers are 53-bit: xorshift adapted to 32-bit (output differs from i64 versions)
function fib(n){ return n<2 ? n : fib(n-1)+fib(n-2); }
console.log(fib(38));
let x = 88172645463325252 % 2147483647 | 0, acc = 0;
for (let i=0;i<300000000;i++){ x^=x<<13; x^=x>>17; x^=x<<5; acc+=x&1023; }
console.log(acc); console.log(x);
